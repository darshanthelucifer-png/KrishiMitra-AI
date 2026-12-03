"""
Automated unit tests for Phase 2: Kannada Voice In, Emotional Voice Out.
Tests:
1. Indic Conformer & Whisper STT audio ingestion and error handling.
2. Post-ASR spelling normalization (orthographic cleanup strictly preserving facts).
3. Emotion preset classification (reassuring, cheerful, alert, neutral).
4. Indic Parler-TTS voice description captioning.
5. Spoken summary condensing (< 40 seconds) keeping full details on screen.
6. Content-addressable audio caching by hash(text + caption + language).
7. Full hands-free voice round-trip query.
"""

import base64
import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from audio_fixtures import sine_wav
from fastapi.testclient import TestClient

from app.ai.asr_normalizer import (
    extract_spoken_summary,
    normalize_asr_spelling,
)
from app.ai.emotion import (
    classify_emotion_preset,
    get_emotion_caption,
)
from app.core.config import settings
from app.services.voice_service import voice_service


def _resp(json=None, content=b""):
    r = MagicMock()
    r.status_code = 200
    r.json.return_value = json
    r.content = content
    return r


def _hf_returns(**kw):
    """Patch the single HF client so every model call returns the given response."""
    return patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=_resp(**kw)))


def _no_hf():
    return patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=None))


@pytest.fixture
def sample_wav_bytes() -> bytes:
    """Provides a valid, synthetically generated 16-bit 16kHz PCM WAV audio file."""
    return sine_wav(frequency_hz=440.0, duration_seconds=0.2)


def test_voice_stt_wav_upload_success(client: TestClient, sample_wav_bytes: bytes):
    """Verifies that uploaded WAV audio is accepted and transcribed by the STT pipeline."""
    files = {"file": ("test_farmer_speech.wav", io.BytesIO(sample_wav_bytes), "audio/wav")}
    data = {"language": "kn"}
    with (
        _hf_returns(json={"text": "ರಾಗಿ ಬೆಳೆ"}),
        patch("app.ai.hf_client.chat", new=AsyncMock(return_value=None)),
    ):
        response = client.post("/api/v1/voice/stt", files=files, data=data)
    assert response.status_code == 200
    res_data = response.json()
    assert "text" in res_data
    assert len(res_data["text"]) > 0
    assert res_data["language"] == "kn"
    assert res_data["confidence"] > 0.0
    assert "raw_text" in res_data
    assert "was_cleaned" in res_data


def test_voice_stt_empty_file_rejected(client: TestClient):
    """Verifies that an empty audio upload is rejected with HTTP 400."""
    files = {"file": ("empty.wav", io.BytesIO(b""), "audio/wav")}
    response = client.post("/api/v1/voice/stt", files=files)
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_voice_stt_corrupted_file_rejected(client: TestClient):
    """Verifies that an invalid non-audio file is rejected with HTTP 400."""
    files = {"file": ("garbage.wav", io.BytesIO(b"xx"), "audio/wav")}
    response = client.post("/api/v1/voice/stt", files=files)
    assert response.status_code == 400


def test_voice_tts_synthesize_json_base64(client: TestClient):
    """Verifies that /synthesize returns base64-encoded audio with Phase 2 emotion and caption."""
    payload = {
        "text": "Welcome to AgriSaarthi AI farmer assistant.",
        "language": "en",
        "emotion": "cheerful",
    }
    with _hf_returns(content=sine_wav(frequency_hz=300.0, duration_seconds=0.1)):
        response = client.post("/api/v1/voice/synthesize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "audio_base64" in data
    assert data["language"] == "en"
    assert data["character_count"] == len(payload["text"])
    assert data["emotion"] == "cheerful"
    assert "cheerful, friendly female voice" in data["caption"]
    assert "cached" in data

    # Decode and verify valid WAV
    decoded_bytes = base64.b64decode(data["audio_base64"])
    assert decoded_bytes.startswith(b"RIFF")


@pytest.mark.requires_kb
def test_voice_round_trip_query(client: TestClient, sample_wav_bytes: bytes):
    """Verifies the complete hands-free speech ➔ RAG ➔ emotional speech advisory pipeline."""
    files = {"file": ("query.wav", io.BytesIO(sample_wav_bytes), "audio/wav")}
    data = {"language": "kn"}
    response = client.post("/api/v1/voice/query", files=files, data=data)
    assert response.status_code == 200
    data = response.json()
    assert "transcription" in data
    assert "answer" in data
    assert "citations" in data
    assert "audio_base64" in data
    assert "emotion" in data
    assert "spoken_summary" in data
    assert data["sources_found"] is True

    # Check that audio_base64 decodes to valid WAV
    audio_out = base64.b64decode(data["audio_base64"])
    assert audio_out.startswith(b"RIFF")


@pytest.mark.asyncio
async def test_voice_remote_apis_mocked(sample_wav_bytes: bytes):
    """Verifies remote Indic Conformer / Parler-TTS execution pathways when HF API responds."""
    mock_stt_resp = MagicMock()
    mock_stt_resp.status_code = 200
    mock_stt_resp.json.return_value = {"text": "ರಾಗಿ ಬೆಳೆ ನಿರ್ವಹಣೆ"}

    mock_tts_resp = MagicMock()
    mock_tts_resp.status_code = 200
    mock_tts_resp.headers = {"content-type": "audio/wav"}
    mock_tts_resp.content = sample_wav_bytes

    with patch("app.ai.hf_client.settings.hf_token", "hf_test_token"):
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_stt_resp
            stt = await voice_service.transcribe_audio(sample_wav_bytes, "audio.wav", "kn")
            assert stt.text == "ರಾಗಿ ಬೆಳೆ ನಿರ್ವಹಣೆ"
            assert stt.model in [settings.stt_model, settings.stt_fallback_model]

            mock_post.return_value = mock_tts_resp
            output = await voice_service.synthesize_speech("ಪರೀಕ್ಷೆ", "kn", use_cache=False)
            assert output.audio_bytes.startswith(b"RIFF")
            assert output.model_name in [settings.tts_model, "facebook/mms-tts-kan"]
            # Verify backward-compatible unpacking
            audio_bytes, mime, model = output
            assert audio_bytes.startswith(b"RIFF")
            assert mime == "audio/wav"


def test_emotion_preset_classification():
    """Verifies accurate classification into the 4 fixed emotional voice presets."""
    # 1. Bad News / Crop Disease -> reassuring
    bad_preset, bad_cap = classify_emotion_preset("ಟೊಮೇಟೊ ಬೆಳೆಯಲ್ಲಿ ಕೊಳೆ ರೋಗ ಮತ್ತು ಎಲೆಚುಕ್ಕೆ ಕಾಣಿಸಿಕೊಂಡಿದೆ")
    assert bad_preset == "reassuring"
    assert "reassuring tone" in bad_cap

    # 2. Good News / Bumper Yield -> cheerful
    good_preset, good_cap = classify_emotion_preset(
        "ರಾಗಿ ಬೆಳೆ ಆರೋಗ್ಯಕರವಾಗಿದ್ದು ಉತ್ತಮ ಇಳುವರಿ ಮತ್ತು ಸಮೃದ್ಧ ಲಾಭ ನಿರೀಕ್ಷಿಸಲಾಗಿದೆ"
    )
    assert good_preset == "cheerful"
    assert "cheerful" in good_cap

    # 3. Urgent Alert / Storm / Frost -> calm_clear
    alert_preset, alert_cap = classify_emotion_preset("ತೀವ್ರ ಬಿರುಗಾಳಿ ಮತ್ತು ಪ್ರವಾಹದ ಎಚ್ಚರಿಕೆ ನೀಡಲಾಗಿದೆ")
    assert alert_preset == "calm_clear"
    assert "calm, clear" in alert_cap

    # 4. Neutral / General Guidance -> calm_clear
    neutral_preset, neutral_cap = classify_emotion_preset("ರಾಗಿ ಬಿತ್ತನೆಗೆ ಶಿಫಾರಸು ಮಾಡಲಾದ ಅಂತರ ಎಷ್ಟು?")
    assert neutral_preset == "calm_clear"
    assert "calm, clear" in neutral_cap


def test_asr_spelling_normalization():
    """Verifies that agricultural phonetic errors are corrected without altering facts."""
    # Kannada agricultural terms
    cleaned_kn, mod_kn = normalize_asr_spelling("ಟೊಮಾಟೊ ರೊಗ ಮತ್ತು ಕೀಟಬಾದೆ ಹೇಗೆ ನಿರ್ವಹಿಸುವುದು", language="kn")
    assert "ಟೊಮೇಟೊ" in cleaned_kn
    assert "ರೋಗ" in cleaned_kn
    assert "ಕೀಟಬಾಧೆ" in cleaned_kn
    assert mod_kn is True

    # English agricultural terms
    cleaned_en, mod_en = normalize_asr_spelling(
        "spray neem oil for tomoto dieases and pestiside control", language="en"
    )
    assert "tomato" in cleaned_en
    assert "disease" in cleaned_en
    assert "pesticide" in cleaned_en
    assert mod_en is True


def test_spoken_summary_truncation():
    """Verifies that spoken response is condensed under max words with on-screen notice."""
    long_kannada_text = (
        "ಟೊಮೇಟೊ ಬೆಳೆಯಲ್ಲಿ ಕೊಳೆ ರೋಗ ನಿಯಂತ್ರಣಕ್ಕೆ ಮ್ಯಾಂಕೋಜೆಬ್ ಶಿಲೀಂಧ್ರನಾಶಕವನ್ನು ಸಿಂಪಡಿಸಿ. "
        "ಇದು ಅತ್ಯಂತ ಪರಿಣಾಮಕಾರಿಯಾದ ಕೃಷಿ ಪದ್ಧತಿಯಾಗಿದೆ. "
        "ಪ್ರತಿ ಲೀಟರ್ ನೀರಿಗೆ ಎರಡು ಗ್ರಾಂ ಬೆರೆಸಿ ಸಿಂಪಡಿಸಬೇಕು. "
        "ಹಾಗೆಯೇ ಜಮೀನಿನಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿದು ಹೋಗಲು ಕಾಲುವೆಗಳನ್ನು ನಿರ್ಮಿಸಬೇಕು. "
        "ಸಾವಯವ ನಿಯಂತ್ರಣಕ್ಕಾಗಿ ಟ್ರೈಕೋಡರ್ಮ ಅಥವಾ ಬೇವಿನ ಎಣ್ಣೆಯನ್ನು ಬಳಸಬಹುದು. "
        "ಹೆಚ್ಚು ಹಾನಿಯಾದ ಗಿಡಗಳನ್ನು ತಕ್ಷಣವೇ ಕಿತ್ತು ಸುಟ್ಟುಹಾಕುವುದು ಉತ್ತಮ."
    )
    summary = extract_spoken_summary(long_kannada_text, max_words=20, language="kn")
    assert len(summary.split()) <= 26  # words + on-screen notice
    assert "ಪರದೆಯ ಮೇಲೆ" in summary


@pytest.mark.asyncio
async def test_audio_caching():
    """Verifies that synthesized speech is cached and re-served by hash(text+caption+language)."""
    text = "ಧನ್ಯವಾದಗಳು ರೈತ ಮಿತ್ರರೇ."
    caption = get_emotion_caption("calm_clear")
    lang = "kn"

    # First call - cache write (model mocked; the cache is what is under test)
    with _hf_returns(content=sine_wav(frequency_hz=220.0, duration_seconds=0.1)):
        output1 = await voice_service.synthesize_speech(
            text=text,
            language=lang,
            emotion="calm_clear",
            use_cache=True,
        )
    assert output1.audio_bytes.startswith(b"RIFF")

    # Second call - should hit cache
    output2 = await voice_service.synthesize_speech(
        text=text,
        language=lang,
        emotion="calm_clear",
        use_cache=True,
    )
    assert output2.cached is True
    assert output2.model_name == "audio-cache"
    assert output2.audio_bytes == output1.audio_bytes


def test_no_voice_model_returns_503_and_never_fake_audio(client: TestClient, sample_wav_bytes: bytes):
    """Without a working model the API says so (503) instead of returning a beep or a fake transcript."""
    with _no_hf():
        tts = client.post("/api/v1/voice/synthesize", json={"text": "ನಮಸ್ಕಾರ", "language": "kn"})
        stt = client.post(
            "/api/v1/voice/stt",
            files={"file": ("a.wav", io.BytesIO(sample_wav_bytes), "audio/wav")},
            data={"language": "kn"},
        )
    assert tts.status_code == 503 and tts.json()["detail"] == "voice_unavailable"
    assert stt.status_code == 503 and stt.json()["detail"] == "voice_unavailable"


@pytest.mark.asyncio
async def test_round_trip_speaks_in_answer_language(sample_wav_bytes: bytes):
    """TTS must use the language of the ANSWER, not the STT guess."""
    from app.schemas.chat import ChatResponse

    answer = ChatResponse(answer="ಎಲೆ ಚುಕ್ಕೆ ರೋಗ", language="kn", sources_found=True, model_used="extractive")
    with (
        patch(
            "app.services.voice_service.VoiceService.transcribe_audio",
            new=AsyncMock(
                return_value=MagicMock(
                    text="tomato leaf spots",
                    raw_text="tomato leaf spots",
                    was_cleaned=False,
                    language="en",
                    model="stt",
                )
            ),
        ),
        patch("app.services.voice_service.RAGService.answer", new=AsyncMock(return_value=answer)),
        patch(
            "app.services.voice_service.VoiceService.synthesize_speech",
            new=AsyncMock(
                return_value=MagicMock(
                    audio_bytes=b"RIFFxx",
                    spoken_text="x",
                    emotion="reassuring",
                    caption="c",
                    cached=False,
                    model_name="tts",
                )
            ),
        ) as tts,
    ):
        out = await voice_service.process_voice_query(sample_wav_bytes, "q.wav", "kn")
    assert tts.await_args.kwargs["language"] == "kn"
    assert out.language == "kn"
