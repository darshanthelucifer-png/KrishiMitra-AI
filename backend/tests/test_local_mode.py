"""Local inference mode (models mocked): routing, safe speech text, and dose-preserving quotes."""

from unittest.mock import AsyncMock, patch

import numpy as np
import pytest

from app.ai import hf_client
from app.ai.llm import LLMService
from app.ai.local_store import LocalCollection
from app.ai.speakable import speakable
from app.ai.vision import parse_label
from app.core.config import settings


async def test_local_mode_routes_to_local_models():
    with (
        patch.object(settings, "inference_mode", "local"),
        patch("app.ai.local_models.run", new=AsyncMock(return_value="local-response")) as run,
    ):
        assert await hf_client.post_model("some/model", json={"inputs": "x"}) == "local-response"
    run.assert_awaited_once()


def test_local_mode_uses_the_local_speech_model():
    with patch.object(settings, "inference_mode", "local"):
        assert settings.stt_models == (settings.local_stt_model,)


def test_speakable_never_drops_a_dose():
    out = speakable("ಮ್ಯಾಂಕೋಜೆಬ್ 2.5 ಗ್ರಾಂ, 10-15 ದಿನ, 50% [1]", "kn")
    assert not any(ch.isdigit() for ch in out)
    assert "ರಿಂದ" in out and "ಶೇಕಡಾ" in out
    for language in ("hi", "te", "en"):
        assert not any(ch.isdigit() for ch in speakable("Spray 2.5 g", language))


def test_quoted_answer_keeps_decimals():
    chunk = {
        "text": "Spray mancozeb 2.5 g per litre of water. Repeat after 15 days.",
        "book": "b",
        "page": 1,
    }
    assert "mancozeb 2.5 g per litre" in LLMService._extractive_answer([chunk], "en")


def test_local_vector_store_persists_and_ranks(tmp_path):
    store = LocalCollection(tmp_path / "i.json", {"embedding_dim": 2})
    store.upsert(
        ["ragi", "paddy"],
        [[1.0, 0.0], [0.0, 1.0]],
        [{"page": 1}, {"page": 2}],
        ["a", "b"],
    )
    reopened = LocalCollection(tmp_path / "i.json", {})
    hit = reopened.query([[0.9, 0.1]], n_results=1)
    assert hit["ids"] == [["a"]] and reopened.count() == 2 and reopened.metadata == {"embedding_dim": 2}


def test_wav_roundtrip_resamples_to_16k():
    local_models = pytest.importorskip("app.ai.local_models")
    from app.ai.whisper_onnx import log_mel, read_wav

    samples = read_wav(local_models.wav_bytes(np.zeros(8000, dtype="float32"), 8000))
    assert samples.size == 16000 and log_mel(samples).shape == (1, 80, 3000)
    assert local_models.token_ids("ab?", {"a": 3, "b": 4}) == [0, 3, 0, 4, 0]


def test_healthy_labels_name_the_crop():
    assert parse_label("Healthy Tomato Plant") == ("Tomato", "Healthy")
    assert parse_label("Tomato with Early Blight") == ("Tomato", "Early blight")


def test_quote_includes_the_numbered_treatment_steps():
    text = "Blast disease (page 4)\nSymptoms: eye shaped spots. Ear breaks.\n1. Sow GPU-28. 2. Spray mancozeb 2 g per litre. 3. Limit urea."
    out = LLMService._extractive_answer([{"text": text, "book": "b", "page": 4}], "en")
    assert "2. Spray mancozeb 2 g per litre." in out and "3. Limit urea." in out


async def test_local_mode_never_calls_a_hosted_chat_model():
    with patch.object(settings, "inference_mode", "local"), patch.object(settings, "hf_token", "x"):
        assert await hf_client.chat("m", [{"role": "user", "content": "q"}]) is None


def test_devanagari_transcript_is_converted_to_the_chosen_script():
    from app.ai.whisper_onnx import to_script

    assert to_script("रागी", "kn") == "ರಾಗೀ"
    assert to_script("रागी", "te") == "రాగీ"
    assert to_script("रागी", "hi") == "रागी"
