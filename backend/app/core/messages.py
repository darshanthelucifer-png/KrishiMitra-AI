"""User-facing fixed messages, one table per message, keyed by language code."""

SUPPORTED_LANGUAGES = ("kn", "hi", "te", "en")


def pick(table: dict[str, str], language: str) -> str:
    """Return the message for `language`, falling back to English."""
    return table.get(language, table["en"])


GREETING = {
    "kn": "ನಮಸ್ಕಾರ! ನಾನು ಕೃಷಿ ಸಾರಥಿ. ಬೆಳೆ ರೋಗ, ಕೀಟ, ಗೊಬ್ಬರ ಅಥವಾ ಹವಾಮಾನದ ಬಗ್ಗೆ ಕೇಳಿ. ಎಲೆಯ ಫೋಟೋ ಕಳುಹಿಸಿದರೆ ಸಂಭವನೀಯ ರೋಗಗಳನ್ನು ತಿಳಿಸುತ್ತೇನೆ.",
    "hi": "नमस्ते! मैं कृषि सारथी हूँ। फसल रोग, कीट, खाद या मौसम के बारे में पूछें। पत्ती की फोटो भेजें तो मैं संभावित रोग बताऊँगा।",
    "te": "నమస్కారం! నేను కృషి సారథి. పంట తెగుళ్లు, పురుగులు, ఎరువులు లేదా వాతావరణం గురించి అడగండి. ఆకు ఫోటో పంపితే సంభావ్య తెగుళ్లను చెబుతాను.",
    "en": "Hello! I am AgriSaarthi. Ask about crop diseases, pests, fertilizers or weather. Send a leaf photo and I will list the likely diseases.",
}

# Shown when the books do not contain a confident answer. Never invent content.
NOT_SURE = {
    "kn": "ಕ್ಷಮಿಸಿ, ಈ ಪ್ರಶ್ನೆಗೆ ನಮ್ಮ ಕೃಷಿ ಪುಸ್ತಕಗಳಲ್ಲಿ ಖಚಿತ ಮಾಹಿತಿ ಸಿಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK) ಅಥವಾ ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
    "hi": "क्षमा करें, इस प्रश्न के लिए हमारी कृषि पुस्तकों में पक्की जानकारी नहीं मिली। कृपया नजदीकी कृषि विज्ञान केंद्र (KVK) या कृषि अधिकारी से संपर्क करें।",
    "te": "క్షమించండి, ఈ ప్రశ్నకు మా వ్యవసాయ పుస్తకాలలో ఖచ్చితమైన సమాచారం దొరకలేదు. దయచేసి సమీపంలోని కృషి విజ్ఞాన కేంద్రం (KVK) లేదా వ్యవసాయ అధికారిని సంప్రదించండి.",
    "en": "Sorry, I could not find reliable information for this question in our agriculture books. Please contact your nearest Krishi Vigyan Kendra (KVK) or agriculture officer.",
}
