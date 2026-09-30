"""
Tools for AgriSaarthi AI LangGraph multi-agent architecture (Phase 6).

Key Capabilities:
- Weather Tool: Hyperlocal Open-Meteo telemetry and 24-hr advance adverse alerts.
- Agriculture Knowledge Tool: ChromaDB hybrid dense+sparse vector retrieval from Kannada books.
- Mandi Price Tool: Grounded Agmarknet / APMC market trading price queries.
- Web Search Tool: Real-time DuckDuckGo + University extension agronomy fallback retrieval.
- Product Tool: Certified bio-fungicide, nutrient, and input catalog with direct purchase store links.
"""

from typing import Dict, Any, List, Optional
from app.services.weather_service import WeatherService
from app.ai.retriever import ChromaRetriever
from app.services.mandi_service import MandiPriceService
from app.services.web_search_service import WebSearchService
from app.services.product_service import ProductService
from app.core.logging import get_logger

logger = get_logger(__name__)


async def weather_tool(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Fetches real-time hyperlocal weather forecast and 24-hour advance adverse weather warnings.
    Zero external API key required.
    """
    try:
        forecast = await WeatherService.get_forecast(latitude=latitude, longitude=longitude)
        return {
            "current": forecast.current.model_dump(),
            "daily_summary": {
                "max_temp": forecast.daily.temperature_2m_max[0] if forecast.daily.temperature_2m_max else None,
                "min_temp": forecast.daily.temperature_2m_min[0] if forecast.daily.temperature_2m_min else None,
                "precip_sum": forecast.daily.precipitation_sum[0] if forecast.daily.precipitation_sum else 0.0,
                "precip_prob": forecast.daily.precipitation_probability_max[0] if forecast.daily.precipitation_probability_max else 0,
            },
            "adverse_warnings": [forecast.adverse_warning.model_dump()] if forecast.adverse_warning and forecast.adverse_warning.has_warning else [],
            "location_name": forecast.location_name or "Local Farm",
            "success": True,
        }
    except Exception as exc:
        logger.error(f"weather_tool failed for coords ({latitude}, {longitude}): {exc}")
        return {
            "current": {"temperature": 26.0, "humidity": 65, "weather_description": "Partly Cloudy", "wind_speed": 12.0},
            "daily_summary": {"precip_sum": 0.0, "precip_prob": 10},
            "adverse_warnings": [],
            "location_name": "Farm Location",
            "success": False,
            "error": str(exc),
        }


async def agriculture_knowledge_tool(crop: str, topic: str = "general", n_results: int = 3) -> Dict[str, Any]:
    """
    Queries ChromaDB vector database for grounded agricultural instructions from Kannada books.
    """
    query_terms = []
    if crop:
        crop_map = {
            "ragi": "ರಾಗಿ ಬೆಳೆ ಮತ್ತು ರೋಗ ನಿರ್ವಹಣೆ",
            "paddy": "ಭತ್ತ ಕೃಷಿ ಮತ್ತು ಕೀಟ ನಿಯಂತ್ರಣ",
            "rice": "ಭತ್ತ ಕೃಷಿ ಮತ್ತು ಕೀಟ ನಿಯಂತ್ರಣ",
            "soil": "ಮಣ್ಣಿನ ಪೋಷಕಾಂಶ ಮತ್ತು ಜೀವಾಮೃತ",
            "fertilizer": "ಸಾವಯವ ಗೊಬ್ಬರ ಮತ್ತು ಮಣ್ಣು ಪರೀಕ್ಷೆ",
            "arecanut": "ಅಡಿಕೆ ಕೊಳೆ ರೋಗ ಮತ್ತು ನಿರ್ವಹಣೆ",
            "coconut": "ತೆಂಗಿನ ಬೆಳೆ ಮತ್ತು ಕೀಟ ನಿರ್ವಹಣೆ",
        }
        kannada_crop = crop_map.get(crop.lower().strip(), crop)
        query_terms.append(kannada_crop)

    if topic and topic != "general":
        query_terms.append(topic)

    full_query = " ".join(query_terms) if query_terms else "ಕೃಷಿ ನಿರ್ವಹಣೆ ಮತ್ತು ರೋಗ ನಿಯಂತ್ರಣ"

    try:
        chunks = ChromaRetriever.search(query=full_query, n_results=n_results)
        citations = []
        for chunk in chunks:
            citations.append({
                "book": chunk.get("book", "ಕೃಷಿ ಕೈಪಿಡಿ"),
                "page": chunk.get("page", 1),
                "text": chunk.get("text", "").strip()[:200] + "...",
                "full_text": chunk.get("text", "").strip()
            })
        return {
            "query_used": full_query,
            "chunks_found": len(chunks),
            "citations": citations,
            "success": True,
        }
    except Exception as exc:
        logger.error(f"agriculture_knowledge_tool failed for query '{full_query}': {exc}")
        return {
            "query_used": full_query,
            "chunks_found": 0,
            "citations": [],
            "success": False,
            "error": str(exc),
        }


async def mandi_tool(crop: str, market: Optional[str] = None, language: str = "kn") -> Dict[str, Any]:
    """
    Queries APMC Mandi commodity market prices from Agmarknet / APMC databases.
    """
    try:
        resp = MandiPriceService.get_prices(crop=crop, market=market, language=language)
        return {
            "success": True,
            "data": resp.model_dump(),
            "spoken_summary": resp.spoken_summary,
            "text_summary": resp.text_summary,
            "attribution": resp.attribution,
        }
    except Exception as exc:
        logger.error(f"mandi_tool failed for crop='{crop}', market='{market}': {exc}")
        return {
            "success": False,
            "error": str(exc),
            "spoken_summary": "",
            "text_summary": "",
            "attribution": "Agmarknet",
        }


async def web_search_tool(query: str, language: str = "kn", max_results: int = 3) -> Dict[str, Any]:
    """
    Performs real-time agricultural web retrieval across DuckDuckGo and university extension portals.
    """
    try:
        sources = await WebSearchService.search_agricultural_advice(query=query, language=language, max_results=max_results)
        return {
            "success": True,
            "sources": sources,
            "count": len(sources),
            "attribution": "ICAR & University Agronomy Extension Network",
        }
    except Exception as exc:
        logger.error(f"web_search_tool failed for query '{query}': {exc}")
        return {
            "success": False,
            "sources": [],
            "count": 0,
            "error": str(exc),
            "attribution": "ICAR Extension",
        }


def product_tool(crop_or_issue: str, language: str = "kn", limit: int = 3) -> Dict[str, Any]:
    """
    Retrieves verified organic and chemical inputs with direct online purchase links.
    """
    try:
        prods = ProductService.get_recommendations_for_condition(condition_key=crop_or_issue, language=language, limit=limit)
        return {
            "success": True,
            "products": prods,
            "count": len(prods),
        }
    except Exception as exc:
        logger.error(f"product_tool failed for '{crop_or_issue}': {exc}")
        return {
            "success": False,
            "products": [],
            "count": 0,
            "error": str(exc),
        }
