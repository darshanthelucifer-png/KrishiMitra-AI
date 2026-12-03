"""Crop names in kn/hi/te/en, used to stop answers mixing crops (tomato question -> coconut chunk)."""

CROP_ALIASES: dict[str, tuple[str, ...]] = {
    "tomato": ("tomato", "ಟೊಮೆಟೊ", "ಟೊಮ್ಯಾಟೊ", "ಟೊಮೇಟೊ", "टमाटर", "టమోటా", "టమాట"),
    "ragi": ("ragi", "finger millet", "ರಾಗಿ", "रागी", "मंडुआ", "రాగి"),
    "paddy": ("paddy", "rice", "ಭತ್ತ", "ಅಕ್ಕಿ", "धान", "चावल", "వరి"),
    "coconut": ("coconut", "ತೆಂಗು", "ತೆಂಗಿನ", "नारियल", "కొబ్బరి"),
    "maize": ("maize", "corn", "ಮೆಕ್ಕೆಜೋಳ", "मक्का", "మొక్కజొన్న"),
    "arecanut": ("arecanut", "areca", "ಅಡಿಕೆ", "सुपारी", "వక్క"),
    "banana": ("banana", "ಬಾಳೆ", "केला", "అరటి"),
    "chilli": ("chilli", "chili", "ಮೆಣಸಿನ", "ಮೆಣಸು", "मिर्च", "మిరప"),
    "potato": ("potato", "ಆಲೂಗಡ್ಡೆ", "आलू", "బంగాళాదుంప"),
    "onion": ("onion", "ಈರುಳ್ಳಿ", "प्याज", "ఉల్లి"),
    "cotton": ("cotton", "ಹತ್ತಿ", "कपास", "పత్తి"),
    "sugarcane": ("sugarcane", "ಕಬ್ಬು", "गन्ना", "చెరకు"),
    "groundnut": ("groundnut", "peanut", "ಶೇಂಗಾ", "ಕಡಲೆಕಾಯಿ", "मूंगफली", "వేరుశనగ"),
    "redgram": ("red gram", "pigeon pea", "tur", "ತೊಗರಿ", "अरहर", "కంది"),
    "mango": ("mango", "ಮಾವು", "आम", "మామిడి"),
    "brinjal": ("brinjal", "eggplant", "ಬದನೆ", "बैंगन", "వంకాయ"),
    "grape": ("grape", "ದ್ರಾಕ್ಷಿ", "अंगूर", "ద్రాక్ష"),
}


def crops_in(text: str) -> set[str]:
    """Canonical crop keys mentioned in `text` (any language)."""
    low = text.lower()
    return {crop for crop, aliases in CROP_ALIASES.items() if any(a in low for a in aliases)}
