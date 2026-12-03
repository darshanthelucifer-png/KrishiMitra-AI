"""Answer generation from retrieved chunks.

Order of preference (never answers without chunks):
1. LLM reasons and answers in English from the sources, then a real MT model translates it.
2. Extractive answer: the most relevant source sentences, verbatim (no invented content).
The returned language is detected from the answer text, so callers (and TTS) never mislabel it.
"""

from dataclasses import dataclass

from app.ai import hf_client
from app.ai.prompts import CHEMICAL_HINTS, NOT_IN_SOURCES, SAFETY_NOTE
from app.core.config import settings
from app.core.logging import get_logger
from app.core.messages import NOT_SURE, pick

logger = get_logger(__name__)

_SOURCE_LABEL = {"kn": "ಮೂಲ", "hi": "स्रोत", "te": "ఆధారం", "en": "Source"}
_PAGE_LABEL = {"kn": "ಪುಟ", "hi": "पृष्ठ", "te": "పేజీ", "en": "Page"}
_LOCAL_CHEMICAL_HINTS = ("ಸಿಂಪಡ", "ಗ್ರಾಂ", "ಮಿ.ಲೀ", "ಶಿಲೀಂಧ್ರನಾಶಕ", "ಕೀಟನಾಶಕ", "छिड़क", "ग्राम", "పిచికారీ")

# Machine-translation engines whose output is a real sentence translation (not word swaps).
_REAL_MT_PREFIXES = ("facebook/nllb", "ai4bharat/indictrans")


@dataclass
class GeneratedAnswer:
    text: str
    model: str
    language: str
    grounded: bool  # False when the sources did not contain the answer


def mentions_chemicals(text: str) -> bool:
    low = text.lower()
    return any(h in low for h in CHEMICAL_HINTS) or any(h in text for h in _LOCAL_CHEMICAL_HINTS)


def detect_language(text: str) -> str:
    from app.services.translation_service import translation_service

    return translation_service.detect_language(text)


async def _to_language(text_en: str, language: str) -> str | None:
    """Translates an English answer; returns None unless a real MT model produced it."""
    if language == "en":
        return text_en
    from app.services.translation_service import translation_service

    result = await translation_service.translate(text=text_en, target_language=language, source_language="en")
    return result.translated_text if result.model.startswith(_REAL_MT_PREFIXES) else None


def _with_safety(answer: str, language: str) -> str:
    return f"{answer}\n\n{pick(SAFETY_NOTE, language)}" if mentions_chemicals(answer) else answer


class LLMService:
    @classmethod
    async def generate_rag_answer(
        cls, system_prompt: str, user_prompt: str, context_chunks: list[dict], language: str = "kn"
    ) -> GeneratedAnswer:
        if not context_chunks:
            return GeneratedAnswer(pick(NOT_SURE, language), "confidence-gate", language, grounded=False)

        english = await hf_client.chat(
            settings.hf_model,
            [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            temperature=settings.rag_temperature,
        )
        if english and NOT_IN_SOURCES in english:
            return GeneratedAnswer(
                pick(NOT_SURE, language), f"hf:{settings.hf_model}", language, grounded=False
            )

        if english and len(english) >= 10:
            localized = await _to_language(english, language)
            if localized:
                return GeneratedAnswer(
                    _with_safety(localized, language), f"hf:{settings.hf_model}", language, True
                )
            logger.info("No MT available for the LLM answer; using extractive answer from sources.")

        text = cls._extractive_answer(context_chunks, language)
        lang = detect_language(text)
        return GeneratedAnswer(_with_safety(text, lang), "extractive", lang, grounded=True)

    @staticmethod
    def _extractive_answer(chunks: list[dict], language: str) -> str:
        """Most relevant source sentences, verbatim, with book/page labels. Adds nothing new."""
        sections = []
        for chunk in chunks[:2]:
            sentences = [
                s.strip() for s in chunk.get("text", "").replace("\n", ". ").split(".") if len(s.strip()) > 15
            ][:3]
            if not sentences:
                continue
            bullets = "\n".join(f"- {s}." for s in sentences)
            label = f"{pick(_SOURCE_LABEL, language)}: {chunk.get('book', '')}, {pick(_PAGE_LABEL, language)} {chunk.get('page', 1)}"
            sections.append(f"{label}\n{bullets}")
        return "\n\n".join(sections) if sections else pick(NOT_SURE, language)
