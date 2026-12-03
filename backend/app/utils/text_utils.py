"""
Text processing and chunking utilities for AgriSaarthi AI RAG pipeline.

Key Capabilities:
- Sentence boundary splitting respecting Kannada dandas (।, ॥), full stops, and newlines.
- Token/word-aware chunking (300-500 tokens, ~15% overlap) without splitting words or clauses.
- Crop tagging and metadata extraction (book, chapter, crop tags).
"""

import re
from collections.abc import Generator
from typing import Any

CROP_KEYWORDS = {
    "ragi": ["ರಾಗಿ", "ragi", "finger millet", "ಫಿಂಗರ್ ಮಿಲೆಟ್", "gpu-28", "ml-365", "mr-1"],
    "paddy": [
        "ಭತ್ತ",
        "ಭತ್ತದ",
        "paddy",
        "rice",
        "ಜ್ಯೋತಿ",
        "ತನು",
        "ಐಆರ್-64",
        "ಗಂಗಾವತಿ ಸೋನಾ",
        "ಬಿಪಿಟಿ-5204",
        "sri",
    ],
    "arecanut": ["ಅಡಿಕೆ", "ಅಡಿಕೆಯ", "arecanut", "ಬೆಟ್ಟೆ", "ಚಾಲಿ", "ಮಹಾಳಿ", "ಕೊಳೆ ರೋಗ", "koleroga"],
    "coconut": ["ತೆಂಗು", "ತೆಂಗಿನ", "coconut", "ರೈನೋಸಿರಸ್", "ಸುಳಿ ಕೊಳೆ", "rhino beetle"],
    "soil_fertilizer": [
        "ಮಣ್ಣು",
        "ಮಣ್ಣಿನ",
        "ಗೊಬ್ಬರ",
        "ಸಾರಜನಕ",
        "ರಂಜಕ",
        "ಪೊಟ್ಯಾಷ್",
        "npk",
        "ಜಿಂಕ್",
        "ಸತು",
        "ಎರೆಹುಳು",
        "ಜೀವಾಮೃತ",
        "vermicompost",
    ],
    "tomato": ["ಟೊಮೇಟೊ", "tomato", "ಹಣ್ಣು ಕೊಳೆ", "ಎಲೆ ಮುದುರು"],
    "cotton": ["ಹತ್ತಿ", "cotton", "ದುಂಡಾಣು ಕಪ್ಪು ಚುಕ್ಕೆ"],
}


def clean_text(raw_text: str) -> str:
    """
    Cleans extracted PDF text:
    - Normalizes line breaks and whitespace
    - Preserves Kannada and Indic Unicode characters
    - Strips non-printable artifacts
    """
    if not raw_text:
        return ""

    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\xa0", " ")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def split_into_sentences(text: str) -> list[str]:
    """
    Splits text on sentence boundaries respecting:
    - Kannada danda (।) and double danda (॥)
    - Question marks (?), Exclamations (!), Periods (.)
    - Multi-line breaks (\n\n, \n)
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []

    # Regex splits after punctuation or newline
    sentence_delimiters = r"(?<=[।॥.!?\n])\s+"
    raw_sentences = re.split(sentence_delimiters, cleaned)

    sentences = []
    for s in raw_sentences:
        s_clean = s.strip()
        if s_clean:
            sentences.append(s_clean)

    return sentences


def count_tokens(text: str) -> int:
    """
    Approximates token count for multilingual Indic text.
    Kannada words typically generate ~1.3-1.6 subword tokens.
    """
    words = text.split()
    return int(len(words) * 1.35)


def chunk_text(
    text: str,
    target_tokens: int = 400,
    overlap_pct: float = 0.15,
) -> Generator[str, None, None]:
    """
    Chunks text into 300-500 token windows with ~15% overlap,
    strictly splitting on sentence boundaries.
    """
    sentences = split_into_sentences(text)
    if not sentences:
        return

    current_chunk: list[str] = []
    current_tokens = 0
    overlap_token_target = int(target_tokens * overlap_pct)

    for sentence in sentences:
        sent_tokens = max(1, count_tokens(sentence))

        # If a single sentence exceeds target, yield it individually
        if sent_tokens >= target_tokens:
            if current_chunk:
                yield " ".join(current_chunk).strip()
                current_chunk = []
                current_tokens = 0
            yield sentence
            continue

        if current_tokens + sent_tokens > target_tokens and current_chunk:
            # Yield full chunk
            yield " ".join(current_chunk).strip()

            # Carry over ~15% overlap sentences for context continuity
            overlap_chunk: list[str] = []
            overlap_tokens = 0
            for prev_sent in reversed(current_chunk):
                prev_tok = count_tokens(prev_sent)
                if overlap_tokens + prev_tok <= overlap_token_target:
                    overlap_chunk.insert(0, prev_sent)
                    overlap_tokens += prev_tok
                else:
                    break

            current_chunk = overlap_chunk
            current_tokens = overlap_tokens

        current_chunk.append(sentence)
        current_tokens += sent_tokens

    if current_chunk:
        yield " ".join(current_chunk).strip()


def extract_metadata_tags(text: str, book_name: str = "") -> dict[str, Any]:
    """
    Extracts semantic metadata tags from chunk content:
    - Crops detected (ragi, paddy, arecanut, coconut, etc.)
    - Topic / chapter detection (disease, fertilizer, seeds, SRI, pest)
    """
    lower_text = text.lower() + " " + book_name.lower()
    crop_tags = []
    for crop, keywords in CROP_KEYWORDS.items():
        if any(kw in lower_text for kw in keywords):
            crop_tags.append(crop)

    # Detect chapter/topic
    topic = "general_agronomy"
    if any(
        w in lower_text for w in ["ರೋಗ", "disease", "ಶಿಲೀಂಧ್ರ", "ಬೆಂಕಿ ರೋಗ", "blast", "ಕೊಳೆ ರೋಗ", "koleroga"]
    ):
        topic = "crop_disease"
    elif any(w in lower_text for w in ["ಕೀಟ", "ಹುಳು", "pest", "beetle", "ಜಿಗಿ ಹುಳು", "bph"]):
        topic = "pest_management"
    elif any(w in lower_text for w in ["ಗೊಬ್ಬರ", "fertilizer", "npk", "ಸಾರಜನಕ", "ಜೀವಾಮೃತ", "ಎರೆಹುಳು"]):
        topic = "soil_and_fertilizer"
    elif any(w in lower_text for w in ["ತಳಿ", "variety", "gpu-28", "ಜ್ಯೋತಿ", "ಬಿತ್ತನೆ"]):
        topic = "variety_and_sowing"

    return {
        "crop_tags": ",".join(crop_tags) if crop_tags else "general",
        "topic": topic,
    }
