"""Hybrid retrieval: bge-m3 dense + BM25 sparse, fused with Reciprocal Rank Fusion, then reranked by
bge-reranker-v2-m3. The query is also searched in English/Kannada translation (books are Kannada).
The confidence gate in RAGService decides whether anything is good enough to answer from.
"""

from typing import Any

from app.ai import embeddings, reranker
from app.ai.bm25 import BM25Retriever
from app.ai.retriever import ChromaRetriever
from app.core.config import settings
from app.core.logging import get_logger
from app.services.translation_service import translation_service

logger = get_logger(__name__)


class HybridRetriever:
    """Coordinates dual-query hybrid search, fusion, and reranking."""

    _bm25: BM25Retriever | None = None

    @classmethod
    def get_bm25(cls) -> BM25Retriever:
        """Initializes and returns cached BM25 instance indexed on ChromaDB documents."""
        if cls._bm25 is None or cls._bm25.total_docs == 0:
            cls._bm25 = BM25Retriever()
            cls.sync_bm25()
        return cls._bm25

    @classmethod
    def sync_bm25(cls) -> int:
        """Fetches all documents from ChromaDB and indexes them into BM25."""
        bm25 = cls._bm25 or BM25Retriever()
        try:
            collection = ChromaRetriever.get_collection()
            count = collection.count()
            if count == 0:
                logger.warning("ChromaDB is empty; BM25 has 0 documents.")
                cls._bm25 = bm25
                return 0

            # Retrieve all chunks from collection
            data = collection.get(include=["documents", "metadatas"])
            docs = data.get("documents", [])
            metas = data.get("metadatas", [])
            ids = data.get("ids", [])

            indexed_records = []
            for i in range(len(docs)):
                meta = metas[i] if i < len(metas) else {}
                indexed_records.append(
                    {
                        "id": ids[i] if i < len(ids) else f"chunk_{i}",
                        "text": docs[i],
                        "book": meta.get("book", "Kannada Agriculture Handbook"),
                        "page": meta.get("page", 1),
                        "crop_tags": meta.get("crop_tags", "general"),
                        "topic": meta.get("topic", "general_agronomy"),
                    }
                )

            bm25.index_documents(indexed_records)
            cls._bm25 = bm25
            logger.info(f"BM25 index successfully built with {len(indexed_records)} chunks.")
            return len(indexed_records)
        except Exception as exc:
            logger.warning(f"Failed to sync BM25 index: {exc}")
            cls._bm25 = bm25
            return 0

    @classmethod
    async def expand_queries(cls, query: str, language: str) -> list[str]:
        """
        Query Pipeline Step:
        Detects language -> translates query to English while retaining original query.
        Returns unique search queries: [original_query, expanded_query].
        """
        queries = [query.strip()]
        detected_lang = translation_service.detect_language(query)

        # Bi-directional query expansion:
        # If Indic (kn, hi, te) -> generate English translation
        # If English (en) -> generate Kannada translation (since books are in Kannada)
        if detected_lang in {"kn", "hi", "te"}:
            try:
                en_resp = await translation_service.translate(
                    text=query,
                    target_language="en",
                    source_language=detected_lang,
                )
                en_query = en_resp.translated_text.strip()
                if en_query and en_query.lower() != query.lower():
                    queries.append(en_query)
            except Exception as err:
                logger.debug(f"Query expansion translation to English skipped: {err}")
        else:
            try:
                kn_resp = await translation_service.translate(
                    text=query,
                    target_language="kn",
                    source_language="en",
                )
                kn_query = kn_resp.translated_text.strip()
                if kn_query and kn_query.lower() != query.lower():
                    queries.append(kn_query)
            except Exception as err:
                logger.debug(f"Query expansion translation to Kannada skipped: {err}")

        return list(dict.fromkeys(queries))

    @staticmethod
    def _get_doc_id(doc: dict[str, Any]) -> str:
        """Unified document ID extraction — consistent across dense & BM25 channels."""
        return doc.get("chunk_id") or doc.get("id") or doc.get("text", "")[:80]

    @classmethod
    def _reciprocal_rank_fusion(
        cls,
        dense_results: list[dict[str, Any]],
        bm25_results: list[dict[str, Any]],
        rrf_k: int = 60,
    ) -> list[dict[str, Any]]:
        """
        Merges dense and sparse result lists using Reciprocal Rank Fusion (RRF).
        Score(d) = sum(1 / (k + rank)) across ranking channels.
        Uses unified _get_doc_id to prevent the same document appearing twice
        under different keys (chunk_id vs id).
        """
        fused_scores: dict[str, float] = {}
        doc_store: dict[str, dict[str, Any]] = {}

        # 1. Process dense rankings
        for rank, doc in enumerate(dense_results, start=1):
            doc_id = cls._get_doc_id(doc)
            fused_scores[doc_id] = fused_scores.get(doc_id, 0.0) + (1.0 / (rrf_k + rank))
            if doc_id not in doc_store:
                doc_store[doc_id] = doc

        # 2. Process BM25 rankings
        for rank, doc in enumerate(bm25_results, start=1):
            doc_id = cls._get_doc_id(doc)
            fused_scores[doc_id] = fused_scores.get(doc_id, 0.0) + (1.0 / (rrf_k + rank))
            if doc_id not in doc_store:
                doc_store[doc_id] = doc

        # Sort by fused score descending
        sorted_ids = sorted(fused_scores.keys(), key=lambda d_id: fused_scores[d_id], reverse=True)
        fused_candidates = []
        for d_id in sorted_ids:
            item = dict(doc_store[d_id])
            item["rrf_score"] = round(fused_scores[d_id], 5)
            fused_candidates.append(item)

        return fused_candidates

    @staticmethod
    def _dedupe(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen, out = set(), []
        for d in docs:
            key = (d.get("book"), d.get("page"), d.get("text", "")[:60])
            if key not in seen:
                seen.add(key)
                out.append(d)
        return out

    @classmethod
    async def retrieve(
        cls,
        query: str,
        language: str = "kn",
        top_k: int = 5,
    ) -> tuple[list[dict[str, Any]], float, bool]:
        """Returns (reranked_chunks, top_rerank_score, top_score >= threshold)."""
        search_queries = await cls.expand_queries(query, language)
        pool_size = settings.top_k_retrieval
        bm25 = cls.get_bm25()

        dense: list[dict[str, Any]] = []
        vectors = await embeddings.embed(search_queries)
        if vectors is None:
            logger.warning("Embedding model unavailable; using BM25 candidates only.")
        else:
            for vec in vectors:
                dense.extend(ChromaRetriever.search_by_vector(vec, top_k=pool_size))

        sparse: list[dict[str, Any]] = []
        for q in search_queries:
            sparse.extend(bm25.search(query=q, top_k=pool_size))

        fused = cls._reciprocal_rank_fusion(cls._dedupe(dense), cls._dedupe(sparse))[:pool_size]
        if not fused:
            return [], 0.0, False

        ranked = await reranker.rerank(query, fused, top_k=top_k)
        top = ranked[0]["rerank_score"] if ranked else 0.0
        return ranked, top, top >= settings.rerank_confidence_threshold
