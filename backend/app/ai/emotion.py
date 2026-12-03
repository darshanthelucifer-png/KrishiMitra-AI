"""
AgriSaarthi AI - Emotional Voice Preset & Caption Generator (Phase 2).
Provides fixed, culturally sensitive emotion presets and intelligent caption selection
for Indic Parler-TTS and human-like emotional speech synthesis.
"""

from app.core.logging import get_logger

logger = get_logger(__name__)

# Fixed emotion presets for Indic Parler-TTS (Do not allow arbitrary invented captions)
EMOTION_PRESETS: dict[str, str] = {
    # disease, pest or crop-loss news
    "reassuring": (
        "A warm, gentle female voice speaks slowly and clearly with a reassuring tone, "
        "very clear recording, no background noise."
    ),
    # weather alerts and ordinary advice: calm, clear, steady
    "calm_clear": (
        "A calm, clear female voice speaks steadily at a moderate pace, "
        "very clear recording, no background noise."
    ),
    # greetings, healthy crop, good weather
    "cheerful": (
        "A cheerful, friendly female voice speaks warmly and clearly at moderate speed, "
        "very clear recording, no background noise."
    ),
}

DEFAULT_PRESET = "calm_clear"

# Multilingual keywords for intent classification (Kannada, Hindi, Telugu, English)
ALERT_KEYWORDS = [
    "alert",
    "warning",
    "emergency",
    "danger",
    "hazard",
    "flood",
    "storm",
    "cyclone",
    "frost",
    "heavy rain",
    "toxic",
    "caution",
    "outbreak",
    # Kannada
    "ಎಚ್ಚರಿಕೆ",
    "ಬಿರುಗಾಳಿ",
    "ಪ್ರವಾಹ",
    "ಆಪತ್ತು",
    "ಆಕಸ್ಮಿಕ",
    "ಅಪಾಯ",
    "ಜಾಗರೂಕತೆ",
    "ಚಂಡಮಾರುತ",
    # Hindi
    "चेतावनी",
    "खतरा",
    "आपातकालीन",
    "तूफान",
    "बाढ़",
    "सावधान",
    # Telugu
    "హెచ్చరిక",
    "ప్రమాదం",
    "తుఫాను",
    "వరదలు",
    "జాగ్రత్త",
]

BAD_NEWS_KEYWORDS = [
    "disease",
    "rot",
    "blight",
    "pest",
    "borer",
    "infestation",
    "wilt",
    "spot",
    "yellowing",
    "damage",
    "loss",
    "infection",
    "canker",
    "mildew",
    "rust",
    "dieback",
    "deficiency",
    # Kannada
    "ರೋಗ",
    "ಕೊಳೆ",
    "ಕೀಟ",
    "ಬಾಧೆ",
    "ತಿಗಣೆ",
    "ಬೂದಿ",
    "ಒಣಗುವಿಕೆ",
    "ಹಾನಿ",
    "ನಷ್ಟ",
    "ಕಪ್ಪುಚುಕ್ಕೆ",
    "ಎಲೆಚುಕ್ಕೆ",
    "ಹುಳು",
    "ಕೊಳೆರೋಗ",
    "ಉದುರುವುದು",
    "ತೇಪೆ",
    # Hindi
    "रोग",
    "बीमारी",
    "सड़न",
    "कीट",
    "झुलसा",
    "कीड़ा",
    "नुकसान",
    "फफूंद",
    "सूखना",
    # Telugu
    "తెగులు",
    "పురుగు",
    "కుళ్లు",
    "మచ్చలు",
    "నష్టం",
    "ఎండిపోవడం",
]

GOOD_NEWS_KEYWORDS = [
    "healthy",
    "good",
    "optimal",
    "harvest",
    "profit",
    "safe",
    "normal",
    "excellent",
    "bumper",
    "yield",
    "improved",
    "success",
    "recovered",
    "flourishing",
    # Kannada
    "ಸಮೃದ್ಧ",
    "ಉತ್ತಮ",
    "ಆರೋಗ್ಯಕರ",
    "ಲಾಭ",
    "ಸುರಕ್ಷಿತ",
    "ಸಕಾಲಿಕ",
    "ಒಳ್ಳೆಯ",
    "ಫಲವತ್ತಾದ",
    "ಇಳುವರಿ",
    "ಗುಣಮುಖ",
    "ಯಶಸ್ವಿ",
    "ಚೇತರಿಕೆ",
    # Hindi
    "स्वस्थ",
    "अच्छा",
    "उत्तम",
    "लाभ",
    "फायदा",
    "उपज",
    "सफल",
    "सुधार",
    # Telugu
    "ఆరోగ్యకరమైన",
    "మంచి",
    "లాభం",
    "దిగుబడి",
    "విజయం",
]


def get_emotion_caption(preset_key: str | None = None) -> str:
    """Returns the descriptive voice caption for a given preset key."""
    if not preset_key or preset_key not in EMOTION_PRESETS:
        return EMOTION_PRESETS[DEFAULT_PRESET]
    return EMOTION_PRESETS[preset_key]


def classify_emotion_preset(text: str, context_topic: str | None = None) -> tuple[str, str]:
    """
    Classifies the message into one of the 4 fixed emotion presets.
    Returns: (preset_key, preset_caption)
    """
    if not text:
        return DEFAULT_PRESET, EMOTION_PRESETS[DEFAULT_PRESET]

    combined = f"{text} {context_topic or ''}".lower()

    # 1. Check for urgent alerts (highest priority)
    for kw in ALERT_KEYWORDS:
        if kw in combined:
            return "calm_clear", EMOTION_PRESETS["calm_clear"]

    # Mask positive/benign composite words to prevent false negative triggers:
    # - 'ಆರೋಗ್ಯ' (aarogya = health) contains 'ರೋಗ' (roga = disease)
    # - 'ಎರೆಹುಳು' (erehulu = earthworm / vermicompost) contains 'ಹುಳು' (hulu = pest/worm)
    masked_for_bad = (
        combined.replace("ಆರೋಗ್ಯ", "_health_")
        .replace("arogya", "_health_")
        .replace("ಎರೆಹುಳು", "_earthworm_")
        .replace("ವರ್ಮಿಕಾಂಪೋಸ್ಟ್", "_compost_")
    )

    # 2. Check for disease / damage / bad news
    has_bad_news = False
    for kw in BAD_NEWS_KEYWORDS:
        if kw in masked_for_bad:
            has_bad_news = True
            break

    # 3. Check for healthy / bumper yield / good news
    has_good_news = False
    for kw in GOOD_NEWS_KEYWORDS:
        if kw in combined:
            has_good_news = True
            break

    # If both or only bad news, evaluate priority
    if has_bad_news and not has_good_news:
        return "reassuring", EMOTION_PRESETS["reassuring"]
    if has_good_news and not has_bad_news:
        return "cheerful", EMOTION_PRESETS["cheerful"]
    if has_bad_news and has_good_news:
        return "reassuring", EMOTION_PRESETS["reassuring"]

    # 4. Default: informative neutral
    return DEFAULT_PRESET, EMOTION_PRESETS[DEFAULT_PRESET]
