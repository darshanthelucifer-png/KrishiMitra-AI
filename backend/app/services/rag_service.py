"""Grounded chat: retrieve book chunks, gate on relevance, generate an answer from them."""

import hashlib
from typing import Any

from app.ai.crops import crops_in
from app.ai.hybrid_retriever import HybridRetriever
from app.ai.llm import LLMService
from app.ai.prompts import RAG_SYSTEM_PROMPT, RAG_USER_PROMPT_TEMPLATE
from app.core.config import settings
from app.core.logging import get_logger
from app.core.messages import GREETING, NOT_SURE, pick
from app.schemas.chat import ChatRequest, ChatResponse, Citation
from app.services.product_service import ProductService

logger = get_logger(__name__)

GREETING_WORDS = {
    "hi",
    "hello",
    "hey",
    "namaste",
    "namaskar",
    "namaskara",
    "ನಮಸ್ಕಾರ",
    "ಹಲೋ",
    "नमस्ते",
    "నమస్కారం",
    "good morning",
    "good evening",
    "good afternoon",
    "who are you",
    "what can you do",
    "help",
    "how are you",
    "what is your name",
}
GREETING_FIRST_WORDS = {
    "hi",
    "hello",
    "hey",
    "namaste",
    "namaskar",
    "namaskara",
    "ಹಲೋ",
    "ನಮಸ್ಕಾರ",
    "नमस्ते",
    "నమస్కారం",
}

STOPWORDS = {
    "ಮತ್ತು",
    "ಅಥವಾ",
    "ಇದು",
    "ಇವು",
    "ಆದರೆ",
    "ಹೇಗೆ",
    "ಏನು",
    "ಯಾವ",
    "ಯಾವಾಗ",
    "ಎಲ್ಲಿ",
    "ಮಾಡುವುದು",
    "ಮಾಡಬೇಕು",
    "ಬಗ್ಗೆ",
    "ಇದೆ",
    "ಇವೆ",
    "ಆಗಿ",
    "ರೀತಿ",
    "ಪ್ರಕಾರ",
    "ಮಾಡಲು",
    "how",
    "what",
    "which",
    "where",
    "when",
    "the",
    "and",
    "for",
    "with",
    "are",
}

MEDICINE_WORDS = (
    "medicine",
    "spray",
    "fungicide",
    "pesticide",
    "fertilizer",
    "cure",
    "control",
    "ಔಷಧ",
    "ಸಿಂಪಡ",
    "ಗೊಬ್ಬರ",
    "ರೋಗ",
    "दवा",
    "कीटनाशक",
    "खाद",
    "ఎరువు",
)


def _is_greeting(query: str) -> bool:
    clean = query.strip().lower().rstrip("!.,?:;")
    if not clean or clean in GREETING_WORDS:
        return True
    words = clean.split()
    return words[0] in GREETING_FIRST_WORDS and len(words) <= 5


def _query_terms(query: str) -> list[str]:
    words = (w.strip("!?.,()[]\"' ") for w in query.lower().split())
    return [w for w in words if len(w) > 2 and w not in STOPWORDS]


def _relevant_chunks(chunks: list[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    """Gate + dedupe. A chunk is kept only if:
    - its rerank score clears the threshold,
    - it mentions a crop named in the question (when the question names one), and
    - it shares a query term or matched BM25 (when the question names no crop),
    - its content is not a duplicate of a chunk already kept.
    """
    terms, query_crops = _query_terms(query), crops_in(query)
    kept, seen = [], set()
    for chunk in chunks:
        if chunk.get("rerank_score", 0.0) < settings.rerank_confidence_threshold:
            continue
        text = chunk.get("text", "")
        if query_crops:
            if not (crops_in(text) & query_crops):
                continue
        elif terms and chunk.get("bm25_score", 0.0) <= 0.0 and not any(t in text.lower() for t in terms):
            continue
        digest = hashlib.sha1(" ".join(text.split()).encode("utf-8")).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        kept.append(chunk)
    return kept


def _context_and_citations(chunks: list[dict[str, Any]]) -> tuple[str, list[Citation]]:
    """Build the prompt context and the citation list from the SAME chunks, numbered identically."""
    blocks: list[str] = []
    citations: list[Citation] = []
    for n, chunk in enumerate(chunks, start=1):
        book, page, text = chunk.get("book", ""), chunk.get("page", 1), chunk.get("text", "").strip()
        blocks.append(f"[{n}] Source: {book}, Page: {page}\n{text}")
        score = chunk.get("rerank_score")
        citations.append(
            Citation(
                book=book,
                page=page,
                chunk_id=chunk.get("id") or chunk.get("chunk_id"),
                excerpt=text[:200] + ("..." if len(text) > 200 else ""),
                score=round(score, 4) if score is not None else None,
            )
        )
    return "\n\n".join(blocks), citations


def _debug_info(request: ChatRequest, chunks: list[dict[str, Any]], top_confidence: float) -> dict | None:
    if not settings.debug_rag:
        return None
    return {
        "query": request.query,
        "top_confidence": top_confidence,
        "threshold": settings.rerank_confidence_threshold,
        "chunks": [
            {
                "chunk_id": c.get("id") or c.get("chunk_id"),
                "book": c.get("book"),
                "page": c.get("page"),
                "rerank_score": c.get("rerank_score"),
                "bm25_score": c.get("bm25_score"),
                "text_snippet": c.get("text", "")[:250],
            }
            for c in chunks
        ],
    }


class RAGService:
    @classmethod
    async def answer(cls, request: ChatRequest) -> ChatResponse:
        lang = request.language
        if _is_greeting(request.query):
            return ChatResponse(
                answer=pick(GREETING, lang),
                language=lang,
                sources_found=True,
                model_used="greeting",
                confidence=1.0,
            )

        try:
            chunks, top_confidence, is_confident = await HybridRetriever.retrieve(
                query=request.query, language=lang, top_k=request.n_results
            )
        except Exception as exc:
            logger.error(f"Hybrid retrieval failed: {exc}")
            chunks, top_confidence, is_confident = [], 0.0, False

        debug = _debug_info(request, chunks, top_confidence)
        relevant = _relevant_chunks(chunks, request.query) if is_confident else []

        if not relevant:
            logger.info(f"Confidence gate: no relevant chunks (top={top_confidence:.3f}).")
            return ChatResponse(
                answer=pick(NOT_SURE, lang),
                language=lang,
                sources_found=False,
                model_used="confidence-gate",
                confidence=round(top_confidence, 4),
                debug_info=debug,
            )

        context, citations = _context_and_citations(relevant)
        user_prompt = RAG_USER_PROMPT_TEMPLATE.format(context=context, question=request.query)
        generated = await LLMService.generate_rag_answer(
            system_prompt=RAG_SYSTEM_PROMPT, user_prompt=user_prompt, context_chunks=relevant, language=lang
        )
        if not generated.grounded:
            return ChatResponse(
                answer=generated.text,
                language=lang,
                sources_found=False,
                model_used=generated.model,
                confidence=round(top_confidence, 4),
                debug_info=debug,
            )

        products = []
        if any(w in request.query.lower() for w in MEDICINE_WORDS):
            products = ProductService.get_recommendations_for_condition(
                condition_key=request.query, language=lang, limit=3
            )

        return ChatResponse(
            answer=generated.text,
            citations=citations,  # exactly the chunks the answer was generated from
            language=generated.language,  # the language the answer is really in (drives TTS)
            sources_found=True,
            model_used=generated.model,
            confidence=round(top_confidence, 4),
            recommended_products=products,
            debug_info=debug,
        )
