"""
Cross-Encoder Reranker Service for AgriSaarthi AI.
Re-scores candidate chunks retrieved from Dense (BGE-M3) and Sparse (BM25)
using BAAI/bge-reranker-v2-m3, filtering out irrelevant chunks.
"""

from typing import Any, Dict, List, Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RerankerService:
    """
    Reranks (Query, Document) candidate pairs using cross-encoder architecture
    to establish fine-grained semantic relevance.
    """

    _model: Any = None
    _model_failed: bool = False

    @classmethod
    def get_model(cls) -> Optional[Any]:
        """Lazy loads CrossEncoder model specified in settings.reranker_model."""
        if cls._model is not None:
            return cls._model
        if cls._model_failed:
            return None

        token = settings.hf_token.strip() if settings.hf_token else None
        # Try loading with token (if set), then without — public models don't need one
        attempts = [{"token": token}, {"token": None}] if token else [{"token": None}]

        for kwargs in attempts:
            try:
                from sentence_transformers import CrossEncoder
                cls._model = CrossEncoder(
                    settings.reranker_model,
                    max_length=512,
                    **kwargs,
                )
                logger.info(f"CrossEncoder '{settings.reranker_model}' loaded successfully.")
                return cls._model
            except Exception as exc:
                logger.debug(f"CrossEncoder load attempt failed: {exc}")

        logger.warning(
            f"Could not load CrossEncoder '{settings.reranker_model}'. "
            "Using fallback hybrid reciprocal score blender."
        )
        cls._model_failed = True
        return None

    @classmethod
    def _compute_fallback_score(
        cls,
        query: str,
        candidate: Dict[str, Any],
        expanded_queries: Optional[List[str]] = None,
    ) -> float:
        """
        Lightweight fallback scorer combining:
        - Dense vector cosine similarity
        - BM25 lexical score
        - Cross-lingual term overlap in Kannada & English
        """
        dense_score = candidate.get("score")
        if dense_score is None:
            dist = candidate.get("distance", 1.0)
            dense_score = max(0.0, 1.0 - float(dist)) if dist is not None else 0.5

        bm25_raw = candidate.get("bm25_score", 0.0)
        import math
        bm25_norm = math.tanh(bm25_raw / 6.0)

        # Filter common grammatical stopwords so only substantive domain words count
        stopwords = {
            "ಮತ್ತು", "ಅಥವಾ", "ಇದು", "ಇವು", "ಆದರೆ", "ಹೇಗೆ", "ಏನು", "ಯಾವ", "ಯಾವಾಗ", "ಎಲ್ಲಿ",
            "ಮಾಡುವುದು", "ಮಾಡಬೇಕು", "ಬಗ್ಗೆ", "ಇದೆ", "ಇವೆ", "ಆಗಿ", "ರೀತಿ", "ಪ್ರಕಾರ", "ಮಾಡಲು",
            "how", "what", "which", "where", "when", "the", "and", "or", "for", "with", "is", "are", "to"
        }
        all_query_text = " ".join([query] + (expanded_queries or []))
        q_words = [w.strip("!?,.()[]\"' ") for w in all_query_text.lower().split() if len(w) > 1]
        q_substantive = [w for w in q_words if w not in stopwords and len(w) > 1] or q_words

        text_lower = candidate.get("text", "").lower()
        overlap_count = sum(1 for w in q_substantive if w in text_lower)
        overlap_ratio = (overlap_count / max(len(q_substantive), 1))

        # Strict gate for out-of-domain queries: if zero domain keyword overlap AND zero BM25 match
        if overlap_count == 0 and bm25_raw <= 0.0:
            return round(float(dense_score) * 0.15, 4)

        # Weighted blend with keyword confirmation boost
        base_score = (0.30 * float(dense_score)) + (0.45 * bm25_norm) + (0.25 * overlap_ratio)
        if overlap_count >= 1 or bm25_raw > 1.0:
            base_score += 0.15

        return round(min(1.0, max(0.0, base_score)), 4)

    @classmethod
    def rerank(
        cls,
        query: str,
        candidates: List[Dict[str, Any]],
        top_k: int = 5,
        expanded_queries: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Takes candidate chunks (from dense + BM25), scores them with cross-encoder,
        and returns top_k highest-confidence chunks with 'rerank_score'.
        """
        if not candidates:
            return []

        model = cls.get_model()

        if model is not None:
            try:
                pairs = [[query, c.get("text", "")] for c in candidates]
                raw_scores = model.predict(pairs)

                import math
                for i, score in enumerate(raw_scores):
                    raw_val = float(score)
                    if raw_val <= 0:
                        prob = 0.0
                    else:
                        prob = 2.0 * ((1.0 / (1.0 + math.exp(-raw_val))) - 0.5)

                    # Gate against false positives: check domain keyword overlap
                    fallback_score = cls._compute_fallback_score(query, candidates[i], expanded_queries=expanded_queries)
                    if fallback_score < 0.20:
                        prob = min(prob, fallback_score)

                    candidates[i]["rerank_score"] = round(float(prob), 4)
            except Exception as err:
                logger.warning(f"CrossEncoder inference failed: {err}. Falling back.")
                for c in candidates:
                    c["rerank_score"] = cls._compute_fallback_score(query, c, expanded_queries=expanded_queries)
        else:
            for c in candidates:
                c["rerank_score"] = cls._compute_fallback_score(query, c, expanded_queries=expanded_queries)

        # Sort descending by rerank score
        ranked = sorted(candidates, key=lambda x: x.get("rerank_score", 0.0), reverse=True)
        return ranked[:top_k]
