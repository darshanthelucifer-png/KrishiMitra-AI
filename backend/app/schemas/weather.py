"""
Pydantic schemas for Weather data, Open-Meteo forecasts, and Multilingual Agronomic Advisories (Phase 5).
"""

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
    time: list[str]
    temperature_2m_max: list[float]
    temperature_2m_min: list[float]
    precipitation_sum: list[float]
    precipitation_probability_max: list[int | None]
    weather_code: list[int]


class AdverseWarning(BaseModel):
    has_warning: bool
    severity: str = "none"  # "none", "moderate", "severe"
    warning_type: str = (
        "favorable"  # "rain_spray_delay", "heat_irrigation", "wind_lodging", "fungal_disease_risk", "dry_spell", "hail_storm", "frost", "favorable"
    )
    title: str = ""
    description: str = ""
    recommendations: list[str] = Field(default_factory=list)
    spoken_advisory: str = ""  # Condensed (<30 words) in target language for TTS audio
    language: str = "en"


class RainTomorrow(BaseModel):
    """Day-before rain alert. Every number is copied from the Open-Meteo forecast for that date."""

    date: str
    precipitation_mm: float
    probability: int | None
    message: str


class WeatherResponse(BaseModel):
    latitude: float
    longitude: float
    location_name: str
    current: WeatherCurrent
    daily: WeatherDaily
    adverse_warning: AdverseWarning
    rain_tomorrow: RainTomorrow | None = None
    language: str = "en"
    crop_name: str | None = None


class GeocodeResult(BaseModel):
    name: str
    state: str | None = None
    country: str | None = None
    latitude: float
    longitude: float
