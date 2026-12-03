"""Generic input categories for a condition. No brands, prices, doses or store links:
those must come from a cited source or a local agriculture officer, never from this app."""

from typing import Any

# (keywords that trigger it, localized name, localized purpose)
CATEGORIES: list[dict[str, Any]] = [
    {
        "id": "fungicide",
        "keywords": (
            "blight",
            "blast",
            "spot",
            "mildew",
            "rust",
            "rot",
            "fung",
            "ಅಂಗಮಾರಿ",
            "ಬೆಂಕಿ",
            "ಚುಕ್ಕೆ",
            "ಕೊಳೆ",
            "झुलसा",
            "తెగులు",
        ),
        "name": {"en": "Fungicide", "kn": "ಶಿಲೀಂಧ್ರನಾಶಕ", "hi": "फफूंदनाशक", "te": "శిలీంద్ర నాశిని"},
        "purpose": {
            "en": "For fungal leaf diseases. Choose the product and dose with your agriculture officer.",
            "kn": "ಶಿಲೀಂಧ್ರ ಎಲೆ ರೋಗಗಳಿಗೆ. ಔಷಧ ಮತ್ತು ಪ್ರಮಾಣವನ್ನು ಕೃಷಿ ಅಧಿಕಾರಿಯೊಂದಿಗೆ ಆಯ್ಕೆ ಮಾಡಿ.",
            "hi": "फफूंद से होने वाले पत्ती रोगों के लिए। दवा और मात्रा कृषि अधिकारी से तय करें।",
            "te": "శిలీంద్ర ఆకు తెగుళ్లకు. మందు మరియు మోతాదును వ్యవసాయ అధికారితో ఎంచుకోండి.",
        },
    },
    {
        "id": "insect_control",
        "keywords": (
            "pest",
            "insect",
            "aphid",
            "whitefly",
            "borer",
            "beetle",
            "worm",
            "ಕೀಟ",
            "ಹುಳು",
            "ನೊಣ",
            "कीट",
            "पुरुगु",
            "పురుగు",
        ),
        "name": {"en": "Insect control", "kn": "ಕೀಟ ನಿಯಂತ್ರಣ", "hi": "कीट नियंत्रण", "te": "పురుగు నియంత్రణ"},
        "purpose": {
            "en": "Traps, neem-based or chemical options. Identify the insect first; ask your officer.",
            "kn": "ಬಲೆಗಳು, ಬೇವು ಆಧಾರಿತ ಅಥವಾ ರಾಸಾಯನಿಕ ಆಯ್ಕೆಗಳು. ಮೊದಲು ಕೀಟವನ್ನು ಗುರುತಿಸಿ; ಅಧಿಕಾರಿಯನ್ನು ಕೇಳಿ.",
            "hi": "ट्रैप, नीम आधारित या रासायनिक विकल्प। पहले कीट पहचानें; अधिकारी से पूछें।",
            "te": "ట్రాపులు, వేప ఆధారిత లేదా రసాయన ఎంపికలు. ముందుగా పురుగును గుర్తించండి; అధికారిని అడగండి.",
        },
    },
    {
        "id": "nutrients",
        "keywords": (
            "yellow",
            "fertilizer",
            "nutrient",
            "deficiency",
            "soil",
            "ಹಳದಿ",
            "ಗೊಬ್ಬರ",
            "ಮಣ್ಣು",
            "पीला",
            "खाद",
            "ఎరువు",
            "పసుపు",
        ),
        "name": {
            "en": "Fertilizer / soil nutrients",
            "kn": "ಗೊಬ್ಬರ / ಮಣ್ಣಿನ ಪೋಷಕಾಂಶ",
            "hi": "खाद / मिट्टी पोषक",
            "te": "ఎరువు / నేల పోషకాలు",
        },
        "purpose": {
            "en": "Base it on a soil test (Soil Health Card) rather than guessing.",
            "kn": "ಊಹೆಯ ಬದಲು ಮಣ್ಣು ಪರೀಕ್ಷೆ (ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್) ಆಧರಿಸಿ ನೀಡಿ.",
            "hi": "अनुमान के बजाय मिट्टी जाँच (सॉयल हेल्थ कार्ड) के आधार पर दें।",
            "te": "ఊహించకుండా నేల పరీక్ష (సాయిల్ హెల్త్ కార్డ్) ఆధారంగా ఇవ్వండి.",
        },
    },
]


class ProductService:
    @staticmethod
    def get_recommendations_for_condition(
        condition_key: str, language: str = "kn", limit: int = 3
    ) -> list[dict]:
        text = condition_key.lower()
        lang = language if language in ("kn", "hi", "te", "en") else "en"
        out = []
        for cat in CATEGORIES:
            if any(k in text for k in cat["keywords"]):
                out.append(
                    {
                        "id": cat["id"],
                        "category": cat["id"],
                        "name": cat["name"][lang],
                        "description": cat["purpose"][lang],
                    }
                )
        return out[:limit]
