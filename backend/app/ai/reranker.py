"""Cross-encoder reranking with BAAI/bge-reranker-v2-m3 via the HF Inference API.

If the reranker is unavailable we return nothing: answering from unranked chunks is how the old
app produced off-topic answers. The farmer then gets the polite "not sure" reply.
"""

from typing import Any

from app.ai import hf_client
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _score(item: Any) -> float | None:
    # text-classification returns [{"label": ..., "score": p}] or {"label":..., "score": p}
    if isinstance(item, list) and item:
        item = max(item, key=lambda x: x.get("score", 0.0))
    if isinstance(item, dict) and "score" in item:
        return float(item["score"])
    return None


async def rerank(query: str, candidates: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
    """Adds `rerank_score` (0..1) to each candidate and returns the top_k. [] if unavailable."""
    if not candidates:
        return []
    pairs = [{"text": query, "text_pair": c.get("text", "")[:2000]} for c in candidates]
    resp = await hf_client.post_model(settings.reranker_model, json={"inputs": pairs}, timeout=60.0)
    if resp is None:
        logger.warning("Reranker unavailable; returning no chunks (confidence gate -> not sure).")
        return []
    payload = resp.json()
    scores = [_score(p) for p in payload] if isinstance(payload, list) else []
    if len(scores) != len(candidates) or any(s is None for s in scores):
        logger.warning("Unexpected reranker response shape; returning no chunks.")
        return []
    for cand, score in zip(candidates, scores, strict=True):
        cand["rerank_score"] = round(score, 4)
    return sorted(candidates, key=lambda c: c["rerank_score"], reverse=True)[:top_k]
