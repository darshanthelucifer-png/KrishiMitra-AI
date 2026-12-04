"""Whisper speech-to-text on onnxruntime: log-mel features and greedy decoding in numpy."""

import io
import json
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

SAMPLE_RATE = 16_000
N_FFT, HOP, N_MELS, CHUNK = 400, 160, 80, 30 * SAMPLE_RATE
LANGUAGES = ("kn", "hi", "te", "en")
MAX_TOKENS = 200
# Indic Unicode blocks share one layout, so a letter keeps its offset across scripts.
DEVANAGARI = range(0x0900, 0x0964)
SCRIPT_OFFSET = {"kn": 0x0C80 - 0x0900, "te": 0x0C00 - 0x0900}


def to_script(text: str, language: str | None) -> str:
    """Small Whisper models often write Kannada or Telugu speech in Devanagari letters; convert them
    to the farmer's script. Characters already in another script are left alone."""
    offset = SCRIPT_OFFSET.get(language or "")
    if offset is None:
        return text
    return "".join(chr(ord(c) + offset) if ord(c) in DEVANAGARI and c != "़" else c for c in text)


def read_wav(data: bytes) -> np.ndarray:
    """16-bit PCM WAV (what the web app uploads) -> mono 16 kHz float32."""
    with wave.open(io.BytesIO(data)) as w:
        if w.getsampwidth() != 2:
            raise ValueError("only 16-bit PCM WAV is supported in local mode")
        rate, channels = w.getframerate(), w.getnchannels()
        samples = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32768.0
    if channels > 1:
        samples = samples[: samples.size // channels * channels].reshape(-1, channels).mean(axis=1)
    if rate != SAMPLE_RATE and samples.size:
        positions = np.arange(0, samples.size, rate / SAMPLE_RATE)
        samples = np.interp(positions, np.arange(samples.size), samples).astype("float32")
    return samples


def _mel_filters() -> np.ndarray:
    """Slaney-style mel filter bank, as used by Whisper."""

    def to_mel(hz):
        return np.where(
            hz < 1000,
            hz * 3 / 200,
            15 + np.log(np.maximum(hz, 1) / 1000) * 27 / np.log(6.4),
        )

    def to_hz(mel):
        return np.where(mel < 15, mel * 200 / 3, 1000 * np.exp((mel - 15) * np.log(6.4) / 27))

    edges = to_hz(np.linspace(0, to_mel(np.array(8000.0)), N_MELS + 2))
    freqs = np.linspace(0, SAMPLE_RATE / 2, N_FFT // 2 + 1)
    rising = (freqs[None, :] - edges[:-2, None]) / (edges[1:-1] - edges[:-2])[:, None]
    falling = (edges[2:, None] - freqs[None, :]) / (edges[2:] - edges[1:-1])[:, None]
    filters = np.maximum(0, np.minimum(rising, falling))
    return filters * (2.0 / (edges[2:] - edges[:-2]))[:, None]


def log_mel(samples: np.ndarray) -> np.ndarray:
    audio = np.zeros(CHUNK, dtype="float32")
    audio[: min(samples.size, CHUNK)] = samples[:CHUNK]
    padded = np.pad(audio, N_FFT // 2, mode="reflect")
    frames = np.lib.stride_tricks.sliding_window_view(padded, N_FFT)[::HOP][: CHUNK // HOP]
    window = np.hanning(N_FFT + 1)[:-1]
    power = np.abs(np.fft.rfft(frames * window, axis=1)) ** 2
    spec = np.log10(np.maximum(_mel_filters() @ power.T, 1e-10))
    spec = np.maximum(spec, spec.max() - 8.0)
    return ((spec + 4.0) / 4.0).astype("float32")[None]


class Whisper:
    def __init__(self, root: Path, session: Callable[[Path], Any]):
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.encoder = session(root / "onnx" / "encoder_model_quantized.onnx")
        self.decoder = session(root / "onnx" / "decoder_model_quantized.onnx")
        config = json.loads((root / "generation_config.json").read_text("utf-8"))
        self.start = self.tokenizer.token_to_id("<|startoftranscript|>")
        self.end = self.tokenizer.token_to_id("<|endoftext|>")
        self.task = self.tokenizer.token_to_id("<|transcribe|>")
        self.no_timestamps = self.tokenizer.token_to_id("<|notimestamps|>")
        self.suppress = [t for t in config.get("suppress_tokens", []) if t != self.end]
        self.begin_suppress = config.get("begin_suppress_tokens", [])

    def _logits(self, tokens: list[int], encoded: np.ndarray) -> np.ndarray:
        feeds = {
            "input_ids": np.array([tokens], dtype="int64"),
            "encoder_hidden_states": encoded,
        }
        return self.decoder.run(["logits"], feeds)[0][0, -1]

    def _language(self, encoded: np.ndarray, hint: str | None) -> int:
        ids = [self.tokenizer.token_to_id(f"<|{code}|>") for code in LANGUAGES]
        if hint in LANGUAGES:
            return ids[LANGUAGES.index(hint)]
        logits = self._logits([self.start], encoded)
        return max(ids, key=lambda i: logits[i])  # choose only among the app's languages

    def _chunk(self, samples: np.ndarray, language: str | None) -> str:
        encoded = self.encoder.run(None, {"input_features": log_mel(samples)})[0]
        tokens = [
            self.start,
            self._language(encoded, language),
            self.task,
            self.no_timestamps,
        ]
        prompt = len(tokens)
        while len(tokens) - prompt < MAX_TOKENS:
            logits = self._logits(tokens, encoded).copy()
            logits[self.suppress] = -np.inf
            logits[self.end + 1 :] = -np.inf  # no other special or timestamp tokens
            if len(tokens) == prompt:
                logits[self.begin_suppress] = -np.inf
            spoken = tokens[prompt:]
            if len(spoken) >= 3:  # never repeat a 4-token phrase (Whisper's looping failure)
                tail = spoken[-3:]
                for i in range(len(spoken) - 3):
                    if spoken[i : i + 3] == tail:
                        logits[spoken[i + 3]] = -np.inf
            best = int(np.argmax(logits))
            if best == self.end:
                break
            tokens.append(best)
        return self.tokenizer.decode(tokens[prompt:]).strip()

    def transcribe(self, samples: np.ndarray, language: str | None) -> str:
        parts = [self._chunk(samples[i : i + CHUNK], language) for i in range(0, samples.size, CHUNK)]
        return to_script(" ".join(p for p in parts if p).strip(), language)
