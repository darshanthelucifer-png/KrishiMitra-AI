"""
Phase 5 Unit Tests: Multilingual Weather Advisories, Agronomic Rules Engine & Voice Delivery.
"""

from unittest.mock import AsyncMock, patch

from fastapi import status
from fastapi.testclient import TestClient

from app.schemas.weather import AdverseWarning, WeatherCurrent, WeatherDaily, WeatherResponse
from app.services.weather_service import WeatherService

MOCK_WEATHER_RESPONSE_KN = WeatherResponse(
    latitude=15.3647,
    longitude=75.1240,
    location_name="ಧಾರವಾಡ, ಕರ್ನಾಟಕ",
    current=WeatherCurrent(
        temperature=28.5,
        apparent_temperature=29.0,
        humidity=65,
        precipitation=0.0,
        weather_code=1,
        weather_description="ಹೆಚ್ಚಾಗಿ ಸ್ವಚ್ಛ ಆಕಾಶ",
        wind_speed=12.5,
    ),
    daily=WeatherDaily(
        time=["2026-09-20", "2026-09-21", "2026-09-22"],
        temperature_2m_max=[31.0, 32.5, 30.0],
        temperature_2m_min=[21.0, 20.5, 21.0],
        precipitation_sum=[0.0, 28.0, 5.0],
        precipitation_probability_max=[10, 85, 40],
        weather_code=[1, 65, 3],
    ),
    adverse_warning=AdverseWarning(
        has_warning=True,
        severity="moderate",
        warning_type="rain_spray_delay",
        language="kn",
        title="ಭಾರೀ ಮಳೆ ಮುನ್ಸೂಚನೆ — ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ",
        description="ಮುಂದಿನ 48 ಗಂಟೆಗಳಲ್ಲಿ ಶೇ. 85 ಮಳೆಯಾಗುವ ಸಂಭವವಿದ್ದು, ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲುವ ಸಾಧ್ಯತೆಯಿದೆ.",
        recommendations=["ಕೀಟನಾಶಕ, ಶಿಲೀಂಧ್ರನಾಶಕ ಅಥವಾ ರಸಗೊಬ್ಬರ ಸಿಂಪಡಣೆಯನ್ನು ಮುಂದೂಡಿ."],
        spoken_advisory="ಮುಂದಿನ 48 ಗಂಟೆಗಳಲ್ಲಿ ಶೇ. 85 ಮಳೆಯಾಗಲಿದೆ. ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ ಹಾಗೂ ಹೊಲದ ಚರಂಡಿಗಳನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ.",
    ),
    language="kn",
    crop_name="ragi",
)


def test_get_weather_multilingual_success(client: TestClient):
    with patch(
        "app.services.weather_service.WeatherService.get_forecast", new_callable=AsyncMock
    ) as mock_forecast:
        mock_forecast.return_value = MOCK_WEATHER_RESPONSE_KN

        response = client.get("/api/v1/weather?lat=15.3647&lon=75.1240&lang=kn&crop=ragi")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["latitude"] == 15.3647
        assert data["longitude"] == 75.1240
        assert data["language"] == "kn"
        assert data["current"]["weather_description"] == "ಹೆಚ್ಚಾಗಿ ಸ್ವಚ್ಛ ಆಕಾಶ"
        assert data["adverse_warning"]["has_warning"] is True
        assert data["adverse_warning"]["warning_type"] == "rain_spray_delay"
        assert "ಭಾರೀ ಮಳೆ" in data["adverse_warning"]["title"]
        assert len(data["adverse_warning"]["spoken_advisory"]) > 10


def test_rule_1_high_rain_spray_delay_kannada():
    """Rule 1: High rain prob (>60% in 48h) triggers rain_spray_delay in Kannada."""
    rainy_daily = {
        "time": ["2026-09-20", "2026-09-21"],
        "precipitation_sum": [0.0, 22.0],
        "precipitation_probability_max": [10, 75],
        "temperature_2m_max": [29.0, 28.0],
        "temperature_2m_min": [20.0, 20.0],
        "weather_code": [1, 65],
        "wind_speed_10m_max": [10.0, 14.0],
    }
    alert = WeatherService.evaluate_adverse_weather(daily_data=rainy_daily, language="kn")
    assert alert.has_warning is True
    assert alert.warning_type == "rain_spray_delay"
    assert "ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ" in alert.title or "ಭಾರೀ ಮಳೆ" in alert.title
    assert "ಕೀಟನಾಶಕ" in alert.recommendations[0]
    # Spoken advisory length check (< 30 words)
    assert len(alert.spoken_advisory.split()) <= 30


def test_rule_2_heat_stress_low_humidity_hindi():
    """Rule 2: High temp (>35C) + low humidity (<40%) triggers heat_irrigation in Hindi."""
    hot_daily = {
        "time": ["2026-09-20", "2026-09-21"],
        "precipitation_sum": [0.0, 0.0],
        "precipitation_probability_max": [0, 5],
        "temperature_2m_max": [37.5, 38.0],
        "temperature_2m_min": [24.0, 25.0],
        "weather_code": [0, 0],
        "wind_speed_10m_max": [12.0, 15.0],
    }
    curr = {"temperature_2m": 37.0, "relative_humidity_2m": 35}
    alert = WeatherService.evaluate_adverse_weather(daily_data=hot_daily, current_data=curr, language="hi")
    assert alert.has_warning is True
    assert alert.warning_type == "heat_irrigation"
    assert "गर्मी" in alert.title
    assert "सिंचाई" in alert.recommendations[0] or "मल्चिंग" in alert.recommendations[1]
    assert len(alert.spoken_advisory.split()) <= 30


def test_rule_3_high_wind_lodging_telugu():
    """Rule 3: High wind (>25 km/h) triggers wind_lodging in Telugu."""
    windy_daily = {
        "time": ["2026-09-20", "2026-09-21"],
        "precipitation_sum": [0.0, 0.0],
        "precipitation_probability_max": [10, 15],
        "temperature_2m_max": [29.0, 30.0],
        "temperature_2m_min": [21.0, 21.0],
        "weather_code": [1, 2],
        "wind_speed_10m_max": [15.0, 32.0],
    }
    alert = WeatherService.evaluate_adverse_weather(daily_data=windy_daily, language="te")
    assert alert.has_warning is True
    assert alert.warning_type == "wind_lodging"
    assert "గాలుల" in alert.title or "ఊతం" in alert.title
    assert "పిచికారీ" in alert.recommendations[0]
    assert len(alert.spoken_advisory.split()) <= 30


def test_rule_4_fungal_disease_risk_english():
    """Rule 4: High humidity (>85%) + moderate temp (20-28C) triggers fungal_disease_risk in English."""
    humid_daily = {
        "time": ["2026-09-20", "2026-09-21"],
        "precipitation_sum": [2.0, 3.0],
        "precipitation_probability_max": [30, 40],
        "temperature_2m_max": [26.0, 25.0],
        "temperature_2m_min": [19.0, 19.0],
        "weather_code": [3, 3],
        "wind_speed_10m_max": [8.0, 10.0],
    }
    curr = {"temperature_2m": 24.0, "relative_humidity_2m": 90}
    alert = WeatherService.evaluate_adverse_weather(daily_data=humid_daily, current_data=curr, language="en")
    assert alert.has_warning is True
    assert alert.warning_type == "fungal_disease_risk"
    assert "Fungal Disease" in alert.title or "Blast" in alert.title
    assert "scout" in alert.recommendations[0].lower() or "blast" in alert.recommendations[0].lower()
    assert len(alert.spoken_advisory.split()) <= 30


def test_rule_5_dry_spell_warning_kannada():
    """Rule 5: >5 days with <=20% rain prob triggers dry_spell in Kannada."""
    dry_daily = {
        "time": [
            "2026-09-20",
            "2026-09-21",
            "2026-09-22",
            "2026-09-23",
            "2026-09-24",
            "2026-09-25",
            "2026-09-26",
        ],
        "precipitation_sum": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "precipitation_probability_max": [5, 10, 0, 5, 10, 15, 10],
        "temperature_2m_max": [30.0, 31.0, 30.5, 31.0, 32.0, 31.0, 31.0],
        "temperature_2m_min": [20.0, 20.0, 20.0, 21.0, 21.0, 20.0, 20.0],
        "weather_code": [0, 1, 0, 1, 0, 1, 0],
        "wind_speed_10m_max": [10.0, 12.0, 10.0, 11.0, 10.0, 12.0, 10.0],
    }
    curr = {"temperature_2m": 28.0, "relative_humidity_2m": 55}
    alert = WeatherService.evaluate_adverse_weather(daily_data=dry_daily, current_data=curr, language="kn")
    assert alert.has_warning is True
    assert alert.warning_type == "dry_spell"
    assert "ಒಣ ಹವೆ" in alert.title or "ನೀರಿನ ಸಂರಕ್ಷಣೆ" in alert.title
    assert "ಹನಿ ನೀರಾವರಿ" in alert.recommendations[0]
    assert len(alert.spoken_advisory.split()) <= 30


def _daily(mm_tomorrow, prob_tomorrow):
    return {
        "time": ["2026-12-03", "2026-12-04"],
        "precipitation_sum": [0.0, mm_tomorrow],
        "precipitation_probability_max": [10, prob_tomorrow],
    }


def test_rain_tomorrow_alert_numbers_match_forecast():
    alert = WeatherService.rain_tomorrow(_daily(42.37, 90), "en")
    assert alert is not None
    assert alert.date == "2026-12-04" and alert.precipitation_mm == 42.4 and alert.probability == 90
    assert "42.4 mm" in alert.message and "90%" in alert.message
    kn = WeatherService.rain_tomorrow(_daily(42.37, 90), "kn")
    assert "42.4" in kn.message and "2026-12-04" in kn.message


def test_rain_tomorrow_no_alert_for_light_rain_or_missing_data():
    assert WeatherService.rain_tomorrow(_daily(1.0, 20), "en") is None
    assert WeatherService.rain_tomorrow(_daily(None, 95), "en") is None
    assert WeatherService.rain_tomorrow({"time": ["2026-12-03"]}, "en") is None
