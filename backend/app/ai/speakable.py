"""Makes answer text safe for the local voices: they silently skip digits and symbols, which would
drop a dose such as "2.5 g". Numbers and units are written out as words first."""

import re

_DIGITS = {
    "kn": "ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು".split(),
    "hi": "शून्य एक दो तीन चार पाँच छह सात आठ नौ".split(),
    "te": "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది".split(),
    "en": "zero one two three four five six seven eight nine".split(),
}
_POINT = {"kn": "ಪಾಯಿಂಟ್", "hi": "दशमलव", "te": "పాయింట్", "en": "point"}
_PERCENT = {"kn": "ಶೇಕಡಾ", "hi": "प्रतिशत", "te": "శాతం", "en": "percent"}
_RANGE = {"kn": "ರಿಂದ", "hi": "से", "te": "నుండి", "en": "to"}
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def _number_words(token: str, language: str) -> str:
    try:
        from num2words import num2words

        words = num2words(float(token) if "." in token else int(token), lang=language)
        if not any(ch.isdigit() for ch in words):
            return words
    except (ImportError, NotImplementedError, ValueError, OverflowError, KeyError):
        pass
    # Fallback: read digit by digit. Longer to hear, but never wrong.
    digits = _DIGITS[language]
    return " ".join(_POINT[language] if c == "." else digits[int(c)] for c in token)


def speakable(text: str, language: str) -> str:
    lang = language if language in _DIGITS else "en"
    text = re.sub(r"\[\d+\]", " ", text)  # citation markers
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # 1,000 -> 1000
    text = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", f" {_RANGE[lang]} ", text)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%", lambda m: f"{m.group(1)} {_PERCENT[lang]}", text)
    text = _NUMBER.sub(lambda m: f" {_number_words(m.group(0), lang)} ", text)
    text = re.sub(r"[*#_`•⚠️\[\]()|<>]", " ", text)
    return re.sub(r"[ \t]+", " ", text).strip()
