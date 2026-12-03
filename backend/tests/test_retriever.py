"""Retrieval pieces. Model calls are mocked: these check our logic, not the hosted models."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai import embeddings, reranker
from app.ai.hybrid_retriever import HybridRetriever
from app.core.config import settings


def _resp(payload):
    r = MagicMock()
    r.json.return_value = payload
    return r


def _vec(hot: int) -> list[float]:
    v = [0.0] * settings.embedding_dim
    v[hot] = 3.0
    return v


async def test_embed_normalizes_and_checks_dimension():
    with patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=_resp([_vec(0), _vec(1)]))):
        out = await embeddings.embed(["a", "b"])
    assert out is not None and len(out) == 2 and out[0][0] == pytest.approx(1.0)

    with patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=_resp([[0.1, 0.2]]))):
        assert await embeddings.embed(["a"]) is None  # wrong model / dim -> refuse, no fallback


async def test_embed_unavailable_returns_none():
    with patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=None)):
        assert await embeddings.embed(["ರಾಗಿ"]) is None


async def test_rerank_orders_by_cross_encoder_score():
    cands = [{"text": "coconut beetle"}, {"text": "ragi blast"}]
    payload = [[{"label": "LABEL_0", "score": 0.05}], [{"label": "LABEL_0", "score": 0.92}]]
    with patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=_resp(payload))):
        ranked = await reranker.rerank("ragi blast", cands, top_k=5)
    assert [c["text"] for c in ranked] == ["ragi blast", "coconut beetle"]
    assert ranked[0]["rerank_score"] == 0.92


async def test_rerank_unavailable_returns_nothing():
    with patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=None)):
        assert await reranker.rerank("q", [{"text": "x"}], top_k=5) == []


async def test_hybrid_without_reranker_is_not_confident():
    bm25 = MagicMock()
    bm25.search.return_value = [{"id": "c1", "text": "ರಾಗಿ ಬೆಂಕಿ ರೋಗ", "book": "b", "page": 1}]
    with (
        patch.object(HybridRetriever, "expand_queries", new=AsyncMock(return_value=["ರಾಗಿ ಬೆಂಕಿ ರೋಗ"])),
        patch.object(HybridRetriever, "get_bm25", return_value=bm25),
        patch("app.ai.hf_client.post_model", new=AsyncMock(return_value=None)),
    ):
        chunks, top, confident = await HybridRetriever.retrieve("ರಾಗಿ ಬೆಂಕಿ ರೋಗ")
    assert chunks == [] and top == 0.0 and confident is False


def test_rrf_merges_same_chunk_from_both_channels():
    dense = [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}]
    sparse = [{"id": "b", "text": "B"}, {"id": "c", "text": "C"}]
    fused = HybridRetriever._reciprocal_rank_fusion(dense, sparse)
    assert [d["id"] for d in fused][0] == "b"  # found by both -> ranked first
    assert len(fused) == 3


@pytest.mark.requires_kb
def test_chroma_stores_and_searches_precomputed_vectors():
    from app.ai.retriever import ChromaRetriever

    unit = [v / 3.0 for v in _vec(0)], [v / 3.0 for v in _vec(1)]
    metas = [{"book": "ರಾಗಿ ಕೈಪಿಡಿ", "page": 2}, {"book": "ತೋಟಗಾರಿಕೆ", "page": 1}]
    assert ChromaRetriever.add_documents(["ರಾಗಿ", "ತೆಂಗು"], list(unit), metas, ["t1", "t2"]) == 2
    hits = ChromaRetriever.search_by_vector(unit[0], top_k=1)
    assert hits[0]["id"] == "t1" and hits[0]["page"] == 2
    with pytest.raises(ValueError):
        ChromaRetriever.add_documents(["x"], [[0.1, 0.2]], [{"book": "b", "page": 1}], ["bad"])
