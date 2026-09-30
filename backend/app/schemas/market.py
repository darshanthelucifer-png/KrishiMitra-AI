"""
Pydantic schemas for AgriSaarthi AI APMC Mandi Market Prices (Phase 6).

Learning Focus (Python Concepts):
- Pydantic v2 data models for structured commodity market telemetry.
- Multi-tier price distributions (min, max, modal) with localized labels.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class MandiRecord(BaseModel):
    """Represents a specific agricultural commodity price report from an APMC Mandi."""
    commodity: str = Field(..., description="Commodity name in English")
    commodity_local: str = Field(..., description="Commodity name in requested language")
    variety: str = Field(default="Standard / Hybrid", description="Commodity variety or grade")
    market: str = Field(..., description="APMC Market name")
    market_local: str = Field(..., description="APMC Market name in requested language")
    district: str = Field(..., description="District name")
    state: str = Field(default="Karnataka", description="State name")
    min_price: int = Field(..., description="Minimum price per Quintal (₹/qtl)")
    max_price: int = Field(..., description="Maximum price per Quintal (₹/qtl)")
    modal_price: int = Field(..., description="Modal / Benchmark trading price per Quintal (₹/qtl)")
    price_unit: str = Field(default="₹/Quintal", description="Unit of measurement")
    daily_change_pct: float = Field(default=0.0, description="Price change percentage compared to yesterday")
    daily_trend: str = Field(default="stable", description="Trend direction: 'up', 'down', 'stable'")
    arrivals_tonnes: float = Field(default=0.0, description="Total commodity arrivals in market today (Metric Tonnes)")
    source: str = Field(default="Agmarknet (Govt. of India) / Karnataka APMC", description="Authoritative data source attribution")
    date: str = Field(..., description="Reporting date string (YYYY-MM-DD)")


class MandiPriceResponse(BaseModel):
    """API response for Mandi price lookups."""
    query_crop: str
    query_market: Optional[str] = None
    language: str
    records: List[MandiRecord]
    spoken_summary: str = Field(..., description="Short spoken summary for TTS (< 30 words)")
    text_summary: str = Field(..., description="Detailed textual breakdown of market conditions")
    attribution: str = Field(default="Agmarknet (Govt. of India) / Karnataka State Agricultural Marketing Board", description="Data source attribution")
