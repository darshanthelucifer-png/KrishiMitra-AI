"""
AgriSaarthi AI - ASR Spelling Normalization & Audio Caching Utilities (Phase 2).
Provides:
1. Fast rule-based + LLM phonetic spelling normalizer for Indic agricultural queries.
   (Strictly normalizes spelling, NEVER adds facts).
2. Spoken response condenser (under 40 seconds) keeping full detail on screen.
3. Content-addressable audio caching by hash(text + caption + language).
"""

import hashlib
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Agricultural domain spelling correction dictionary (Kannada, English, Hindi, Telugu)
ASR_DICTIONARY_RULES: Dict[str, Dict[str, str]] = {
    "kn": {
        "ಟೊಮೆಟೊ": "ಟೊಮೇಟೊ",
        "ಟೊಮಾಟೊ": "ಟೊಮೇಟೊ",
        "ಟೊಮೇಟೊ ರೊಗ": "ಟೊಮೇಟೊ ರೋಗ",
        "ರೊಗ": "ರೋಗ",
        "ಕೀಟಬಾದೆ": "ಕೀಟಬಾಧೆ",
        "ಕೀಟಭಾದೆ": "ಕೀಟಬಾಧೆ",
        "ಬುದಿ ರೋಗ": "ಬೂದಿ ರೋಗ",
        "ಬೂದಿರೋಗ": "ಬೂದಿ ರೋಗ",
        "ಕೊಳೇ ರೋಗ": "ಕೊಳೆ ರೋಗ",
        "ಕೊಳೆರೋಗ": "ಕೊಳೆ ರೋಗ",
        "ಎಲೆಚುಕ್ಕೆ": "ಎಲೆ ಚುಕ್ಕೆ",
        "ಔಷದ": "ಔಷಧ",
        "ಶಿಲಿಂದ್ರ": "ಶಿಲೀಂಧ್ರ",
        "ಯೂರಿಯ": "ಯೂರಿಯಾ",
        "ಬೇವಿನಣ್ಣೆ": "ಬೇವಿನ ಎಣ್ಣೆ",
        "ಗೊಬ್ರ": "ಗೊಬ್ಬರ",
        "ರಾಗೀ": "ರಾಗಿ",
        "ಬೆಳೆಗಳಲಿಗೆ": "ಬೆಳೆಗಳಿಗೆ",
        "ಹೇಗೆಮಾಡುವುದು": "ಹೇಗೆ ಮಾಡುವುದು",
        "ಅಡಕೆ": "ಅಡಿಕೆ",
    },
    "en": {
        "tomoto": "tomato",
        "pototo": "potato",
        "dieases": "disease",
        "desease": "disease",
        "diseas": "disease",
        "pestiside": "pesticide",
        "fungiside": "fungicide",
        "fertelizer": "fertilizer",
        "fertilisar": "fertilizer",
        "neem oil": "neem oil",
        "areca nut": "arecanut",
        "ragi crop": "ragi crop",
        "blast diesase": "blast disease",
    },
    "hi": {
        "कीटनासक": "कीटनाशक",
        "फफूंदी रोग": "फफूंद रोग",
        "दवाइ": "दवाई",
        "यूरिया खाद": "यूरिया खाद",
        "टमाटर रोग": "टमाटर रोग",
    },
    "te": {
        "పురుగుల మందు": "పురుగుల మందు",
        "తెగులు నివారణ": "తెగులు నివారణ",
    },
}

ON_SCREEN_NOTICES = {
    "kn": "ಹೆಚ್ಚಿನ ವಿವರಗಳು ಪರದೆಯ ಮೇಲೆ ಲಭ್ಯವಿದೆ.",
    "hi": "विस्तृत विवरण स्क्रीन पर उपलब्ध है।",
    "te": "పూర్తి వివరాలు స్క్రీన్ పై అందుబాటులో ఉన్నాయి.",
    "en": "Full details are available on your screen.",
}


def normalize_asr_spelling(text: str, language: str = "kn") -> Tuple[str, bool]:
    """
    Normalizes phonetic and ASR transcription misrecognitions in agricultural queries.
    Uses fast domain dictionary rules, strictly preserving facts.
    Returns: (cleaned_text, was_modified)
    """
    if not text:
        return "", False

    cleaned = text
    modified = False

    # Apply language-specific domain rules
    lang_rules = ASR_DICTIONARY_RULES.get(language, {})
    for error_token, correct_token in lang_rules.items():
        if error_token in cleaned:
            cleaned = cleaned.replace(error_token, correct_token)
            modified = True

    # Also apply general English rules if any English terms are mixed in
    for error_token, correct_token in ASR_DICTIONARY_RULES.get("en", {}).items():
        pattern = re.compile(rf"\b{re.escape(error_token)}\b", re.IGNORECASE)
        if pattern.search(cleaned):
            cleaned = pattern.sub(correct_token, cleaned)
            modified = True

    # Clean redundant whitespaces
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned, modified


async def normalize_asr_spelling_with_llm(
    text: str,
    language: str = "kn",
) -> Tuple[str, bool]:
    """
    Lightweight spelling cleanup using HF LLM strictly for orthographic/spelling normalization.
    Guarded with strict output length and safety checks to never hallucinate or add facts.
    """
    cleaned_rule, was_modified = normalize_asr_spelling(text, language)

    if not settings.hf_token or not settings.enable_asr_spell_check:
        return cleaned_rule, was_modified

    # If text is very short (< 3 words), dictionary normalization is sufficient
    if len(cleaned_rule.split()) < 3:
        return cleaned_rule, was_modified

    prompt = (
        f"You are a strict Indic ASR spelling corrector for agriculture.\n"
        f"Correct any obvious spelling or phonetic transcription errors in the sentence below.\n"
        f"STRICT RULES:\n"
        f"- Do NOT answer the question.\n"
        f"- Do NOT add any facts, advice, or new words.\n"
        f"- Keep the exact original language ({language}).\n"
        f"- Output ONLY the corrected sentence without quotes or explanation.\n\n"
        f"Input: {cleaned_rule}\n"
        f"Corrected:"
    )

    try:
        endpoint = f"https://api-inference.huggingface.co/models/{settings.hf_model}"
        headers = {
            "Authorization": f"Bearer {settings.hf_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": max(30, int(len(cleaned_rule.split()) * 2)),
                "temperature": 0.05,
                "return_full_text": False,
            },
        }

        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.post(endpoint, json=payload, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and len(data) > 0:
                    generated = data[0].get("generated_text", "").strip()
                    # Strip any prefix like "Corrected:"
                    generated = re.sub(r"^(Corrected:\s*|\"|\')", "", generated).strip().strip("\"'")
                    first_line = generated.split("\n")[0].strip()

                    # Guardrail: check length deviation (< 35% difference) and avoid conversational phrases
                    word_ratio = len(first_line.split()) / max(1, len(cleaned_rule.split()))
                    has_filler = any(f in first_line.lower() for f in ["here is", "sure", "i have", "corrected sentence", "note:"])

                    if 0.65 <= word_ratio <= 1.35 and not has_filler and len(first_line) > 0:
                        return first_line, True
    except Exception as exc:
        logger.debug(f"LLM spelling normalizer skipped/timed out: {exc}")

    return cleaned_rule, was_modified


def extract_spoken_summary(text: str, max_words: Optional[int] = None, language: str = "kn") -> str:
    """
    Extracts a concise spoken summary (under ~35-40 seconds) from a detailed RAG response.
    Full detailed text remains on screen for visual reference.
    """
    limit = max_words or settings.max_spoken_words
    if not text:
        return ""

    # Clean markdown headers, asterisks, brackets
    clean = re.sub(r"[#*`_~]", "", text)
    clean = re.sub(r"\[\d+\]", "", clean)  # Remove citation indices like [1]
    clean = re.sub(r"\s+", " ", clean).strip()

    words = clean.split()
    if len(words) <= limit:
        return clean

    # Split into sentences along Indic and Western sentence terminators
    sentences = re.split(r"(?<=[।॥?!.\n])\s+", clean)
    spoken_sentences: List[str] = []
    current_count = 0

    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        sent_words = sent.split()
        if current_count + len(sent_words) <= limit:
            spoken_sentences.append(sent)
            current_count += len(sent_words)
        else:
            # If even the first sentence is too long, truncate it nicely
            if not spoken_sentences:
                truncated = " ".join(sent_words[:limit])
                spoken_sentences.append(truncated)
            break

    concise = " ".join(spoken_sentences).strip()
    notice = ON_SCREEN_NOTICES.get(language, ON_SCREEN_NOTICES["en"])
    return f"{concise} {notice}"


def get_audio_cache_key(text: str, caption: str, language: str) -> str:
    """Computes a deterministic content-addressable SHA256 hash for audio synthesis caching."""
    raw = f"{language.strip()}::{caption.strip()}::{text.strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def get_cached_audio(cache_key: str) -> Optional[bytes]:
    """Retrieves cached WAV audio bytes from local disk if available."""
    cache_dir = Path(settings.audio_cache_dir)
    file_path = cache_dir / f"{cache_key}.wav"
    if file_path.exists():
        try:
            return file_path.read_bytes()
        except Exception as exc:
            logger.warning(f"Failed to read cached audio file {file_path}: {exc}")
    return None


def save_cached_audio(cache_key: str, audio_bytes: bytes) -> None:
    """Saves synthesized audio bytes to local cache directory."""
    if not audio_bytes or len(audio_bytes) < 44:
        return
    try:
        cache_dir = Path(settings.audio_cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        file_path = cache_dir / f"{cache_key}.wav"
        file_path.write_bytes(audio_bytes)
        logger.info(f"Cached synthesized audio to {file_path} ({len(audio_bytes)} bytes)")
    except Exception as exc:
        logger.warning(f"Failed to save cached audio file {cache_key}: {exc}")
