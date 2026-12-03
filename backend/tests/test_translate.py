"""
Automated unit tests for Phase 10: Multilingual Translation Service.
Tests offline dictionary translation, auto script detection, caching, batch translation,
and remote NLLB-200 mocking.
"""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient


def test_get_supported_languages(client: TestClient):
    """Verifies that supported languages endpoint returns all 4 official project languages."""
    response = client.get("/api/v1/translate/languages")
    assert response.status_code == 200
    data = response.json()
    assert "languages" in data
    codes = [item["code"] for item in data["languages"]]
    assert "kn" in codes
    assert "hi" in codes
    assert "te" in codes
    assert "en" in codes

    # Verify native script representations
    kannada_entry = next(item for item in data["languages"] if item["code"] == "kn")
    assert kannada_entry["native_name"] == "ಕನ್ನಡ"
    assert kannada_entry["nllb_code"] == "kan_Knda"


def test_translate_english_to_kannada_offline_dictionary(client: TestClient):
    """Verifies English agricultural terms correctly translate to Kannada via domain dictionary."""
    payload = {
        "text": "ragi",
        "source_language": "en",
        "target_language": "kn",
    }
    response = client.post("/api/v1/translate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["source_language"] == "en"
    assert data["target_language"] == "kn"
    assert "ರಾಗಿ" in data["translated_text"]


def test_translate_compound_term_blast_disease(client: TestClient):
    """Verifies multi-word agricultural disease translation."""
    payload = {
        "text": "blast disease",
        "source_language": "en",
        "target_language": "kn",
    }
    response = client.post("/api/v1/translate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "ಬೆಂಕಿ ರೋಗ" in data["translated_text"]


def test_translate_kannada_to_english(client: TestClient):
    """Verifies Kannada terms map back to English correctly."""
    payload = {
        "text": "ರಾಗಿ",
        "source_language": "kn",
        "target_language": "en",
    }
    response = client.post("/api/v1/translate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["translated_text"].lower() == "ragi" or "millet" in data["translated_text"].lower()


def test_translate_hindi_and_telugu(client: TestClient):
    """Verifies translation coverage across Hindi and Telugu."""
    # Hindi
    hi_resp = client.post(
        "/api/v1/translate",
        json={"text": "paddy", "source_language": "en", "target_language": "hi"},
    )
    assert hi_resp.status_code == 200
    assert "धान" in hi_resp.json()["translated_text"]

    # Telugu
    te_resp = client.post(
        "/api/v1/translate",
        json={"text": "paddy", "source_language": "en", "target_language": "te"},
    )
    assert te_resp.status_code == 200
    assert "వరి" in te_resp.json()["translated_text"]


def test_translate_auto_language_detection(client: TestClient):
    """Verifies Unicode-based automatic script and language detection."""
    # Auto-detect Kannada script
    resp_kn = client.post(
        "/api/v1/translate",
        json={"text": "ರಾಗಿ ಬೆಳೆ", "source_language": "auto", "target_language": "en"},
    )
    assert resp_kn.status_code == 200
    assert resp_kn.json()["source_language"] == "kn"

    # Auto-detect Hindi script
    resp_hi = client.post(
        "/api/v1/translate",
        json={"text": "किसान", "source_language": "auto", "target_language": "en"},
    )
    assert resp_hi.status_code == 200
    assert resp_hi.json()["source_language"] == "hi"

    # Auto-detect Telugu script
    resp_te = client.post(
        "/api/v1/translate",
        json={"text": "రైతు", "source_language": "auto", "target_language": "en"},
    )
    assert resp_te.status_code == 200
    assert resp_te.json()["source_language"] == "te"


def test_translate_identical_source_and_target_passthrough(client: TestClient):
    """Verifies that requesting translation to the same language short-circuits instantly."""
    payload = {
        "text": "Fertilizer dosage for red soil",
        "source_language": "en",
        "target_language": "en",
    }
    response = client.post("/api/v1/translate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["translated_text"] == payload["text"]
    assert data["model"] == "identity-passthrough"


def test_translate_caching_behavior(client: TestClient):
    """Verifies in-memory LRU cache serves repeated translations with cached=True."""
    payload = {
        "text": "arecanut",
        "source_language": "en",
        "target_language": "kn",
    }
    # First call - cache miss
    first_resp = client.post("/api/v1/translate", json=payload)
    assert first_resp.status_code == 200

    # Second call - cache hit
    second_resp = client.post("/api/v1/translate", json=payload)
    assert second_resp.status_code == 200
    assert second_resp.json()["cached"] is True
    assert second_resp.json()["model"] == "agrisaarthi-cache"


def test_translate_batch_success(client: TestClient):
    """Verifies batch translation endpoint handles multiple phrases in one trip."""
    payload = {
        "texts": ["ragi", "arecanut", "fertilizer"],
        "source_language": "en",
        "target_language": "kn",
    }
    response = client.post("/api/v1/translate/batch", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total_count"] == 3
    assert len(data["translations"]) == 3
    assert "ರಾಗಿ" in data["translations"][0]["translated_text"]
    assert "ಅಡಿಕೆ" in data["translations"][1]["translated_text"]


def test_translate_validation_errors(client: TestClient):
    """Verifies Pydantic rejects empty strings and invalid target languages."""
    # Empty string
    empty_resp = client.post(
        "/api/v1/translate",
        json={"text": "", "target_language": "kn"},
    )
    assert empty_resp.status_code == 422

    # Unsupported target language code (e.g. 'fr')
    invalid_lang_resp = client.post(
        "/api/v1/translate",
        json={"text": "rice", "target_language": "fr"},
    )
    assert invalid_lang_resp.status_code == 422


@pytest.mark.asyncio
async def test_translate_remote_hf_nllb_mock(client: TestClient):
    """Verifies remote NLLB-200 integration when external HF API responds successfully."""
    from app.services.translation_service import translation_service

    # Clear any previous cache for this key
    cache_key = ("en", "kn", "best organic fertilizer for ragi")
    translation_service._cache.pop(cache_key, None)

    with patch.object(
        translation_service, "_call_hf_nllb", new=AsyncMock(return_value="ರಾಗಿಗೆ ಉತ್ತಮ ರಸಗೊಬ್ಬರ")
    ):
        result = await translation_service.translate(
            text="Best organic fertilizer for ragi",
            target_language="kn",
            source_language="en",
        )
        assert result.translated_text == "ರಾಗಿಗೆ ಉತ್ತಮ ರಸಗೊಬ್ಬರ"
        assert result.model == "facebook/nllb-200-distilled-600M"
