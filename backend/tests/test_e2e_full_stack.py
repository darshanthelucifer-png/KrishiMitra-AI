"""
AGRISAARTHI AI - END-TO-END FULL SYSTEM INTEGRATION & SMOKE TEST (PHASE 7)

Verifies the complete production lifecycle across all subsystems:
1. System Health Checks
2. Farmer Authentication & Token Authorization
3. Phase 1 Grounded RAG (Kannada Book Retrieval + RRF + BGE-M3)
4. Phase 2 Indic Voice In/Out & Emotional TTS Audio Generation
5. Phase 3 Plant Leaf Disease Diagnosis Multi-model Ensemble
6. Phase 4 ISRIC SoilGrids 2.0 & Metric Vector SVG Blueprint
7. Phase 5 Multilingual Weather Advisory & 16kHz PCM WAV Voice Streaming
8. Phase 6 Autonomous Agentic Tools (APMC Mandi Telemetry + Web Search Fallback)
9. Multi-Tool Autonomous Recommendations (LangGraph DAG)
"""

import os
import sys
import pytest
from httpx import AsyncClient, ASGITransport

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app


@pytest.mark.asyncio
async def test_01_health_endpoints():
    """Step 1: Verify all system health endpoints return 200 OK."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r1 = await client.get("/health")
        assert r1.status_code == 200
        assert r1.json() == {"status": "ok"}

        r2 = await client.get("/api/v1/health")
        assert r2.status_code == 200
        assert r2.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_02_farmer_auth_lifecycle():
    """Step 2: Test farmer registration and JWT authentication."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        import uuid
        phone = f"98{uuid.uuid4().int % 100000000:08d}"
        reg_payload = {
            "name": "Basavaraj Gowda",
            "phone_number": phone,
            "pin": "1234",
            "preferred_language": "kn",
            "state": "Karnataka",
            "district": "Davanagere",
            "latitude": 14.4673,
            "longitude": 75.9244,
            "preferred_crop": "ragi",
        }
        r_reg = await client.post("/api/v1/farmers/register", json=reg_payload)
        assert r_reg.status_code == 201
        data = r_reg.json()
        assert "token" in data
        assert data["farmer"]["name"] == "Basavaraj Gowda"

        # Login with registered PIN
        login_payload = {"phone_number": phone, "pin": "1234"}
        r_login = await client.post("/api/v1/farmers/login", json=login_payload)
        assert r_login.status_code == 200
        assert "token" in r_login.json()


@pytest.mark.asyncio
async def test_03_grounded_rag_kannada():
    """Step 3: Test Phase 1 Grounded RAG with Kannada book retrieval."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "query": "ರಾಗಿ ಬೆಳೆಗೆ ಬ್ಲಾಸ್ಟ್ ರೋಗ ಬಂದರೆ ಯಾವ ಔಷಧ ಸಿಂಪಡಿಸಬೇಕು?",
            "language": "kn",
            "n_results": 3,
        }
        resp = await client.post("/api/v1/chat", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["sources_found"] is True
        assert len(data["answer"]) > 10
        assert len(data["recommended_products"]) > 0


@pytest.mark.asyncio
async def test_04_indic_voice_synthesis():
    """Step 4: Test Phase 2 Emotional TTS synthesis and audio caching."""
    from app.services.voice_service import voice_service
    kannada_text = "ರೈತ ಬಾಂಧವರೇ, ಇಂದಿನ ಹವಾಮಾನವು ಬೆಳೆ ಕಟಾವಿಗೆ ಅತ್ಯಂತ ಸೂಕ್ತವಾಗಿದೆ."
    audio_bytes = await voice_service.synthesize_speech(
        text=kannada_text,
        language="kn",
        emotion="encouraging",
    )
    assert len(audio_bytes) > 1000
    assert audio_bytes[:4] == b"RIFF"
    assert audio_bytes[8:12] == b"WAVE"


@pytest.mark.asyncio
async def test_05_disease_diagnosis():
    """Step 5: Test Phase 3 Plant Leaf Disease Diagnosis ensemble."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1x1 green pixel PNG
        dummy_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
            b"\x00\x00\x00\x0cIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        files = {"image": ("test_leaf.png", dummy_png, "image/png")}
        resp = await client.post("/api/v1/disease/diagnose", files=files, data={"language": "kn", "crop": "ragi"})
        assert resp.status_code == 200
        data = resp.json()
        assert "disease_name" in data
        assert "confidence" in data
        assert "recommended_products" in data


@pytest.mark.asyncio
async def test_06_land_blueprint_generation():
    """Step 6: Test Phase 4 ISRIC SoilGrids extraction & metric vector SVG blueprint."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "latitude": 14.4673,
            "longitude": 75.9244,
            "target_crops": ["ragi", "maize"],
            "total_area_acres": 3.0,
            "language": "kn",
        }
        resp = await client.post("/api/v1/land/blueprint", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "<svg" in data["svg_blueprint"]
        assert data["soil_parameters"]["ph"] > 0
        assert data["partition_overlap_percentage"] == 0.0
        assert len(data["corrective_actions"]) > 0


@pytest.mark.asyncio
async def test_07_weather_multilingual_voice():
    """Step 7: Test Phase 5 Multilingual Weather Advisory & Voice Streaming."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Weather JSON with Kannada advisory
        r_w = await client.get("/api/v1/weather?lat=14.4673&lon=75.9244&lang=kn&crop=ragi")
        assert r_w.status_code == 200
        w_data = r_w.json()
        assert w_data["language"] == "kn"
        assert len(w_data["spoken_advisory"]) > 5

        # Voice streaming audio endpoint
        r_v = await client.get("/api/v1/weather/voice-advisory?lat=14.4673&lon=75.9244&lang=kn&crop=ragi")
        assert r_v.status_code == 200
        assert r_v.headers["content-type"] == "audio/wav"
        assert len(r_v.content) > 1000
        assert r_v.content[:4] == b"RIFF"


@pytest.mark.asyncio
async def test_08_agentic_tools_mandi_and_web_fallback():
    """Step 8: Test Phase 6 APMC Mandi Telemetry and Web Search Fallback."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Mandi Price REST endpoint
        r_m = await client.get("/api/v1/market/prices?crop=ragi&market=davanagere&lang=kn")
        assert r_m.status_code == 200
        m_data = r_m.json()
        assert m_data["records"][0]["modal_price"] > 0
        assert "ದಾವಣಗೆರೆ" in m_data["records"][0]["market_local"]

        # 2. Chat routing to Mandi tool
        r_chat_m = await client.post("/api/v1/chat", json={"query": "ದಾವಣಗೆರೆ ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ರಾಗಿ ಬೆಲೆ ಎಷ್ಟು?", "language": "kn"})
        assert r_chat_m.status_code == 200
        c_data = r_chat_m.json()
        assert c_data["model_used"] == "agmarknet-mandi-tool"
        assert c_data["mandi_data"] is not None

        # 3. Out-of-KB query triggering Web Fallback
        r_chat_w = await client.post("/api/v1/chat", json={"query": "Dragon fruit stem canker treatment", "language": "en"})
        assert r_chat_w.status_code == 200
        w_data = r_chat_w.json()
        assert w_data["sources_found"] is True


@pytest.mark.asyncio
async def test_09_multi_tool_recommendations():
    """Step 9: Test Multi-Tool Autonomous Recommendations (LangGraph DAG)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "latitude": 14.4673,
            "longitude": 75.9244,
            "crop": "ragi",
            "soil_type": "red_soil",
            "language": "kn",
        }
        resp = await client.post("/api/v1/recommendations", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["actions"]) >= 4
        assert len(data["agent_steps"]) >= 4
        assert len(data["summary"]) > 10
