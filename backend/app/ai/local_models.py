"""Runs the models on this computer with onnxruntime (INFERENCE_MODE=local).

`run()` answers in the same shape as the Hugging Face Inference API, so callers do not change.
Models are loaded lazily from settings.model_cache_path (filled by scripts/download_models.py);
nothing is downloaded during a request. A model with no local implementation returns None, which
callers already treat as "unavailable" (no fake output).
"""

import asyncio
import io
import json as jsonlib
import re
import threading
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from app.ai import whisper_onnx
from app.ai.speakable import speakable
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

TTS_PREFIX = "facebook/mms-tts-"
SAMPLE_RATE = whisper_onnx.SAMPLE_RATE

_loaded: dict[str, Any] = {}
_lock = threading.Lock()  # one model call at a time: keeps memory and CPU use predictable


def model_path(repo: str) -> Path:
    from huggingface_hub import snapshot_download

    return Path(snapshot_download(repo, cache_dir=str(settings.model_cache_path), local_files_only=True))


def session(path: Path):
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.enable_cpu_mem_arena = False  # give memory back between requests (8 GB laptops)
    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def _load(key: str, factory: Callable[[], Any]) -> Any:
    if key not in _loaded:
        logger.info(f"Loading local model {key} ...")
        _loaded[key] = factory()
    return _loaded[key]


# --- Search: embeddings and reranker -------------------------------------------------------------


def _text_model(repo: str, max_length: int):
    from tokenizers import Tokenizer

    root = model_path(repo)
    tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=max_length)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")
    return tokenizer, session(root / "onnx" / "model_quantized.onnx")


def _forward(model, encodings):
    feeds = {
        "input_ids": np.array([e.ids for e in encodings], dtype="int64"),
        "attention_mask": np.array([e.attention_mask for e in encodings], dtype="int64"),
        "token_type_ids": np.array([e.type_ids for e in encodings], dtype="int64"),
    }
    names = {i.name for i in model.get_inputs()}
    return model.run(None, {k: v for k, v in feeds.items() if k in names})[0]


def _embed(texts: list[str]) -> list[list[float]]:
    """bge-m3 dense vectors: normalized first-token embedding."""
    repo = settings.local_embedding_repo
    tokenizer, model = _load(repo, lambda: _text_model(repo, 1024))
    out: list[list[float]] = []
    for i in range(0, len(texts), 4):
        hidden = _forward(model, tokenizer.encode_batch(texts[i : i + 4]))
        first = hidden[:, 0] if hidden.ndim == 3 else hidden
        out.extend((first / np.linalg.norm(first, axis=1, keepdims=True)).tolist())
    return out


def _rerank(pairs: list[dict[str, str]]) -> list[dict[str, float]]:
    repo = settings.local_reranker_repo
    tokenizer, model = _load(repo, lambda: _text_model(repo, 512))
    scores: list[float] = []
    for i in range(0, len(pairs), 4):
        batch = tokenizer.encode_batch([(p["text"], p["text_pair"]) for p in pairs[i : i + 4]])
        logits = _forward(model, batch).reshape(-1)
        scores.extend((1.0 / (1.0 + np.exp(-logits))).tolist())
    return [{"score": float(s)} for s in scores]


# --- Voice out: MMS-TTS --------------------------------------------------------------------------


def _voice(code: str):
    root = model_path(settings.local_tts_repo) / code
    tokens = {}
    for line in (root / "tokens.txt").read_text("utf-8").split("\n"):
        if line.strip("\r"):
            symbol, index = line.rstrip("\r").rsplit(" ", 1)
            tokens[symbol or " "] = int(index)
    return tokens, session(root / "model.onnx")


def token_ids(text: str, tokens: dict[str, int]) -> list[int]:
    """Characters the voice knows, with the blank id (0) between them, as MMS-TTS expects."""
    ids = [
        tokens[c] if c in tokens else tokens[c.lower()] for c in text if c in tokens or c.lower() in tokens
    ]
    if not ids:
        return []
    spaced = [0] * (len(ids) * 2 + 1)
    spaced[1::2] = ids
    return spaced


def wav_bytes(samples: np.ndarray, rate: int) -> bytes:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _synthesize(model_id: str, text: str) -> bytes | None:
    code = model_id.removeprefix(TTS_PREFIX)
    tokens, model = _load(f"tts-{code}", lambda: _voice(code))
    language = {"kan": "kn", "hin": "hi", "tel": "te"}.get(code, "en")
    silence = np.zeros(SAMPLE_RATE // 4, dtype=np.float32)
    pieces: list[np.ndarray] = []
    # One sentence at a time keeps memory flat and adds natural pauses.
    for sentence in re.split(r"(?<=[.!?।])\s+|\n+", speakable(text, language)):
        ids = token_ids(sentence.strip(), tokens)
        if not ids:
            continue
        audio = model.run(
            ["y"],
            {
                "x": np.array([ids], dtype="int64"),
                "x_length": np.array([len(ids)], dtype="int64"),
                "noise_scale": np.array([0.5], dtype="float32"),
                "length_scale": np.array([1.05], dtype="float32"),  # slightly slower than default
                "noise_scale_w": np.array([0.6], dtype="float32"),
            },
        )[0]
        pieces.extend([audio.reshape(-1).astype(np.float32), silence])
    return wav_bytes(np.concatenate(pieces), SAMPLE_RATE) if pieces else None


# --- Voice in: Whisper ---------------------------------------------------------------------------


def _transcribe(audio: bytes, language: str | None) -> str:
    samples = whisper_onnx.read_wav(audio)
    # Whisper invents sentences from silence; report nothing instead.
    if samples.size < SAMPLE_RATE // 4 or float(np.sqrt(np.mean(samples**2))) < 0.003:
        return ""
    repo = settings.local_stt_model
    model = _load(repo, lambda: whisper_onnx.Whisper(model_path(repo), session))
    return model.transcribe(samples, language)


# --- Leaf classifier -----------------------------------------------------------------------------


def _classifier():
    root = model_path(settings.local_classifier_repo)
    labels = jsonlib.loads((root / "config.json").read_text("utf-8"))["id2label"]
    return labels, session(root / "onnx" / "model.onnx")


def leaf_pixels(image: bytes) -> np.ndarray:
    """The model's preprocessing: shortest edge 256, centre crop 224, scaled to [-1, 1]."""
    from PIL import Image

    with Image.open(io.BytesIO(image)) as img:
        img = img.convert("RGB")
        scale = 256 / min(img.size)
        img = img.resize(
            (round(img.width * scale), round(img.height * scale)),
            Image.Resampling.BILINEAR,
        )
        left, top = (img.width - 224) // 2, (img.height - 224) // 2
        pixels = np.asarray(img.crop((left, top, left + 224, top + 224)), dtype="float32")
    return ((pixels / 255.0 - 0.5) / 0.5).transpose(2, 0, 1)[None]


def _classify(image: bytes) -> list[dict[str, Any]]:
    labels, model = _load(settings.local_classifier_repo, _classifier)
    logits = model.run(None, {"pixel_values": leaf_pixels(image)})[0][0]
    probs = np.exp(logits - logits.max())
    probs /= probs.sum()
    return [{"label": labels[str(i)], "score": float(probs[i])} for i in np.argsort(-probs)[:5]]


# --- Routing -------------------------------------------------------------------------------------


def _dispatch(model_id: str, json: Any, content: bytes | None, language: str | None) -> httpx.Response | None:
    if model_id == settings.embedding_model:
        return httpx.Response(200, json=_embed(json["inputs"]))
    if model_id == settings.reranker_model:
        return httpx.Response(200, json=_rerank(json["inputs"]))
    if model_id == settings.vision_classifier_model and content:
        return httpx.Response(200, json=_classify(content))
    if model_id == settings.local_stt_model and content:
        return httpx.Response(200, json={"text": _transcribe(content, language)})
    if model_id.startswith(TTS_PREFIX):
        audio = _synthesize(model_id, json["inputs"])
        return httpx.Response(200, content=audio) if audio else None
    return None


async def run(
    model_id: str,
    *,
    json: Any = None,
    content: bytes | None = None,
    language: str | None = None,
) -> httpx.Response | None:
    def locked() -> httpx.Response | None:
        with _lock:
            return _dispatch(model_id, json, content, language)

    try:
        return await asyncio.to_thread(locked)
    except Exception as exc:
        logger.warning(f"Local model {model_id} failed: {exc} (run: python scripts/download_models.py)")
        return None
