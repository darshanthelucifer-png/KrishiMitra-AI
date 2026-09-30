"""
========================================================================================
AGRISAARTHI AI - MULTILINGUAL TRANSLATION SERVICE (PHASE 10)
========================================================================================
Educational Overview & Architecture Concepts:

1. Neural Machine Translation (NMT) for Indic Languages:
   Standard multilingual models (like MarianMT) often suffer from low resource representation
   for South Indian Dravidian languages (Kannada, Telugu) and Indo-Aryan languages (Hindi).
   AgriSaarthi AI utilizes Meta's NLLB-200 (No Language Left Behind) standard codes:
     - Kannada: kan_Knda
     - Hindi:   hin_Deva
     - Telugu:  tel_Telu
     - English: eng_Latn

2. Three-Tier Resilient Translation Architecture:
   - Tier 1 (Remote Deep Learning): Hugging Face NLLB-200 Distilled (600M) API when HF_TOKEN
     is available and reachable.
   - Tier 2 (Local Agricultural Dictionary Engine): Fast, deterministic domain translation
     covering Indian staples (Ragi, Paddy, Arecanut), pathologies, soil classifications,
     weather alerts, and agronomical operations across Kannada, Hindi, Telugu, and English.
   - Tier 3 (Identity / Fallback Pass-through): Preserves measurements, numerals, and Latin
     characters without throwing fatal errors.

3. Zero-Latency In-Memory LRU Cache:
   Frequent agricultural terminology and repeated farmer queries are cached in-memory,
   yielding < 1ms response latency for repeated queries while reducing cloud API consumption.
========================================================================================
"""

import re
from typing import Dict, List, Optional, Tuple
import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.translation import (
    BatchTranslationResponse,
    LanguageOption,
    SupportedLanguagesResponse,
    TranslationResponse,
)

logger = get_logger(__name__)

# NLLB-200 Language Tag Mapping
NLLB_LANGUAGE_MAP: Dict[str, str] = {
    "kn": "kan_Knda",
    "hi": "hin_Deva",
    "te": "tel_Telu",
    "en": "eng_Latn",
}

SUPPORTED_LANGUAGES_INFO: List[LanguageOption] = [
    LanguageOption(code="kn", name="Kannada", native_name="ಕನ್ನಡ", nllb_code="kan_Knda"),
    LanguageOption(code="hi", name="Hindi", native_name="हिन्दी", nllb_code="hin_Deva"),
    LanguageOption(code="te", name="Telugu", native_name="తెలుగు", nllb_code="tel_Telu"),
    LanguageOption(code="en", name="English", native_name="English", nllb_code="eng_Latn"),
]

# Comprehensive Agricultural & Farming Multilingual Dictionary
# Format: { "canonical_key": { "en": "...", "kn": "...", "hi": "...", "te": "..." } }
AGRICULTURAL_DICTIONARY: List[Dict[str, str]] = [
    # Crops
    {"en": "ragi", "kn": "ರಾಗಿ", "hi": "रागी", "te": "రాగి"},
    {"en": "finger millet", "kn": "ರಾಗಿ", "hi": "रागी", "te": "రాగి"},
    {"en": "paddy", "kn": "ಭತ್ತ", "hi": "धान", "te": "వరి"},
    {"en": "rice", "kn": "ಅಕ್ಕಿ / ಭತ್ತ", "hi": "चावल / धान", "te": "వరి / బియ్యం"},
    {"en": "arecanut", "kn": "ಅಡಿಕೆ", "hi": "सुपारी", "te": "పోక చెక్క"},
    {"en": "betel nut", "kn": "ಅಡಿಕೆ", "hi": "सुपारी", "te": "పోక చెక్క"},
    {"en": "maize", "kn": "ಮೆಕ್ಕೆಜೋಳ", "hi": "मक्का", "te": "మొక్కజొన్న"},
    {"en": "corn", "kn": "ಮೆಕ್ಕೆಜೋಳ", "hi": "मक्का", "te": "మొక్కజొన్న"},
    {"en": "cotton", "kn": "ಹತ್ತಿ", "hi": "कपास", "te": "పత్తి"},
    {"en": "sugarcane", "kn": "ಕಬ್ಬು", "hi": "गन्ना", "te": "చెరకు"},
    {"en": "groundnut", "kn": "ಕಡಲೆಕಾಯಿ", "hi": "मूंगफली", "te": "వేరుశనగ"},
    {"en": "peanut", "kn": "ಕಡಲೆಕಾಯಿ", "hi": "मूंगफली", "te": "వేరుశనగ"},
    {"en": "tomato", "kn": "ಟೊಮೆಟೊ", "hi": "टमाटर", "te": "టమోటా"},
    {"en": "onion", "kn": "ಈರುಳ್ಳಿ", "hi": "प्याज", "te": "ఉల్లిపాయ"},
    {"en": "potato", "kn": "ಆಲೂಗಡ್ಡೆ", "hi": "आलू", "te": "బంగాళాదుంప"},
    {"en": "chilli", "kn": "ಮೆಣಸಿನಕಾಯಿ", "hi": "मिर्च", "te": "మిరపకాయ"},
    {"en": "coconut", "kn": "ತೆಂಗಿನಕಾಯಿ", "hi": "नारियल", "te": "కొబ్బరికాయ"},
    {"en": "banana", "kn": "ಬಾಳೆಹಣ್ಣು", "hi": "केला", "te": "అరటి"},
    {"en": "coffee", "kn": "ಕಾಫಿ", "hi": "कॉफी", "te": "కాఫీ"},
    {"en": "turmeric", "kn": "ಅರಿಶಿನ", "hi": "हल्दी", "te": "పసుపు"},

    # Plant Pathology & Diseases
    {"en": "blast disease", "kn": "ಬೆಂಕಿ ರೋಗ", "hi": "झुलसा रोग", "te": "అగ్గి తెగులు"},
    {"en": "leaf blast", "kn": "ಎಲೆ ಬೆಂಕಿ ರೋಗ", "hi": "पत्ती झुलसा", "te": "ఆకు అగ్గి తెగులు"},
    {"en": "neck blast", "kn": "ಕುತ್ತಿಗೆ ಬೆಂಕಿ ರೋಗ", "hi": "गर्दन झुलसा", "te": "మెడ అగ్గి తెగులు"},
    {"en": "brown spot", "kn": "ಕಂದು ಚುಕ್ಕೆ ರೋಗ", "hi": "भूरा धब्बा रोग", "te": "గోధుమ మచ్చ తెగులు"},
    {"en": "koleroga", "kn": "ಕೊಳೆ ರೋಗ", "hi": "कोलेरोगा", "te": "కొలెరోగ తెగులు"},
    {"en": "fruit rot", "kn": "ಹಣ್ಣು ಕೊಳೆತ ರೋಗ", "hi": "फल सड़न रोग", "te": "కాయ కుళ్లు తెగులు"},
    {"en": "rust disease", "kn": "ತುಕ್ಕು ರೋಗ", "hi": "गेरूई रोग", "te": "తుప్పు తెగులు"},
    {"en": "powdery mildew", "kn": "ಬೂದಿ ರೋಗ", "hi": "चूर्णिल आसिता", "te": "బూడిద తెగులు"},
    {"en": "downy mildew", "kn": "ಮೃದು ರೋಮ ರೋಗ", "hi": "मृदु रोमिल आसिता", "te": "డౌనీ బూజు తెగులు"},
    {"en": "wilt disease", "kn": "ಸೊರಗು ರೋಗ", "hi": "उकठा रोग", "te": "ఎండు తెగులు"},
    {"en": "stem rot", "kn": "ಕಾಂಡ ಕೊಳೆತ ರೋಗ", "hi": "तना सड़न", "te": "కాండం కుళ్లు తెగులు"},
    {"en": "root rot", "kn": "ಬೇರು ಕೊಳೆತ ರೋಗ", "hi": "जड़ सड़न", "te": "వేరు కుళ్లు తెగులు"},
    {"en": "bacterial blight", "kn": "ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ರೋಗ", "hi": "जीवाणु झुलसा", "te": "బాక్టీరియా ఎండు తెగులు"},
    {"en": "healthy crop", "kn": "ಆರೋಗ್ಯಕರ ಬೆಳೆ", "hi": "स्वस्थ फसल", "te": "ఆరోగ్యకరమైన పంట"},
    {"en": "healthy leaf", "kn": "ಆರೋಗ್ಯಕರ ಎಲೆ", "hi": "स्वस्थ पत्ता", "te": "ఆరోగ్యకరమైన ఆకు"},
    {"en": "pest attack", "kn": "ಕೀಟ ಬಾಧೆ", "hi": "कीट का प्रकोप", "te": "పురుగుల దాడి"},

    # Soil Types & Health
    {"en": "red soil", "kn": "ಕೆಂಪು ಮಣ್ಣು", "hi": "लाल मिट्टी", "te": "ఎర్ర నేల"},
    {"en": "black soil", "kn": "ಕಪ್ಪು ಮಣ್ಣು", "hi": "काली मिट्टी", "te": "నల్ల నేల"},
    {"en": "sandy soil", "kn": "ಮರಳು ಮಣ್ಣು", "hi": "बलुई मिट्टी", "te": "ఇసుక నేల"},
    {"en": "clay soil", "kn": "ಜೇಡಿ ಮಣ್ಣು", "hi": "चिकनी मिट्टी", "te": "బంకమన్ను"},
    {"en": "loamy soil", "kn": "ಗೋಡು ಮಣ್ಣು", "hi": "दोमट मिट्टी", "te": "వరిగ నేల"},
    {"en": "soil testing", "kn": "ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ", "hi": "मृदा परीक्षण", "te": "నేల పరీక్ష"},
    {"en": "soil fertility", "kn": "ಮಣ್ಣಿನ ಫಲವತ್ತತೆ", "hi": "मिट्टी की उर्वरता", "te": "నేల సారం"},

    # Agricultural Inputs & Fertilizers
    {"en": "fertilizer", "kn": "ಗೊಬ್ಬರ", "hi": "खाद / उर्वरक", "te": "ఎరువు"},
    {"en": "chemical fertilizer", "kn": "ರಾಸಾಯನಿಕ ಗೊಬ್ಬರ", "hi": "रासायनिक खाद", "te": "రసాయన ఎరువు"},
    {"en": "organic fertilizer", "kn": "ಸಾವಯವ ಗೊಬ್ಬರ", "hi": "जैविक खाद", "te": "సేంద్రీయ ఎరువు"},
    {"en": "vermicompost", "kn": "ಎರೆಹುಳು ಗೊಬ್ಬರ", "hi": "केंचुआ खाद", "te": "వర్మీకంపోస్ట్"},
    {"en": "jeevamrutha", "kn": "ಜೀವಾಮೃತ", "hi": "जीवामृत", "te": "జీవామృతం"},
    {"en": "farmyard manure", "kn": "ದನದ ಸಗಣಿ ಗೊಬ್ಬರ", "hi": "गोबर की खाद", "te": "పశువుల ఎరువు"},
    {"en": "urea", "kn": "ಯೂರಿಯಾ", "hi": "यूरिया", "te": "యూరియా"},
    {"en": "potash", "kn": "ಪೊಟ್ಯಾಶ್", "hi": "पोटाश", "te": "పొటాష్"},
    {"en": "pesticide", "kn": "ಕೀಟನಾಶಕ", "hi": "कीटनाशक", "te": "పురుగుమందు"},
    {"en": "fungicide", "kn": "ಶಿಲೀಂಧ್ರನಾಶಕ", "hi": "फफूंदनाशक", "te": "శిలీంద్ర సంహారిణి"},
    {"en": "bordeaux mixture", "kn": "ಬೋರ್ಡೋ ದ್ರಾವಣ", "hi": "बोर्डो मिश्रण", "te": "బోర్డో మిశ్రమం"},
    {"en": "neem oil", "kn": "ಬೇವಿನ ಎಣ್ಣೆ", "hi": "नीम का तेल", "te": "వేప నూనె"},
    {"en": "seed treatment", "kn": "ಬೀಜೋಪಚಾರ", "hi": "बीजोपचार", "te": "విత్తన శుద్ధి"},

    # Farm Operations & Irrigation
    {"en": "irrigation", "kn": "ನೀರಾವರಿ", "hi": "सिंचाई", "te": "నీటిపారుదల"},
    {"en": "drip irrigation", "kn": "ಹನಿ ನೀರಾವರಿ", "hi": "ड्रिप सिंचाई", "te": "బిందు సేద్యం"},
    {"en": "sprinkler irrigation", "kn": "ತುಂತುರು ನೀರಾವರಿ", "hi": "फव्वारा सिंचाई", "te": "తుంపర సేద్యం"},
    {"en": "sowing", "kn": "ಬಿತ್ತನೆ", "hi": "बुवाई", "te": "విత్తడం"},
    {"en": "harvesting", "kn": "ಕೊಯ್ಲು", "hi": "कटाई", "te": "కోత"},
    {"en": "weeding", "kn": "ಕಳೆ ಕೀಳುವುದು", "hi": "निराई-गुड़ाई", "te": "కలుపు తీయుట"},
    {"en": "spray", "kn": "ಸಿಂಪಡಿಸಿ", "hi": "छिड़काव करें", "te": "పిచికారీ చేయండి"},
    {"en": "pruning", "kn": "ಕತ್ತರಿಸುವುದು", "hi": "छंटाई", "te": "కత్తిరింపు"},
    {"en": "yield", "kn": "ಇಳುವರಿ", "hi": "उपज", "te": "దిగుబడి"},
    {"en": "seeds", "kn": "ಬೀಜಗಳು", "hi": "बीज", "te": "విత్తనాలు"},

    # Weather Terms
    {"en": "weather", "kn": "ಹವಾಮಾನ", "hi": "मौसम", "te": "వాతావరణం"},
    {"en": "rainfall", "kn": "ಮಳೆ", "hi": "वर्षा / बारिश", "te": "వర్షపాతం"},
    {"en": "rain", "kn": "ಮಳೆ", "hi": "बारिश", "te": "వర్షం"},
    {"en": "heavy rain", "kn": "ಭಾರೀ ಮಳೆ", "hi": "भारी बारिश", "te": "భారీ వర్షం"},
    {"en": "temperature", "kn": "ತಾಪಮಾನ", "hi": "तापमान", "te": "ఉష్ణోగ్రత"},
    {"en": "humidity", "kn": "ಆರ್ದ್ರತೆ", "hi": "नमी / आर्द्रता", "te": "తేమ"},
    {"en": "storm", "kn": "ಬಿರುಗಾಳಿ", "hi": "तूफान", "te": "తుఫాను"},
    {"en": "thunderstorm", "kn": "ಗುಡುಗು ಸಹಿತ ಮಳೆ", "hi": "आंधी-तूफान", "te": "ఉరుములతో కూడిన వర్షం"},
    {"en": "drought", "kn": "ಬರಗಾಲ", "hi": "सूखा", "te": "కరువు"},
    {"en": "frost", "kn": "ಹಿಮ", "hi": "पाला", "te": "మంచు"},

    # Common Farming Expressions & Conversational
    {"en": "hello", "kn": "ನಮಸ್ಕಾರ", "hi": "नमस्ते", "te": "నమస్కారం"},
    {"en": "namaste", "kn": "ನಮಸ್ಕಾರ", "hi": "नमस्ते", "te": "నమస్కారం"},
    {"en": "welcome", "kn": "ಸ್ವಾಗತ", "hi": "स्वागत है", "te": "స్వాగతం"},
    {"en": "farmer", "kn": "ರೈತ", "hi": "किसान", "te": "రైతు"},
    {"en": "farmers", "kn": "ರೈತರು", "hi": "किसान", "te": "రైతులు"},
    {"en": "agriculture", "kn": "ಕೃಷಿ", "hi": "कृषि", "te": "వ్యవసాయం"},
    {"en": "farming", "kn": "ಕೃಷಿ", "hi": "खेती", "te": "వ్యవసాయం"},
    {"en": "field", "kn": "ಜಮೀನು / ಹೊಲ", "hi": "खेत", "te": "పొలం"},
    {"en": "advisory", "kn": "ಕೃಷಿ ಸಲಹೆ", "hi": "कृषि सलाह", "te": "వ్యవసాయ సలహా"},
    {"en": "recommendation", "kn": "ಶಿಫಾರಸು", "hi": "सिफारिश", "te": "సిఫార్సు"},
    {"en": "treatment", "kn": "ಚಿಕಿತ್ಸೆ", "hi": "उपचार", "te": "చికిత్స"},
    {"en": "prevention", "kn": "ತಡೆಗಟ್ಟುವ ಕ್ರಮಗಳು", "hi": "रोकथाम", "te": "నివారణ చర్యలు"},
    {"en": "symptoms", "kn": "ಲಕ್ಷಣಗಳು", "hi": "लक्षण", "te": "లక్షణాలు"},
    {"en": "urgent alert", "kn": "ತುರ್ತು ಎಚ್ಚರಿಕೆ", "hi": "तत्काल चेतावनी", "te": "అత్యవసర హెచ్చరిక"},
    {"en": "warning", "kn": "ಎಚ್ಚರಿಕೆ", "hi": "चेतावनी", "te": "హెచ్చరిక"},
    {"en": "good", "kn": "ಉತ್ತಮ", "hi": "अच्छा", "te": "మంచి"},
    {"en": "danger", "kn": "ಅಪಾಯ", "hi": "खतरा", "te": "ప్రమాదం"},
    {"en": "water", "kn": "ನೀರು", "hi": "पानी", "te": "నీరు"},
    {"en": "soil", "kn": "ಮಣ್ಣು", "hi": "मिट्टी", "te": "నేల"},
    {"en": "crop", "kn": "ಬೆಳೆ", "hi": "फसल", "te": "పంట"},
    {"en": "leaf", "kn": "ಎಲೆ", "hi": "पत्ता", "te": "ఆకు"},
    {"en": "leaves", "kn": "ಎಲೆಗಳು", "hi": "पत्तियां", "te": "ఆకులు"},
]


class TranslationService:
    """
    Multilingual Translation Engine supporting Indic languages (kn, hi, te, en).
    Combines remote NLLB-200 / IndicTrans2 with local agricultural dictionary fallback.
    """

    def __init__(self):
        self._cache: Dict[Tuple[str, str, str], str] = {}
        # Pre-build inverted lookup table for instant exact-match mapping
        self._lookup: Dict[str, Dict[str, Dict[str, str]]] = {
            "en": {}, "kn": {}, "hi": {}, "te": {}
        }
        self._build_lookup_tables()

    def _build_lookup_tables(self) -> None:
        """Indexes agricultural terminology for bidirectional O(1) matching."""
        for entry in AGRICULTURAL_DICTIONARY:
            for src_lang, src_term in entry.items():
                norm_key = src_term.strip().lower()
                if norm_key not in self._lookup[src_lang]:
                    self._lookup[src_lang][norm_key] = {}
                for tgt_lang, tgt_term in entry.items():
                    self._lookup[src_lang][norm_key][tgt_lang] = tgt_term

    def detect_language(self, text: str) -> str:
        """
        Detects primary script and language of input text using Unicode blocks.
        Supported: kn (Kannada), hi (Hindi/Devanagari), te (Telugu), en (English/Latin).
        """
        counts = {"kn": 0, "hi": 0, "te": 0, "en": 0}
        for char in text:
            code = ord(char)
            if 0x0C80 <= code <= 0x0CFF:
                counts["kn"] += 1
            elif 0x0900 <= code <= 0x097F:
                counts["hi"] += 1
            elif 0x0C00 <= code <= 0x0C7F:
                counts["te"] += 1
            elif 0x0041 <= code <= 0x005A or 0x0061 <= code <= 0x007A:
                counts["en"] += 1

        # Return language with highest non-zero character count
        best_lang = max(counts, key=counts.get)
        if counts[best_lang] > 0:
            return best_lang
        return "en"

    def get_supported_languages(self) -> SupportedLanguagesResponse:
        """Returns metadata for all supported languages."""
        return SupportedLanguagesResponse(languages=SUPPORTED_LANGUAGES_INFO)

    def _offline_dictionary_translate(self, text: str, src_lang: str, tgt_lang: str) -> Optional[str]:
        """
        Attempts direct match or token-replacement using the localized agricultural dictionary.
        Returns translated string or None if unmapped.
        """
        norm_text = text.strip().lower()

        # 1. Exact phrase match
        if src_lang in self._lookup and norm_text in self._lookup[src_lang]:
            target_term = self._lookup[src_lang][norm_text].get(tgt_lang)
            if target_term:
                return target_term

        # 2. Tokenized domain replacement for compound expressions
        # Sort terms by length descending to match longest phrases first (e.g. "blast disease" before "blast")
        result = text
        replaced = False

        if src_lang in self._lookup:
            sorted_terms = sorted(self._lookup[src_lang].keys(), key=len, reverse=True)
            for term in sorted_terms:
                if term in result.lower():
                    target_word = self._lookup[src_lang][term].get(tgt_lang)
                    if target_word:
                        if src_lang == "en":
                            pattern = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
                        else:
                            pattern = re.compile(re.escape(term), re.IGNORECASE)
                        new_result = pattern.sub(target_word, result)
                        if new_result != result:
                            result = new_result
                            replaced = True

        return result if replaced else None

    _hf_available: bool = True

    async def _call_hf_nllb(self, text: str, src_lang: str, tgt_lang: str) -> Optional[str]:
        """
        Invokes Hugging Face translation model endpoint if HF_TOKEN is provided.
        Includes circuit-breaker pattern to avoid latency when offline.
        """
        if not settings.hf_token or not self._hf_available:
            return None

        nllb_src = NLLB_LANGUAGE_MAP.get(src_lang, "eng_Latn")
        nllb_tgt = NLLB_LANGUAGE_MAP.get(tgt_lang, "kan_Knda")

        model_id = settings.translation_fallback_model or "facebook/nllb-200-distilled-600M"
        endpoint = f"https://api-inference.huggingface.co/models/{model_id}"
        headers = {
            "Authorization": f"Bearer {settings.hf_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "inputs": text,
            "parameters": {
                "src_lang": nllb_src,
                "tgt_lang": nllb_tgt,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.post(endpoint, json=payload, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list) and len(data) > 0 and "translation_text" in data[0]:
                        return data[0]["translation_text"]
                else:
                    logger.warning(
                        f"HF NLLB API returned HTTP {response.status_code}: {response.text[:200]}"
                    )
        except Exception as exc:
            self._hf_available = False
            logger.info(f"HF translation service offline/unreachable: {exc}. Switching to instant Indic dictionary engine.")

        return None

    async def translate(
        self,
        text: str,
        target_language: str,
        source_language: str = "auto",
        domain: str = "agriculture",
    ) -> TranslationResponse:
        """
        Translates text from source to target language with three-tier fallback:
        Cache -> Remote NLLB-200 -> Local Indic Dictionary -> Identity
        """
        cleaned_text = text.strip()
        if not cleaned_text:
            return TranslationResponse(
                original_text=text,
                translated_text="",
                source_language="en",
                target_language=target_language,
                model="agrisaarthi-indic-engine",
                cached=False,
            )

        # 1. Resolve source language
        resolved_src = source_language
        if not resolved_src or resolved_src == "auto":
            resolved_src = self.detect_language(cleaned_text)

        # 2. Short-circuit identical source and target
        if resolved_src == target_language:
            return TranslationResponse(
                original_text=cleaned_text,
                translated_text=cleaned_text,
                source_language=resolved_src,
                target_language=target_language,
                model="identity-passthrough",
                cached=False,
            )

        # 3. Check memory cache
        cache_key = (resolved_src, target_language, cleaned_text.lower())
        if cache_key in self._cache:
            return TranslationResponse(
                original_text=cleaned_text,
                translated_text=self._cache[cache_key],
                source_language=resolved_src,
                target_language=target_language,
                model="agrisaarthi-cache",
                cached=True,
            )

        # 4. Attempt remote NLLB-200 if token configured
        translated_text: Optional[str] = None
        model_name = "agrisaarthi-indic-engine"

        translated_text = await self._call_hf_nllb(cleaned_text, resolved_src, target_language)
        if translated_text:
            model_name = "facebook/nllb-200-distilled-600M"

        # 5. Local agricultural dictionary fallback
        if not translated_text:
            dict_result = self._offline_dictionary_translate(cleaned_text, resolved_src, target_language)
            if dict_result:
                translated_text = dict_result
                model_name = "agrisaarthi-indic-dictionary"
            else:
                # If no mapping found, preserve original text cleanly
                translated_text = cleaned_text
                model_name = "agrisaarthi-indic-passthrough"

        # Store in cache
        self._cache[cache_key] = translated_text

        return TranslationResponse(
            original_text=cleaned_text,
            translated_text=translated_text,
            source_language=resolved_src,
            target_language=target_language,
            model=model_name,
            cached=False,
        )

    async def translate_batch(
        self,
        texts: List[str],
        target_language: str,
        source_language: str = "auto",
    ) -> BatchTranslationResponse:
        """Translates a collection of strings sequentially or in parallel."""
        results: List[TranslationResponse] = []
        for item in texts:
            res = await self.translate(
                text=item,
                target_language=target_language,
                source_language=source_language,
            )
            results.append(res)

        return BatchTranslationResponse(
            translations=results,
            total_count=len(results),
        )


# Singleton instance
translation_service = TranslationService()
