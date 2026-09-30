"""
Pydantic schemas for Weather data, Open-Meteo forecasts, and Multilingual Agronomic Advisories (Phase 5).
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class WeatherCurrent(BaseModel):
    temperature: float
    apparent_temperature: float
    humidity: int
    precipitation: float
    weather_code: int
    weather_description: str
    wind_speed: float


class WeatherDaily(BaseModel):
    time: List[str]
    temperature_2m_max: List[float]
    temperature_2m_min: List[float]
    precipitation_sum: List[float]
    precipitation_probability_max: List[Optional[int]]
    weather_code: List[int]


class AdverseWarning(BaseModel):
    has_warning: bool
    severity: str = "none"  # "none", "moderate", "severe"
    warning_type: str = "favorable"  # "rain_spray_delay", "heat_irrigation", "wind_lodging", "fungal_disease_risk", "dry_spell", "hail_storm", "frost", "favorable"
    title: str = ""
    description: str = ""
    recommendations: List[str] = Field(default_factory=list)
    spoken_advisory: str = ""  # Condensed (<30 words) in target language for TTS audio
    language: str = "en"


class WeatherResponse(BaseModel):
    latitude: float
    longitude: float
    location_name: str
    current: WeatherCurrent
    daily: WeatherDaily
    adverse_warning: AdverseWarning
    language: str = "en"
    crop_name: Optional[str] = None


class GeocodeResult(BaseModel):
    name: str
    state: Optional[str] = None
    country: Optional[str] = None
    latitude: float
    longitude: float
