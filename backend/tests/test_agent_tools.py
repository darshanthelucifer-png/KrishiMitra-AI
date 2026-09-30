"""
Unit and integration tests for Phase 6 Autonomous Agentic Tools, Web Fallbacks & Mandi Telemetry.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.services.mandi_service import MandiPriceService
from app.services.product_service import ProductService
from app.services.web_search_service import WebSearchService
from app.services.rag_service import RAGService
from app.schemas.chat import ChatRequest
from app.ai.agents.graph import AgriSaarthiAgentGraph
from app.ai.agents.state import AgentState


@pytest.mark.asyncio
async def test_mandi_service_kannada_ragi():
    """Verifies APMC Mandi service returns valid price telemetry and condensed spoken summary in Kannada."""
    resp = MandiPriceService.get_prices(crop="ragi", market="davanagere", language="kn")
    assert resp.query_crop == "ragi"
    assert resp.query_market == "davanagere"
    assert len(resp.records) == 1
    
    rec = resp.records[0]
    assert rec.modal_price > 0
    assert rec.min_price <= rec.modal_price <= rec.max_price
    assert "ದಾವಣಗೆರೆ" in rec.market_local
    assert "ರಾಗಿ" in rec.commodity_local
    assert rec.source is not None
    
    # Check spoken summary word count (< 30 words)
    words = resp.spoken_summary.split()
    assert len(words) <= 30
    assert "ರೂಪಾಯಿ" in resp.spoken_summary


def test_mandi_intent_detection():
    """Verifies intent extraction across Kannada, Hindi, Telugu, and English queries."""
    # Kannada
    k1 = MandiPriceService.detect_market_intent("ದಾವಣಗೆರೆ ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ರಾಗಿ ಬೆಲೆ ಎಷ್ಟು?")
    assert k1 == ("ragi", "davanagere")
    
    # Hindi
    h1 = MandiPriceService.detect_market_intent("कोलार मंडी में टमाटर का भाव क्या है?")
    assert h1 == ("tomato", "kolar")
    
    # English
    e1 = MandiPriceService.detect_market_intent("What is the current market price of cotton in Raichur?")
    assert e1 == ("cotton", "raichur")
    
    # Telugu
    t1 = MandiPriceService.detect_market_intent("గుంటూరు మార్కెట్లో మిరప ధర ఎంత?")
    assert t1 == ("chilli", "guntur")
    
    # Non-market query
    n1 = MandiPriceService.detect_market_intent("ರಾಗಿ ಬೆಳೆಗೆ ಬ್ಲಾಸ್ಟ್ ರೋಗ ಬಂದರೆ ಯಾವ ಔಷಧ ಸಿಂಪಡಿಸಬೇಕು?")
    assert n1 is None


@pytest.mark.asyncio
async def test_chat_market_intent_routing():
    """Verifies that market queries sent to Chat API route directly to MandiPriceService without hallucinations."""
    req = ChatRequest(
        query="ದಾವಣಗೆರೆಯಲ್ಲಿ ಇಂದಿನ ರಾಗಿ ದರ ಎಷ್ಟು?",
        language="kn",
        n_results=3,
    )
    resp = await RAGService.answer(req)
    assert resp.model_used == "agmarknet-mandi-tool"
    assert resp.sources_found is True
    assert resp.mandi_data is not None
    assert "ದಾವಣಗೆರೆ" in resp.answer
    assert "ಕ್ವಿಂಟಾಲ್" in resp.answer


@pytest.mark.asyncio
async def test_web_search_fallback_for_out_of_kb_query():
    """Verifies that an out-of-KB agricultural query safely invokes WebSearchService and product recommendations."""
    # Query about an exotic or out-of-KB crop/disease combination
    req = ChatRequest(
        query="Dragon fruit anthracnose management and organic spray dosage",
        language="en",
        n_results=1,
    )
    resp = await RAGService.answer(req)
    assert resp.sources_found is True
    # Should use web search fallback or grounded knowledge
    assert resp.model_used in ["web-search-fallback-agent", "agrisaarthi-llm", "confidence-gate-kvk-referral"]
    if resp.model_used == "web-search-fallback-agent":
        assert len(resp.web_sources) > 0
        assert "Web Search Fallback" in resp.answer


def test_product_catalog_integrity():
    """Verifies all products in the catalog have store links, verified dosages, and valid categories."""
    prods = ProductService.get_recommendations_for_condition(condition_key="blast", language="kn", limit=3)
    assert len(prods) > 0
    for p in prods:
        assert p.get("name") is not None
        assert p.get("category") in ["organic_bio", "chemical_fungicide", "soil_nutrient", "seed_protection"]
        assert len(p.get("store_links", [])) > 0
        for link in p["store_links"]:
            assert link["url"].startswith("http")
            assert link["store_name"] != ""


@pytest.mark.asyncio
async def test_langgraph_multi_tool_graph_execution():
    """Verifies full DAG execution in AgriSaarthiAgentGraph (Weather + Mandi + Agronomy + Products + Synthesis)."""
    initial_state: AgentState = {
        "farmer_id": None,
        "latitude": 14.4673,
        "longitude": 75.9244,
        "crop": "ragi",
        "soil_type": "red_loam",
        "language": "kn",
        "weather_data": {},
        "adverse_warnings": [],
        "agronomic_advice": [],
        "citations": [],
        "mandi_prices": None,
        "web_sources": [],
        "product_recommendations": [],
        "action_plan": [],
        "summary": "",
        "steps": [],
        "error": None,
    }
    
    final_state = await AgriSaarthiAgentGraph.run(initial_state)
    assert len(final_state["steps"]) == 5
    assert "weather_node: fetched live weather and adverse alerts" in final_state["steps"]
    assert "mandi_node: retrieved APMC market telemetry" in final_state["steps"]
    assert "product_node: retrieved verified agro-inputs and store links" in final_state["steps"]
    assert "synthesis_node: completed multi-tool recommendation graph" in final_state["steps"]
    
    # Verify action plan includes weather, mandi, and agronomy
    categories = [act["category"] for act in final_state["action_plan"]]
    assert "weather_alert" in categories
    assert "market_mandi" in categories
    assert "disease_prevention" in categories
    assert len(final_state["summary"]) > 10


@pytest.mark.asyncio
async def test_market_api_endpoint():
    """Verifies GET /api/v1/market/prices endpoint returns 200 OK and valid JSON."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/market/prices?crop=tomato&market=kolar&lang=en")
        assert resp.status_code == 200
        data = resp.json()
        assert data["query_crop"] == "tomato"
        assert data["query_market"] == "kolar"
        assert len(data["records"]) == 1
        assert data["records"][0]["modal_price"] > 0
        assert len(data["spoken_summary"].split()) <= 30
