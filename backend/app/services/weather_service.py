"""
WeatherService provides hyperlocal weather forecasts, multilingual adverse weather warnings,
agronomic advisory rules, and geocoding using Open-Meteo and OpenStreetMap Nominatim.

Phase 5 Implementation:
- Translates raw Open-Meteo 7-day forecast into actionable agricultural alerts across
  Kannada (kn), Hindi (hi), Telugu (te), and English (en).
- High rain prob (>60% in 48h) -> Delay pesticide/fertilizer spraying; open field drains.
- High temp (>35°C) + low humidity (<40%) -> Increase irrigation; apply mulch.
- High wind (>25 km/h) -> Postpone foliar spray; stake tall crops (banana, maize, sugarcane).
- High humidity (>85%) + moderate temp (20-28°C) -> Fungal disease risk (blast/blight); field inspection.
- Consecutive dry days (>5 days) -> Dry spell warning; prioritize drip over flood.
- Condensed spoken version (<30 words per alert) for emotional TTS voice output.
"""

from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.weather import (
    AdverseWarning,
    GeocodeResult,
    RainTomorrow,
    WeatherCurrent,
    WeatherDaily,
    WeatherResponse,
)

logger = get_logger(__name__)

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"

# Multilingual WMO Weather Code Descriptions
WMO_DESCRIPTIONS: dict[int, dict[str, str]] = {
    0: {"en": "Clear sky", "kn": "ಸ್ವಚ್ಛ ಆಕಾಶ", "hi": "साफ आसमान", "te": "స్వచ్ఛమైన ఆకాశం"},
    1: {
        "en": "Mainly clear",
        "kn": "ಹೆಚ್ಚಾಗಿ ಸ್ವಚ್ಛ ಆಕಾಶ",
        "hi": "मुख्यतः साफ",
        "te": "దాదాపు స్వచ్ఛమైన ఆకాశం",
    },
    2: {
        "en": "Partly cloudy",
        "kn": "ಭಾಗಶಃ ಮೋಡ ಕವಿದ ವಾತಾವರಣ",
        "hi": "आंशिक बादल",
        "te": "పాక్షికంగా మేఘావృతం",
    },
    3: {"en": "Overcast", "kn": "ಮೋಡ ಕವಿದ ವಾತಾವರಣ", "hi": "बादल छाए रहेंगे", "te": "పూర్తిగా మేఘావృతం"},
    45: {"en": "Fog", "kn": "ದಟ್ಟ ಮಂಜು", "hi": "कोहरा", "te": "పొగమంచు"},
    48: {"en": "Depositing rime fog", "kn": "ಹಿಮ ಮಂಜು", "hi": "धुंध व कोहरा", "te": "దట్టమైన పొగమంచు"},
    51: {"en": "Light drizzle", "kn": "ತುಂತುರು ಮಳೆ", "hi": "हल्की बूंदाबांदी", "te": "చిరుజల్లులు"},
    53: {
        "en": "Moderate drizzle",
        "kn": "ಮಧ್ಯಮ ತುಂತುರು ಮಳೆ",
        "hi": "मध्यम बूंदाबांदी",
        "te": "మోస్తరు చిరుజల్లులు",
    },
    55: {
        "en": "Dense drizzle",
        "kn": "ದಟ್ಟ ತುಂತುರು ಮಳೆ",
        "hi": "घनी बूंदाबांदी",
        "te": "దట్టమైన చిరుజల్లులు",
    },
    61: {"en": "Slight rain", "kn": "ಲಘು ಮಳೆ", "hi": "हल्की बारिश", "te": "తేలికపాటి వర్షం"},
    63: {"en": "Moderate rain", "kn": "ಮಧ್ಯಮ ಮಳೆ", "hi": "मध्यम बारिश", "te": "మోస్తరు వర్షం"},
    65: {"en": "Heavy rain", "kn": "ಭಾರೀ ಮಳೆ", "hi": "भारी बारिश", "te": "భారీ వర్షం"},
    71: {"en": "Slight snow", "kn": "ಲಘು ಹಿಮಪಾತ", "hi": "हल्की बर्फबारी", "te": "తేలికపాటి మంచు"},
    73: {"en": "Moderate snow", "kn": "ಮಧ್ಯಮ ಹಿಮಪಾತ", "hi": "मध्यम बर्फबारी", "te": "మోస్తరు మంచు"},
    75: {"en": "Heavy snow", "kn": "ಭಾರೀ ಹಿಮಪಾತ", "hi": "भारी बर्फबारी", "te": "భారీ మంచు"},
    80: {
        "en": "Slight rain showers",
        "kn": "ಲಘು ಮಳೆ ತುಂತುರು",
        "hi": "हल्की बौछारें",
        "te": "తేలికపాటి జల్లులు",
    },
    81: {
        "en": "Moderate rain showers",
        "kn": "ಮಧ್ಯಮ ಮಳೆ ಜಡಿ",
        "hi": "मध्यम बौछारें",
        "te": "మోస్తరు వర్షపు జల్లులు",
    },
    82: {
        "en": "Violent rain showers",
        "kn": "ತೀವ್ರ ಮಳೆ ಜಡಿ",
        "hi": "तेज बौछारें",
        "te": "భారీ వర్షపు జల్లులు",
    },
    95: {
        "en": "Thunderstorm",
        "kn": "ಗುಡುಗು ಮಿಂಚಿನ ಮಳೆ",
        "hi": "गरज के साथ बारिश",
        "te": "ఉరుములతో కూడిన వర్ಷం",
    },
    96: {
        "en": "Thunderstorm with slight hail",
        "kn": "ಆಲಿಕಲ್ಲು ಸಹಿತ ಗುಡುಗು ಮಳೆ",
        "hi": "ओलों के साथ आंधी-बारिश",
        "te": "వడగండ్ల వాన",
    },
    99: {
        "en": "Thunderstorm with heavy hail",
        "kn": "ಭಾರೀ ಆಲಿಕಲ್ಲು ಸಹಿತ ಚಂಡಮಾರುತ",
        "hi": "भारी ओलावृष्टि एवं तूफान",
        "te": "తీవ్ర వడగండ్ల తుఫాను",
    },
}


class WeatherService:
    """Service class for retrieving weather data and generating multilingual agricultural warnings."""

    @staticmethod
    def get_weather_description(code: int, language: str = "en") -> str:
        """Translates WMO weather code into readable localized description."""
        lang = language if language in ["kn", "hi", "te", "en"] else "en"
        desc_dict = WMO_DESCRIPTIONS.get(code, {})
        return desc_dict.get(lang, desc_dict.get("en", "Variable weather"))

    @staticmethod
    def evaluate_adverse_weather(
        daily_data: dict[str, Any],
        current_data: dict[str, Any] | None = None,
        language: str = "en",
        crop_name: str | None = None,
    ) -> AdverseWarning:
        """
        Translates raw Open-Meteo 7-day forecast into actionable agricultural alerts across
        Kannada (kn), Hindi (hi), Telugu (te), and English (en).

        Agronomic Rules Engine:
        1. Severe Hail & Thunderstorm (WMO 96, 99)
        2. High Rain Prob (>60% in next 48h) or Heavy Rain (>=15mm) -> Delay pesticide spraying & open drains.
        3. High Wind (>25 km/h) -> Postpone foliar sprays & stake tall crops.
        4. Heat Stress (>35°C) + Low Humidity (<40%) -> Morning/evening irrigation & mulching.
        5. Fungal Disease Risk (>85% humidity + 20-28°C) -> Scout for blast/blight.
        6. Extended Dry Spell (>5 consecutive days without rain in summer/kharif) -> Prioritize drip.
        7. Frost Risk (min temp <= 5°C).
        8. Favorable Weather (no triggers).
        """
        try:
            lang = language if language in ["kn", "hi", "te", "en"] else "en"

            probs = daily_data.get("precipitation_probability_max", [])
            rain_sums = daily_data.get("precipitation_sum", [])
            max_temps = daily_data.get("temperature_2m_max", [])
            min_temps = daily_data.get("temperature_2m_min", [])
            codes = daily_data.get("weather_code", [])
            wind_speeds = daily_data.get("wind_speed_10m_max", [])

            # Next 48 hours metrics (Days 0 and 1)
            p0 = probs[0] if len(probs) > 0 and probs[0] is not None else 0
            p1 = probs[1] if len(probs) > 1 and probs[1] is not None else 0
            max_p_48h = max(p0, p1)

            r0 = rain_sums[0] if len(rain_sums) > 0 and rain_sums[0] is not None else 0.0
            r1 = rain_sums[1] if len(rain_sums) > 1 and rain_sums[1] is not None else 0.0
            sum_rain_48h = round(r0 + r1, 1)

            max_t0 = max_temps[0] if len(max_temps) > 0 and max_temps[0] is not None else 28.0
            max_t1 = max_temps[1] if len(max_temps) > 1 and max_temps[1] is not None else 28.0
            max_temp_48h = max(max_t0, max_t1)

            min_t1 = min_temps[1] if len(min_temps) > 1 and min_temps[1] is not None else 18.0
            code1 = codes[1] if len(codes) > 1 and codes[1] is not None else (codes[0] if codes else 0)
            wind1 = wind_speeds[1] if len(wind_speeds) > 1 and wind_speeds[1] is not None else 10.0

            curr_hum = current_data.get("relative_humidity_2m", 65) if current_data else 65
            curr_temp = current_data.get("temperature_2m", 25.0) if current_data else 25.0

            # 1. Hailstorm & Severe Thunderstorm Alert (WMO 96, 99)
            if code1 in [96, 99]:
                return AdverseWarning(
                    has_warning=True,
                    severity="severe",
                    warning_type="hail_storm",
                    language=lang,
                    title={
                        "kn": "ತೀವ್ರ ಆಲಿಕಲ್ಲು ಮತ್ತು ಗುಡುಗು ಸಹಿತ ಮಳೆ ಎಚ್ಚರಿಕೆ",
                        "hi": "गंभीर ओलावृष्टि एवं आंधी-तूफान की चेतावनी",
                        "te": "తీవ్ర వడగండ్ల వాన మరియు ఉరుముల హెచ్చరిక",
                        "en": "Severe Hailstorm & Thunderstorm Warning",
                    }[lang],
                    description={
                        "kn": "ನಾಳೆ ಆಲಿಕಲ್ಲು ಮತ್ತು ಬಿರುಗಾಳಿ ಸಹಿತ ತೀವ್ರ ಮಳೆಯಾಗುವ ಸಾಧ್ಯತೆಯಿದೆ. ಬೆಳೆ ನೆಲಕಚ್ಚುವ ಅಪಾಯವಿದೆ.",
                        "hi": "कल ओलावृष्टि और तेज आंधी के साथ भारी बारिश का अनुमान है। फसलों के गिरने का भारी जोखिम है।",
                        "te": "రేపు వడగండ్ల వాన మరియు ఈదురు గాలులు వీచే అవకాశం ఉంది. పంట దెబ్బతినే ప్రమాదం ఉంది.",
                        "en": "Severe thunderstorms with hail forecast tomorrow. High risk of crop lodging and leaf damage.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ರಸಗೊಬ್ಬರ ಹಾಗೂ ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆಯನ್ನು ಸಂಪೂರ್ಣವಾಗಿ ಮುಂದೂಡಿ.",
                            "ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ತಡೆಯಲು ಬದುಗಳ ಚರಂಡಿಗಳನ್ನು ತಕ್ಷಣ ತೆರೆಯಿರಿ.",
                            "ಕೊಯ್ಲು ಮಾಡಿದ ಬೆಳೆ ಹಾಗೂ ನರ್ಸರಿ ಸಸಿಗಳನ್ನು ಟಾರ್ಪಲಿನ್ ಹೊದಿಕೆಯಿಂದ ರಕ್ಷಿಸಿ.",
                        ],
                        "hi": [
                            "कीटनाशक और उर्वरक छिड़काव तुरंत स्थगित करें।",
                            "खेत में पानी भरने से रोकने के लिए जल निकासी नालियों को खोलें।",
                            "कटी हुई फसल और नर्सरी के पौधों को तिरपाल से ढकें।",
                        ],
                        "te": [
                            "పురుగుమందులు మరియు ఎరువుల పిచికారీని వెంటనే ఆపండి.",
                            "పొలంలో నీరు నిలవకుండా కాలువలను శుభ్రం చేయండి.",
                            "కోసిన పంటను సురక్షిత ప్రదేశంలో భద్రపరచండి.",
                        ],
                        "en": [
                            "Postpone all chemical spraying and fertilizer applications immediately.",
                            "Clear field drainage canals to prevent water stagnation and root suffocation.",
                            "Protect nursery beds and harvested produce under secure waterproof tarpaulins.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": "ರೈತ ಬಾಂಧವರೇ, ನಾಳೆ ಆಲಿಕಲ್ಲು ಮಳೆಯಾಗುವ ಸಾಧ್ಯತೆಯಿದೆ. ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆ ತಕ್ಷಣ ನಿಲ್ಲಿಸಿ ಹಾಗೂ ಚರಂಡಿಗಳನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ.",
                        "hi": "किसान भाइयों, कल ओलावृष्टि की संभावना है। कीटनाशक छिड़काव रोकें और जल निकासी सुनिश्चित करें।",
                        "te": "రైతు సోదరులారా, రేపు వడగండ్ల వాన పడే అవకాశం ఉంది. పిచికారీ వెంటనే ఆపండి.",
                        "en": "Severe hail warning for tomorrow. Postpone spraying immediately and secure drainage canals.",
                    }[lang],
                )

            # 2. High Rain Probability (> 60% in next 48h) or Heavy Rain (>= 15mm)
            if max_p_48h >= settings.rain_alert_probability or sum_rain_48h >= 15.0:
                sev = "severe" if sum_rain_48h >= 30.0 else "moderate"
                return AdverseWarning(
                    has_warning=True,
                    severity=sev,
                    warning_type="rain_spray_delay",
                    language=lang,
                    title={
                        "kn": "ಭಾರೀ ಮಳೆ ಮುನ್ಸೂಚನೆ — ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ",
                        "hi": "भारी बारिश का अलर्ट — कीटनाशक छिड़काव स्थगित करें",
                        "te": "భారీ వర్ష సూచన — పురుగుమందుల పిచికారీ వాయిదా వేయండి",
                        "en": "Heavy Rain Alert — Postpone Chemical Spraying",
                    }[lang],
                    description={
                        "kn": f"ಮುಂದಿನ 48 ಗಂಟೆಗಳಲ್ಲಿ ಶೇ. {max_p_48h}% ಮಳೆಯಾಗುವ ಸಂಭವವಿದ್ದು ({sum_rain_48h} ಮಿ.ಮೀ), ಹೊಲದಲ್ಲಿ ನೀರು ನಿಲ್ಲುವ ಸಾಧ್ಯತೆಯಿದೆ.",
                        "hi": f"अगले 48 घंटों में {max_p_48h}% बारिश ({sum_rain_48h} मिमी) की संभावना है। खेत में जलभराव का खतरा है।",
                        "te": f"రాబోయే 48 గంటల్లో {max_p_48h}% వర్షం ({sum_rain_48h} మి.మీ) కురిసే అవకాశం ఉంది.",
                        "en": f"High rain probability of {max_p_48h}% ({sum_rain_48h}mm) expected in next 48 hours.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ಕೀಟನಾಶಕ, ಶಿಲೀಂಧ್ರನಾಶಕ ಅಥವಾ ರಸಗೊಬ್ಬರ ಸಿಂಪಡಣೆಯನ್ನು ಮುಂದೂಡಿ (ಮಳೆಗೆ ಔಷಧ ತೊಳೆದುಹೋಗುತ್ತದೆ).",
                            "ಬದುಗಳ ತೂಬುಗಳನ್ನು ತೆರೆದು ಹೆಚ್ಚುವರಿ ನೀರು ಸರಾಗವಾಗಿ ಹೊರಹೋಗಲು ಚರಂಡಿಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ.",
                            "ಕೊಯ್ಲು ಮಾಡಿದ ಬೆಳೆಯನ್ನು ತಕ್ಷಣ ಒಣ ಜಾಗಕ್ಕೆ ಸ್ಥಳಾಂತರಿಸಿ.",
                        ],
                        "hi": [
                            "कीटनाशक या उर्वरक का छिड़काव तुरंत टालें (बारिश से दवा बह जाएगी)।",
                            "खेत से अतिरिक्त पानी निकालने के लिए नालियों को साफ करें।",
                            "कटी हुई फसल को सुरक्षित सूखे स्थान पर रखें।",
                        ],
                        "te": [
                            "పురుగుమందులు మరియు ఎరువుల పిచికారీని వాయిదా వేయండి.",
                            "పొలంలో నీరు నిల్వ ఉండకుండా డ్రైనేజీ కాలువలను శుభ్రం చేయండి.",
                            "కోసిన పంటను సురక్షితమైన ప్రదేశానికి తరలించండి.",
                        ],
                        "en": [
                            "Postpone spraying pesticides, fungicides, and fertilizers (rain will wash them away).",
                            "Clear drainage channels to prevent waterlogging and root asphyxiation.",
                            "Move harvested produce to covered, elevated storage immediately.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": f"ಮುಂದಿನ 48 ಗಂಟೆಗಳಲ್ಲಿ ಶೇ. {max_p_48h} ಮಳೆಯಾಗಲಿದೆ. ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ ಹಾಗೂ ಹೊಲದ ಚರಂಡಿಗಳನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ.",
                        "hi": f"अगले 48 घंटों में {max_p_48h} प्रतिशत बारिश होगी। कीटनाशक छिड़काव टालें और जल निकासी साफ रखें।",
                        "te": f"రాబోయే 48 గంటల్లో {max_p_48h} శాతం వర్షం పడనుంది. పురుగుమందుల పిచికారీని వాయిదా వేయండి.",
                        "en": f"Heavy rain of {max_p_48h}% expected. Postpone chemical sprays and keep drainage channels clear.",
                    }[lang],
                )

            # 3. High Wind (> 25 km/h)
            if wind1 >= 25.0:
                return AdverseWarning(
                    has_warning=True,
                    severity="moderate",
                    warning_type="wind_lodging",
                    language=lang,
                    title={
                        "kn": "ಬಲವಾದ ಗಾಳಿಯ ಮುನ್ಸೂಚನೆ — ಬೆಳೆಗಳಿಗೆ ಆಸರೆ ನೀಡಿ",
                        "hi": "तेज हवा की चेतावनी — फसलों को सहारा दें",
                        "te": "ఈదురు గాలుల హెచ్చరిక — పంటలకు ఊతం ఇవ్వండి",
                        "en": "High Wind Advisory — Crop Staking Required",
                    }[lang],
                    description={
                        "kn": f"ಗಂಟೆಗೆ {round(wind1, 1)} ಕಿ.ಮೀ ವೇಗದಲ್ಲಿ ಬಲವಾದ ಗಾಳಿ ಬೀಸುವ ಸಾಧ್ಯತೆಯಿದೆ.",
                        "hi": f"हवा की गति {round(wind1, 1)} किमी/घंटा तक पहुंचने का अनुमान है।",
                        "te": f"గాలి వేగం గంటకు {round(wind1, 1)} కి.మీ వరకు వీచే అవకాశం ఉంది.",
                        "en": f"Wind gusts up to {round(wind1, 1)} km/h forecast across the area.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ಔಷಧ ಪೋಲಾಗುವುದನ್ನು ತಪ್ಪಿಸಲು ಎಲೆಗಳ ಮೇಲೆ ಸಿಂಪಡಣೆ ಮಾಡುವುದನ್ನು ನಿಲ್ಲಿಸಿ.",
                            "ಬಾಳೆ, ಮೆಕ್ಕೆಜೋಳ, ಕಬ್ಬು ಮತ್ತು ಟೊಮೆಟೊ ಬೆಳೆಗಳಿಗೆ ಕೋಲುಗಳ ಆಸರೆ (Staking) ನೀಡಿ.",
                            "ಪಾಲಿಹೌಸ್ ಮತ್ತು ನರ್ಸರಿ ನೆಟ್‌ಗಳನ್ನು ಬಿಗಿಗೊಳಿಸಿ.",
                        ],
                        "hi": [
                            "दवा के बहाव को रोकने के लिए पर्णीय छिड़काव स्थगित करें।",
                            "केला, मक्का, गन्ना और टमाटर की फसलों को बांस या रस्सी से सहारा दें।",
                            "पॉलीहाउस और नर्सरी नेट को मजबूती से बांधें।",
                        ],
                        "te": [
                            "మందుల పిచికారీని తాత్కాలికంగా ఆపండి.",
                            "అరటి, మొక్కజొన్న, చెరకు పంటలకు కర్రలతో ఊతం ఇవ్వండి.",
                            "పాలిహౌస్ నెట్లను భద్రపరచండి.",
                        ],
                        "en": [
                            "Postpone foliar chemical spraying to prevent drift and chemical wastage.",
                            "Provide physical support (staking/propping) for tall crops like banana, maize, sugarcane, and tomato.",
                            "Inspect and secure greenhouse polythene and nursery netting.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": f"ಗಂಟೆಗೆ {round(wind1, 0):.0f} ಕಿಲೋಮೀಟರ್ ವೇಗದಲ್ಲಿ ಗಾಳಿ ಬೀಸಲಿದೆ. ಸಿಂಪಡಣೆ ನಿಲ್ಲಿಸಿ ಮತ್ತು ಬಾಳೆ, ಮೆಕ್ಕೆಜೋಳ ಬೆಳೆಗಳಿಗೆ ಆಸರೆ ಕೊಡಿ.",
                        "hi": f"तेज हवाएं {round(wind1, 0):.0f} किमी प्रति घंटे की गति से चलेंगी। छिड़काव रोकें और फसलों को सहारा दें।",
                        "te": "తీవ్రమైన గాలులు వీచనున్నాయి. పిచికారీ ఆపండి మరియు అరటి, మొక్కజొన్న పంటలకు కర్రల సహాయం అందించండి.",
                        "en": f"High wind warning of {round(wind1, 0):.0f} km/h. Postpone foliar spraying and stake tall crops.",
                    }[lang],
                )

            # 4. Heat Stress (> 35°C) + Low Humidity (< 40%)
            if max_temp_48h >= 35.0 and curr_hum <= 45:
                return AdverseWarning(
                    has_warning=True,
                    severity="moderate",
                    warning_type="heat_irrigation",
                    language=lang,
                    title={
                        "kn": "ತೀವ್ರ ಬಿಸಿಲು ಮತ್ತು ತೇವಾಂಶ ಕೊರತೆ ಎಚ್ಚರಿಕೆ",
                        "hi": "तीव्र गर्मी एवं शुष्क मौसम अलर्ट",
                        "te": "తీవ్ర ఎండ మరియు తేమ కొరత హెచ్చరిక",
                        "en": "Heat Stress & Low Humidity Alert",
                    }[lang],
                    description={
                        "kn": f"ಗರಿಷ್ಠ ತಾಪಮಾನ {max_temp_48h:.1f}°C ತಲುಪಲಿದ್ದು, ಗಾಳಿಯ ತೇವಾಂಶವು ಶೇ. {curr_hum}% ಕ್ಕೆ ಇಳಿಯಲಿದೆ.",
                        "hi": f"तापमान {max_temp_48h:.1f}°C तक पहुंचेगा और आर्द्रता {curr_hum}% तक गिर सकती है।",
                        "te": f"ఉష్ణోగ్రత {max_temp_48h:.1f}°C కి చేరుకుంటుంది, గాలిలో తేమ {curr_hum}% కి పడిపోతుంది.",
                        "en": f"Maximum temperature reaching {max_temp_48h:.1f}°C with relative humidity dropping to {curr_hum}%.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ನೀರು ಆವಿಯಾಗುವುದನ್ನು ತಡೆಯಲು ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ ವೇಳೆ ಲಘು ನೀರಾವರಿ ನೀಡಿ.",
                            "ಮಣ್ಣಿನಲ್ಲಿ ತೇವಾಂಶ ಉಳಿಸಿಕೊಳ್ಳಲು ಗಿಡಗಳ ಬುಡಕ್ಕೆ ಒಣಹುಲ್ಲಿನ ಹೊದಿಕೆ (Mulching) ಹಾಕಿ.",
                            "ಜಾನುವಾರುಗಳಿಗೆ ನೆರಳಿನ ವ್ಯವಸ್ಥೆ ಮಾಡಿ ಮತ್ತು ಶುದ್ಧ ಕುಡಿಯುವ ನೀರು ಒದಗಿಸಿ.",
                        ],
                        "hi": [
                            "वाष्पीकरण रोकने के लिए सुबह या शाम के समय हल्की सिंचाई करें।",
                            "नमी बनाए रखने के लिए पौधों की जड़ों में मल्चिंग (घास-फूंस) लगाएं।",
                            "पशुओं को छायादार स्थान और पर्याप्त पीने का पानी दें।",
                        ],
                        "te": [
                            "ఉదయం లేదా సాయంత్రం వేళల్లో నీటి తడులు అందించండి.",
                            "నేలలో తేమను నిలుపుకోవడానికి మల్చింగ్ ఏర్పాటు చేయండి.",
                            "పశువులకు తగినంత తాగునీరు మరియు నీడ కల్పించండి.",
                        ],
                        "en": [
                            "Irrigate early in the morning or late evening to minimize evaporative loss.",
                            "Apply organic straw mulch around plant basins to conserve soil moisture.",
                            "Ensure farm livestock have shaded shelters and ample clean drinking water.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": f"ತಾಪಮಾನ {max_temp_48h:.0f} ಡಿಗ್ರಿಗೆ ಏರಲಿದೆ. ಬೆಳೆ ಬಾಡುವಿಕೆ ತಡೆಯಲು ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ ನೀರಾವರಿ ನೀಡಿ ಮತ್ತು ಹೊದಿಕೆ ಬಳಸಿ.",
                        "hi": f"तापमान {max_temp_48h:.0f} डिग्री तक पहुंचेगा। फसलों को बचाने के लिए सुबह-शाम सिंचाई करें और मल्चिंग अपनाएं।",
                        "te": "తీవ్రమైన ఎండల వల్ల పంటలు వాడిపోయే ప్రమాదం ఉంది. ఉదయం లేదా సాయంత్రం నీరందించండి.",
                        "en": f"Heat stress alert of {max_temp_48h:.0f} degrees. Irrigate during cool morning or evening hours and apply mulch.",
                    }[lang],
                )

            # 5. Fungal Disease Risk: High Humidity (> 85%) + Moderate Temp (20-28°C)
            if curr_hum >= 85 and 20.0 <= curr_temp <= 28.5:
                return AdverseWarning(
                    has_warning=True,
                    severity="moderate",
                    warning_type="fungal_disease_risk",
                    language=lang,
                    title={
                        "kn": "ಶಿಲೀಂಧ್ರ ರೋಗ (ಕರಗು/ಬೆಂಕಿ ರೋಗ) ಹರಡುವ ಎಚ್ಚರಿಕೆ",
                        "hi": "फफूंद जनित रोगों (झुलसा/ब्लास्ट) का भारी खतरा",
                        "te": "శిలీంధ్ర తెగుళ్ల (బ్లాస్ట్/మాడు) ముప్పు హెచ్చరిక",
                        "en": "High Fungal Disease Risk (Blast / Blight Warning)",
                    }[lang],
                    description={
                        "kn": f"ಹೆಚ್ಚಿನ ಗಾಳಿಯ ತೇವಾಂಶ ({curr_hum}%) ಮತ್ತು ಮಧ್ಯಮ ತಾಪಮಾನವು ({curr_temp:.1f}°C) ಶಿಲೀಂಧ್ರ ಬೆಳವಣಿಗೆಗೆ ಪ್ರಶಸ್ತವಾಗಿದೆ.",
                        "hi": f"उच्च आर्द्रता ({curr_hum}%) और मध्यम तापमान ({curr_temp:.1f}°C) फफूंद संक्रमण के लिए अनुकूल है।",
                        "te": f"అధిక తేమ ({curr_hum}%) మరియు అనుకూల ఉష్ణోగ్రత వల్ల తెగుళ్లు వ్యాపించే ప్రమాదం ఉంది.",
                        "en": f"High relative humidity of {curr_hum}% with moderate temperature ({curr_temp:.1f}°C) creates ideal micro-climate for fungal spores.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ರಾಗಿ, ಭತ್ತ ಮತ್ತು ತರಕಾರಿ ಬೆಳೆಗಳಲ್ಲಿ ಬೆಂಕಿ ರೋಗ (Blast) ಹಾಗೂ ಎಲೆ ಚುಕ್ಕೆ ಲಕ್ಷಣಗಳಿಗಾಗಿ ಸೂಕ್ಷ್ಮವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
                            "ರೋಗ ಲಕ್ಷಣ ಕಂಡಲ್ಲಿ ಮುಂಜಾಗ್ರತಾ ಕ್ರಮವಾಗಿ ಬೇವಿನ ಎಣ್ಣೆ (3 ಮಿ.ಲೀ/ಲೀ) ಅಥವಾ ಟ್ರೈಕೋಡರ್ಮಾ ಬಳಸಿ.",
                            "ಗಿಡಗಳ ಮಧ್ಯೆ ಗಾಳಿಯಾಡಲು ಅನಗತ್ಯ ಕಳೆಗಳನ್ನು ತೆಗೆದುಹಾಕಿ.",
                        ],
                        "hi": [
                            "धान, रागी और सब्जियों में झुलसा और धब्बा रोगों की नियमित निगरानी करें।",
                            "लक्षण दिखने पर ट्राइकोडर्मा या नीम का तेल (3 मिली/लीटर) का प्रयोग करें।",
                            "हवा के संचार के लिए अनावश्यक खरपतवार हटाएं।",
                        ],
                        "te": [
                            "వరి, రాగి మరియు కూరగాయల పంటలలో మచ్చల తెగులు గమనించండి.",
                            "నివారణగా ట్రైకోడెర్మా లేదా వేప నూనె పిచికారీ చేయండి.",
                            "పొలంలో కలుపు మొక్కలను తొలగించండి.",
                        ],
                        "en": [
                            "Closely scout field crops (paddy, ragi, vegetables) for leaf blast and blight lesions.",
                            "Apply prophylactic bio-fungicide (Trichoderma viride @ 5g/L) or neem oil if spots appear.",
                            "Ensure proper aeration between plant rows by removing dense weed growth.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": "ಹೆಚ್ಚಿನ ತೇವಾಂಶದಿಂದ ಶಿಲೀಂಧ್ರ ರೋಗ ಬರುವ ಸಾಧ್ಯತೆಯಿದೆ. ರಾಗಿ, ಭತ್ತದ ಬೆಳೆಗಳನ್ನು ಸೂಕ್ಷ್ಮವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
                        "hi": "मौसम में अधिक नमी से फफूंद रोग का खतरा है। फसलों का तुरंत निरीक्षण करें।",
                        "te": "అధిక తేమ వల్ల శిలీంధ్ర తెగుళ్లు వచ్చే అవకాశం ఉంది. మీ పంటను నిశితంగా పరిశీలించండి.",
                        "en": "Fungal disease alert: High humidity promotes blast and blight. Inspect your field crops closely.",
                    }[lang],
                )

            # 6. Extended Dry Spell Check (> 5 days without rain in forecast)
            p_first_5 = [p for p in probs[:5] if p is not None]
            r_first_5 = [r for r in rain_sums[:5] if r is not None]
            if len(p_first_5) >= 5 and max(p_first_5) <= 20 and sum(r_first_5) < 2.0:
                return AdverseWarning(
                    has_warning=True,
                    severity="moderate",
                    warning_type="dry_spell",
                    language=lang,
                    title={
                        "kn": "ಒಣ ಹವೆ ಮುನ್ಸೂಚನೆ — ನೀರಿನ ಸಂರಕ್ಷಣೆ ಮಾಡಿ",
                        "hi": "सूखा दौर चेतावनी — जल संरक्षण अपनाएं",
                        "te": "బెట్ట పరిస్థితుల హెచ్చరిక — నీటి పొదుపు",
                        "en": "Extended Dry Spell Warning — Conserve Water",
                    }[lang],
                    description={
                        "kn": "ಮುಂದಿನ 5-7 ದಿನಗಳಲ್ಲಿ ಮಳೆಯಿಲ್ಲದೆ ನಿರಂತರ ಒಣ ಹವೆ ಮುಂದುವರಿಯಲಿದೆ.",
                        "hi": "अगले 5-7 दिनों में बारिश की कोई संभावना नहीं है, लगातार सूखा रहेगा।",
                        "te": "రాబోయే 5-7 రోజుల్లో వర్షం లేక పొడి వాతావరణం కొనసాగుతుంది.",
                        "en": "No significant rainfall forecasted over the next 5 to 7 days.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ಕಾಲುವೆ ಹರಿವು ನೀರಾವರಿ ಬದಲು ಹನಿ ನೀರಾವರಿಗೆ ಆದ್ಯತೆ ನೀಡಿ (ಶೇ. 50 ರಷ್ಟು ನೀರು ಉಳಿತಾಯ).",
                            "ಬೆಳೆಗಳ ಬಾಡುವಿಕೆ ತಡೆಯಲು ಸಾಲುಗಳ ಮಧ್ಯೆ ಲಘು ಎಡೆಕುಂಟೆ ಹೊಡೆದು ತೇವಾಂಶ ಕಾಪಾಡಿ.",
                        ],
                        "hi": [
                            "बाढ़ सिंचाई के बजाय ड्रिप (टपक) सिंचाई को प्राथमिकता दें।",
                            "मिट्टी की ऊपरी परत की जुताई करके नमी को उड़ने से रोकें।",
                        ],
                        "te": [
                            "తుంపర లేదా బిందు సేద్యం (డ్రిప్) ద్వారా నీటిని పొదుపుగా వాడండి.",
                            "నేలలో తేమ ఆరిపోకుండా అంతర కృషి చేయండి.",
                        ],
                        "en": [
                            "Prioritize precision drip irrigation over flood furrow methods (saves up to 50% water).",
                            "Perform shallow inter-cultivation / dust mulching to break capillary moisture loss.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": "ಮುಂದಿನ ವಾರ ಮಳೆಯಿಲ್ಲದೆ ಒಣ ಹವೆ ಇರಲಿದೆ. ಹನಿ ನೀರಾವರಿ ಬಳಸಿ ನೀರನ್ನು ಮಿತವ್ಯಯವಾಗಿ ಉಪಯೋಗಿಸಿ.",
                        "hi": "लगातार सूखे मौसम का अनुमान है। पानी बचाने के लिए ड्रिप सिंचाई अपनाएं।",
                        "te": "వర్షాలు లేక బెట్ట వాతావరణం ఉంటుంది. బిందు సేద్యం ద్వారా నీటిని పొదుపుగా అందించండి.",
                        "en": "Dry spell warning: No rain in 7-day forecast. Prioritize drip irrigation and conserve water.",
                    }[lang],
                )

            # 7. Frost Warning
            if min_t1 <= 5.0:
                return AdverseWarning(
                    has_warning=True,
                    severity="moderate",
                    warning_type="frost",
                    language=lang,
                    title={
                        "kn": "ಶೀತ ಅಲೆ ಮತ್ತು ಹಿಮಪಾತ ಎಚ್ಚರಿಕೆ",
                        "hi": "पाला एवं शीतलहर चेतावनी",
                        "te": "తీవ్ర చలి మరియు మంచు హెచ్చరిక",
                        "en": "Frost & Cold Stress Warning",
                    }[lang],
                    description={
                        "kn": f"ಕನಿಷ್ಠ ತಾಪಮಾನ {min_t1}°C ಕ್ಕೆ ಇಳಿಯಲಿದ್ದು, ಎಳೆಯ ಸಸಿಗಳಿಗೆ ಹಾನಿಯಾಗುವ ಸಾಧ್ಯತೆಯಿದೆ.",
                        "hi": f"न्यूनतम तापमान {min_t1}°C तक गिरेगा, जिससे छोटे पौधों को नुकसान हो सकता है।",
                        "te": f"రాత్రి ఉష్ణోగ్రత {min_t1}°C కి పడిపోతుంది, లేత మొక్కలు దెబ్బతినే ప్రమాదం ఉంది.",
                        "en": f"Minimum temperatures dropping to {min_t1}°C with frost hazard for young crops.",
                    }[lang],
                    recommendations={
                        "kn": [
                            "ಮಣ್ಣಿನ ತಾಪಮಾನ ಕಾಯ್ದುಕೊಳ್ಳಲು ಸಂಜೆ ವೇಳೆ ಲಘು ನೀರಾವರಿ ನೀಡಿ.",
                            "ಸೂಕ್ಷ್ಮ ಸಸಿಗಳನ್ನು ಒಣಹುಲ್ಲು ಅಥವಾ ಪ್ಲಾಸ್ಟಿಕ್ ಹೊದಿಕೆಯಿಂದ ಮುಚ್ಚಿ.",
                        ],
                        "hi": [
                            "मिट्टी का तापमान बनाए रखने के लिए शाम के समय हल्की सिंचाई करें।",
                            "संवेदनशील छोटे पौधों को पुआल या घास से ढकें।",
                        ],
                        "te": [
                            "నేల వేడిని కాపాడేందుకు సాయంత్రం వేళల్లో లఘు తడులు ఇవ్వండి.",
                            "లేత మొలకలను గడ్డితో కప్పి ఉంచండి.",
                        ],
                        "en": [
                            "Apply light evening irrigation to release soil latent heat during cold nights.",
                            "Cover sensitive nursery seedlings with straw or agro-netting.",
                        ],
                    }[lang],
                    spoken_advisory={
                        "kn": f"ರಾತ್ರಿ ತಾಪಮಾನ {min_t1:.0f} ಡಿಗ್ರಿಗೆ ಇಳಿಯಲಿದೆ. ಸಸಿಗಳನ್ನು ರಕ್ಷಿಸಲು ಸಂಜೆ ವೇಳೆ ಲಘು ನೀರಾವರಿ ನೀಡಿ.",
                        "hi": f"तापमान {min_t1:.0f} डिग्री तक गिरेगा। पाले से बचाव के लिए शाम को हल्की सिंचाई करें।",
                        "te": "తీవ్ర చలి వల్ల పంటకు నష్టం జరగకుండా సాయంత్రం నీరందించండి.",
                        "en": f"Frost warning: Minimum temperature {min_t1:.0f} degrees. Apply evening irrigation to protect seedlings.",
                    }[lang],
                )

            # 8. Favorable Weather
            return AdverseWarning(
                has_warning=False,
                severity="none",
                warning_type="favorable",
                language=lang,
                title={
                    "kn": "ಅನುಕೂಲಕರ ಹವಾಮಾನ ಪರಿಸ್ಥಿತಿ",
                    "hi": "अनुकूल मौसम — सामान्य कृषि कार्य",
                    "te": "అనుకూలమైన వాతావరణం",
                    "en": "Favorable Weather Conditions",
                }[lang],
                description={
                    "kn": "ಮುಂದಿನ ದಿನಗಳಲ್ಲಿ ಯಾವುದೇ ಪ್ರತಿಕೂಲ ಹವಾಮಾನವಿಲ್ಲ. ಸಾಮಾನ್ಯ ಕೃಷಿ ಕೆಲಸಗಳಿಗೆ ಉತ್ತಮ ಸಮಯ.",
                    "hi": "आगामी दिनों में मौसम सामान्य और अनुकूल रहेगा। नियमित कृषि कार्यों के लिए उपयुक्त समय।",
                    "te": "వాతావరణం అనుకూలంగా ఉంది. వ్యవసాయ పనులను నిరభ్యంతరంగా కొనసాగించవచ్చు.",
                    "en": "No adverse weather detected. Suitable for standard field operations and routine monitoring.",
                }[lang],
                recommendations={
                    "kn": ["ಗೊಬ್ಬರ ನೀಡಿಕೆ, ಕಳೆ ಕೀಳುವಿಕೆ ಮತ್ತು ನಿಯಮಿತ ಕೃಷಿ ನಿರ್ವಹಣೆಗೆ ಇದು ಸೂಕ್ತ ಸಮಯ."],
                    "hi": ["खाद देने, निराई-गुड़ाई और सामान्य फसल देखभाल के लिए यह उत्तम समय है।"],
                    "te": ["ఎరువులు వేయడం, కలుపు తీయడం మరియు సాధారణ పనులకు ఇది అనుకూల సమయం."],
                    "en": ["Optimal window for routine fertilization, weeding, and crop inspection."],
                }[lang],
                spoken_advisory={
                    "kn": "ಇಂದು ಹವಾಮಾನ ಅನುಕೂಲಕರವಾಗಿದೆ. ಸಾಮಾನ್ಯ ಕೃಷಿ ಕೆಲಸಗಳನ್ನು ಮುಂದುವರಿಸಬಹುದು.",
                    "hi": "मौसम अनुकूल है। नियमित कृषि कार्य सामान्य रूप से किए जा सकते हैं।",
                    "te": "వాతావరణం అనుకూలంగా ఉంది. సాధారణ వ్యవసాయ పనులు చేసుకోవచ్చు.",
                    "en": "Weather is favorable today. You can proceed with standard farm operations.",
                }[lang],
            )

        except Exception as exc:
            logger.warning(f"Failed evaluating adverse weather: {exc}")
            return AdverseWarning(
                has_warning=False,
                severity="none",
                warning_type="favorable",
                language=language,
                title="Forecast Normal",
                description="Weather conditions within normal operating ranges.",
                recommendations=["Routine field operations."],
                spoken_advisory="Weather is normal.",
            )

    @staticmethod
    def rain_tomorrow(daily: dict[str, Any], language: str = "en") -> RainTomorrow | None:
        """Alert for tomorrow (daily index 1) when forecast rain or its probability crosses the config
        thresholds. Returns None when the data is missing: never guesses a number."""
        try:
            date = daily["time"][1]
            mm = daily["precipitation_sum"][1]
            prob = (daily.get("precipitation_probability_max") or [None, None])[1]
        except (KeyError, IndexError, TypeError):
            return None
        if mm is None:
            return None
        heavy = mm >= settings.heavy_rain_alert_mm
        likely = prob is not None and prob >= settings.rain_alert_probability and mm >= 5.0
        if not (heavy or likely):
            return None
        mm = round(float(mm), 1)
        p = f"{prob}%" if prob is not None else "-"
        message = {
            "kn": f"ನಾಳೆ ({date}) ಸುಮಾರು {mm} ಮಿ.ಮೀ ಮಳೆ ಮುನ್ಸೂಚನೆ (ಸಾಧ್ಯತೆ {p}). ಇಂದು ಸಿಂಪಡಣೆ ಬೇಡ, ಚರಂಡಿ ತೆರೆಯಿರಿ.",
            "hi": f"कल ({date}) लगभग {mm} मिमी बारिश का अनुमान (संभावना {p})। आज छिड़काव न करें, नालियाँ खोलें।",
            "te": f"రేపు ({date}) సుమారు {mm} మి.మీ వర్షం సూచన (అవకాశం {p}). ఈరోజు పిచికారీ వద్దు, కాలువలు తెరవండి.",
            "en": f"Tomorrow ({date}): about {mm} mm of rain forecast (chance {p}). Avoid spraying today; open field drains.",
        }.get(language) or ""
        if not message:
            message = f"Tomorrow ({date}): about {mm} mm of rain forecast (chance {p})."
        return RainTomorrow(date=date, precipitation_mm=mm, probability=prob, message=message)

    @classmethod
    async def get_forecast(
        cls, latitude: float, longitude: float, language: str = "en", crop_name: str | None = None
    ) -> WeatherResponse:
        """
        Fetches live 7-day forecast from Open-Meteo by latitude and longitude.
        Translates WMO conditions and generates actionable multilingual agronomic alerts.
        """
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
            "timezone": "auto",
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(OPEN_METEO_FORECAST_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        current_raw = data.get("current", {})
        daily_raw = data.get("daily", {})

        weather_code = int(current_raw.get("weather_code", 0))
        current_obj = WeatherCurrent(
            temperature=float(current_raw.get("temperature_2m", 25.0)),
            apparent_temperature=float(current_raw.get("apparent_temperature", 25.0)),
            humidity=int(current_raw.get("relative_humidity_2m", 60)),
            precipitation=float(current_raw.get("precipitation", 0.0)),
            weather_code=weather_code,
            weather_description=cls.get_weather_description(weather_code, language=language),
            wind_speed=float(current_raw.get("wind_speed_10m", 5.0)),
        )

        daily_obj = WeatherDaily(
            time=daily_raw.get("time", []),
            temperature_2m_max=daily_raw.get("temperature_2m_max", []),
            temperature_2m_min=daily_raw.get("temperature_2m_min", []),
            precipitation_sum=daily_raw.get("precipitation_sum", []),
            precipitation_probability_max=daily_raw.get("precipitation_probability_max", []),
            weather_code=daily_raw.get("weather_code", []),
        )

        warning_obj = cls.evaluate_adverse_weather(
            daily_data=daily_raw, current_data=current_raw, language=language, crop_name=crop_name
        )

        location_name = await cls.reverse_geocode(latitude, longitude)

        return WeatherResponse(
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            current=current_obj,
            daily=daily_obj,
            adverse_warning=warning_obj,
            rain_tomorrow=cls.rain_tomorrow(daily_raw, language),
            language=language,
            crop_name=crop_name,
        )

    @staticmethod
    async def reverse_geocode(latitude: float, longitude: float) -> str:
        """Reverse geocode coordinates into city/district name using Nominatim."""
        url = NOMINATIM_REVERSE_URL
        headers = {"User-Agent": "AgriSaarthi-AI/1.0 (Agriculture Assistant)"}
        params = {"lat": latitude, "lon": longitude, "format": "json", "zoom": 10}

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(url, params=params, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    addr = data.get("address", {})
                    district = (
                        addr.get("state_district")
                        or addr.get("county")
                        or addr.get("city")
                        or addr.get("town")
                    )
                    state = addr.get("state")
                    if district and state:
                        return f"{district}, {state}"
                    elif district:
                        return district
                    elif data.get("display_name"):
                        parts = data["display_name"].split(",")
                        return ", ".join(parts[:2])
        except Exception as exc:
            logger.warning(f"Reverse geocode failed: {exc}")

        return f"Coordinates: {latitude:.4f}, {longitude:.4f}"

    @staticmethod
    async def search_location(query: str) -> list[GeocodeResult]:
        """Search cities or districts using Open-Meteo Geocoding API."""
        params = {"name": query, "count": 5, "language": "en", "format": "json"}

        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(OPEN_METEO_GEOCODING_URL, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    results = []
                    for item in data.get("results", []):
                        results.append(
                            GeocodeResult(
                                name=item.get("name", query),
                                state=item.get("admin1"),
                                country=item.get("country"),
                                latitude=item["latitude"],
                                longitude=item["longitude"],
                            )
                        )
                    return results
        except Exception as exc:
            logger.warning(f"Geocoding search failed: {exc}")

        return []
