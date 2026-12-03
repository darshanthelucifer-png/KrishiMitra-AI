"""
Hyperlocal Weather & Multilingual Agronomic Advisory Endpoints (Phase 5).

Features:
- Free Open-Meteo 7-day forecast with zero API key dependencies.
- Multilingual agronomic warning rules across Kannada (kn), Hindi (hi), Telugu (te), and English (en).
- High rain spray delay, high wind lodging prevention, heatwave mulching, fungal blast/blight risk, and dry spell warnings.
- Condensed spoken advisory (<30 words) for voice delivery.
"""

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.schemas.weather import GeocodeResult, WeatherResponse
from app.services.weather_service import WeatherService

logger = get_logger(__name__)

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("", response_model=WeatherResponse)
@limiter.limit("60/minute")
async def get_weather(
    request: Request,
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude between -90 and 90"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude between -180 and 180"),
    lang: str = Query(default="en", description="Target language ('kn', 'hi', 'te', 'en')"),
    crop: str | None = Query(
        default=None, description="Optional target crop name (e.g. 'ragi', 'paddy', 'tomato')"
    ),
) -> WeatherResponse:
    """
    Get 7-day hyperlocal weather forecast and multilingual adverse weather warnings
    from Open-Meteo for the requested farm coordinates.
    Zero API keys required (rate limited: 60/min).
    """
    try:
        return await WeatherService.get_forecast(
            latitude=lat,
            longitude=lon,
            language=lang,
            crop_name=crop,
        )
    except Exception as exc:
        logger.error(f"Weather lookup failed for ({lat}, {lon}): {exc}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Weather provider unavailable.",
        ) from exc


@router.get("/search", response_model=list[GeocodeResult])
@limiter.limit("60/minute")
async def search_location(
    request: Request,
    query: str = Query(..., min_length=2, description="City or district name"),
) -> list[GeocodeResult]:
    """
    Search coordinates for an agricultural town or district using Open-Meteo Geocoding (rate limited: 60/min).
    """
    return await WeatherService.search_location(query)
