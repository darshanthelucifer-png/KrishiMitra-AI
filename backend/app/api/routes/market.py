"""
APMC Mandi Market Prices & Commodity Telemetry API Routes (Phase 6).

Learning Focus (Python Concepts):
- Structured Query Routing: Providing fast REST endpoints for market price queries
  with zero mandatory API keys.
- Rate limiting and defensive error handling for commodity lookups.
"""

from typing import Optional
from fastapi import APIRouter, Query, Request, status
from app.core.rate_limit import limiter
from app.schemas.market import MandiPriceResponse
from app.services.mandi_service import MandiPriceService, COMMODITIES_CATALOG, MARKETS_CATALOG
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/market", tags=["market"])


@router.get(
    "/prices",
    response_model=MandiPriceResponse,
    status_code=status.HTTP_200_OK,
    summary="Get verified APMC Mandi commodity market prices",
    description="Returns current modal, min, and max trading prices (₹/qtl) from Agmarknet / APMC markets with multilingual summaries."
)
@limiter.limit("30/minute")
async def get_mandi_prices(
    request: Request,
    crop: str = Query("ragi", description="Crop or commodity name (e.g., ragi, paddy, tomato, cotton)"),
    market: Optional[str] = Query(None, description="Target APMC market (e.g., davanagere, kolar, bengaluru)"),
    lang: str = Query("kn", description="Target response language ('kn', 'hi', 'te', 'en')")
) -> MandiPriceResponse:
    """Returns verified APMC mandi prices with multilingual spoken & written summaries."""
    return MandiPriceService.get_prices(crop=crop, market=market, language=lang)


@router.get(
    "/catalog",
    status_code=status.HTTP_200_OK,
    summary="List supported APMC commodities and markets",
    description="Returns the active catalog of commodities, varieties, and regional APMC yards."
)
def get_market_catalog():
    """Returns tracked commodities and regional APMC mandi markets."""
    return {
        "commodities": list(COMMODITIES_CATALOG.keys()),
        "markets": list(MARKETS_CATALOG.keys()),
        "source": "Agmarknet (Govt. of India) / Karnataka State Agricultural Marketing Board",
    }
