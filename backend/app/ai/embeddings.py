"""Dense embeddings with BAAI/bge-m3 (and nothing else) via the HF Inference API.

No local or hash fallback: vectors from a different model live in a different space and would
silently return wrong chunks. If the model is unavailable, callers get None and the retriever
falls back to BM25 only, then the reranker and confidence gate decide.
"""

import math

from app.ai import hf_client
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

BATCH_SIZE = 16


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _as_vectors(payload, expected: int) -> list[list[float]] | None:
    """HF returns one pooled vector per input for sentence-transformers models."""
    if not isinstance(payload, list) or len(payload) != expected:
        return None
    vectors = []
    for item in payload:
        # Token-level output ([tokens][dim]) means the endpoint is not pooling: mean-pool it.
        if item and isinstance(item[0], list):
            dim = len(item[0])
            item = [sum(tok[i] for tok in item) / len(item) for i in range(dim)]
        if len(item) != settings.embedding_dim:
            logger.error(f"Embedding dim {len(item)} != configured {settings.embedding_dim}")
            return None
        vectors.append(_normalize([float(v) for v in item]))
    return vectors


async def embed(texts: list[str]) -> list[list[float]] | None:
    """Embeds texts with settings.embedding_model. Returns None if any batch fails."""
    out: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        resp = await hf_client.post_model(settings.embedding_model, json={"inputs": batch}, timeout=60.0)
        vectors = _as_vectors(resp.json(), len(batch)) if resp is not None else None
        if vectors is None:
            return None
        out.extend(vectors)
    return out
