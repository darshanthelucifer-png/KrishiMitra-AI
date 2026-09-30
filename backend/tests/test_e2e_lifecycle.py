"""
Comprehensive End-to-End Lifecycle Integration Test Suite for AgriSaarthi AI (Phase 13).
Validates the complete full-stack workflow across all major sub-systems:
Auth ➔ Farmer Profile ➔ Weather ➔ LangGraph Advisory ➔ Chat RAG ➔ Disease Detection ➔ Translation ➔ Voice Round-Trip.
"""

import io
import pytest
from fastapi.testclient import TestClient
from app.services.voice_service import generate_fallback_pcm_wav


def test_full_farmer_ai_lifecycle_e2e(client: TestClient):
    """
    Simulates a farmer's real-world complete end-to-end journey in the platform:
    1. Register new farmer account
    2. Authenticate and obtain JWT
    3. Create detailed farmer profile with crops and coordinates
    4. Query hyperlocal weather and adverse risk alerts
    5. Generate autonomous multi-tool recommendations (LangGraph)
    6. Ask agricultural questions with grounded book citations (RAG)
    7. Perform disease diagnosis on uploaded crop photo (Vision)
    8. Translate advisory into regional languages
    9. Run hands-free voice query (STT ➔ RAG ➔ TTS)
    """
    # -------------------------------------------------------------
    # 1. User Registration & Authentication
    # -------------------------------------------------------------
    phone = "9845012345"
    password = "KisanPassword@2026"
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={"phone": phone, "password": password, "confirm_password": password},
    )
    assert reg_resp.status_code == 201
    token = reg_resp.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    # Verify /auth/me
    me_resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["phone"] == phone

    # -------------------------------------------------------------
    # 2. Farmer Profile Creation & Inspection
    # -------------------------------------------------------------
    farmer_payload = {
        "name": "Basavaraj Gowda",
        "phone": phone,
        "village": "Mandya",
        "district": "Mandya",
        "state": "Karnataka",
        "pincode": "571401",
        "latitude": 12.5218,
        "longitude": 76.8951,
        "crops": ["ragi", "paddy"],
        "soil_type": "red soil",
        "language": "kn",
    }
    create_farmer_resp = client.post("/api/v1/farmers", json=farmer_payload, headers=auth_headers)
    assert create_farmer_resp.status_code == 201
    farmer_id = create_farmer_resp.json()["id"]
    assert create_farmer_resp.json()["name"] == "Basavaraj Gowda"

    # -------------------------------------------------------------
    # 3. Hyperlocal Weather & Adverse Alerts
    # -------------------------------------------------------------
    weather_resp = client.get(f"/api/v1/weather?lat={farmer_payload['latitude']}&lon={farmer_payload['longitude']}")
    assert weather_resp.status_code == 200
    weather_data = weather_resp.json()
    assert "current" in weather_data
    assert "temperature" in weather_data["current"]
    assert "daily" in weather_data
    assert "adverse_warning" in weather_data

    # -------------------------------------------------------------
    # 4. Autonomous Multi-Tool Advisory (LangGraph)
    # -------------------------------------------------------------
    recom_resp = client.get(f"/api/v1/recommendations/farmer/{farmer_id}", headers=auth_headers)
    assert recom_resp.status_code == 200
    recom_data = recom_resp.json()
    assert "actions" in recom_data
    assert len(recom_data["actions"]) > 0
    assert "agent_steps" in recom_data
    assert any("weather_node" in step for step in recom_data["agent_steps"])
    assert any("agronomy_node" in step for step in recom_data["agent_steps"])

    # -------------------------------------------------------------
    # 5. Grounded RAG Chat with Verified Citations
    # -------------------------------------------------------------
    chat_resp = client.post(
        "/api/v1/chat",
        json={
            "query": "ರಾಗಿ ಬೆಳೆಗೆ ಬ್ಲಾಸ್ಟ್ ರೋಗ ನಿಯಂತ್ರಣ ಹೇಗೆ?",
            "language": "kn",
            "n_results": 2,
        },
    )
    assert chat_resp.status_code == 200
    chat_data = chat_resp.json()
    assert len(chat_data["answer"]) > 0
    assert "citations" in chat_data
    assert chat_data["sources_found"] is True

    # -------------------------------------------------------------
    # 6. Vision Crop Disease Diagnosis
    # -------------------------------------------------------------
    dummy_jpg = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00`\x00\x00\xff\xdb\x00C\x00\x08" + b"ragi_blast_leaf_data"
    files = {"file": ("ragi_leaf.jpg", io.BytesIO(dummy_jpg), "image/jpeg")}
    disease_resp = client.post("/api/v1/disease?language=kn", files=files)
    assert disease_resp.status_code == 200
    disease_data = disease_resp.json()
    assert disease_data["crop"] in ["ragi", "rice", "arecanut", "general_crop", "ರಾಗಿ", "ಭತ್ತ", "ಅಡಿಕೆ"]
    assert "treatments" in disease_data
    assert len(disease_data["treatments"]) > 0

    # -------------------------------------------------------------
    # 7. Multilingual Translation
    # -------------------------------------------------------------
    trans_resp = client.post(
        "/api/v1/translate",
        json={
            "text": "blast disease",
            "source_language": "en",
            "target_language": "kn",
        },
    )
    assert trans_resp.status_code == 200
    assert "ಬೆಂಕಿ ರೋಗ" in trans_resp.json()["translated_text"]

    # -------------------------------------------------------------
    # 8. Hands-Free Voice Round-Trip Query
    # -------------------------------------------------------------
    wav_bytes = generate_fallback_pcm_wav(frequency_hz=440.0, duration_seconds=0.3)
    voice_files = {"file": ("question.wav", io.BytesIO(wav_bytes), "audio/wav")}
    voice_resp = client.post("/api/v1/voice/query", files=voice_files, data={"language": "kn"})
    assert voice_resp.status_code == 200
    voice_data = voice_resp.json()
    assert "transcription" in voice_data
    assert "answer" in voice_data
    assert "audio_base64" in voice_data
