"""
Hybrid Retriever for AgriSaarthi AI (Phase 1: Accurate RAG).
Combines:
1. Dual-Query Expansion (Original Indic + Translated English)
2. Dense Multilingual Retrieval (ChromaDB with BAAI/bge-m3)
3. Sparse Lexical Retrieval (BM25Okapi)
4. Reciprocal Rank Fusion (RRF) deduplication & candidate pooling (top 20)
5. Cross-Encoder Reranking (BAAI/bge-reranker-v2-m3) -> top 4-5
6. Confidence Gating against settings.rerank_confidence_threshold
"""

from typing import Any, Dict, List, Optional, Tuple
from app.ai.bm25 import BM25Retriever
from app.ai.reranker import RerankerService
from app.ai.retriever import ChromaRetriever
from app.core.config import settings
from app.core.logging import get_logger
from app.services.translation_service import translation_service

logger = get_logger(__name__)


class HybridRetriever:
    """Coordinates dual-query hybrid search, fusion, and reranking."""

    _bm25: Optional[BM25Retriever] = None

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
                indexed_records.append({
                    "id": ids[i] if i < len(ids) else f"chunk_{i}",
                    "text": docs[i],
                    "book": meta.get("book", "Kannada Agriculture Handbook"),
                    "page": meta.get("page", 1),
                    "crop_tags": meta.get("crop_tags", "general"),
                    "topic": meta.get("topic", "general_agronomy"),
                })

            bm25.index_documents(indexed_records)
            cls._bm25 = bm25
            logger.info(f"BM25 index successfully built with {len(indexed_records)} chunks.")
            return len(indexed_records)
        except Exception as exc:
            logger.warning(f"Failed to sync BM25 index: {exc}")
            cls._bm25 = bm25
            return 0

    @classmethod
    async def expand_queries(cls, query: str, language: str) -> List[str]:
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
    def _get_doc_id(doc: Dict[str, Any]) -> str:
        """Unified document ID extraction — consistent across dense & BM25 channels."""
        return doc.get("chunk_id") or doc.get("id") or doc.get("text", "")[:80]

    @classmethod
    def _reciprocal_rank_fusion(
        cls,
        dense_results: List[Dict[str, Any]],
        bm25_results: List[Dict[str, Any]],
        rrf_k: int = 60,
    ) -> List[Dict[str, Any]]:
        """
        Merges dense and sparse result lists using Reciprocal Rank Fusion (RRF).
        Score(d) = sum(1 / (k + rank)) across ranking channels.
        Uses unified _get_doc_id to prevent the same document appearing twice
        under different keys (chunk_id vs id).
        """
        fused_scores: Dict[str, float] = {}
        doc_store: Dict[str, Dict[str, Any]] = {}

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

    @classmethod
    async def retrieve(
        cls,
        query: str,
        language: str = "kn",
        top_k: int = 5,
    ) -> Tuple[List[Dict[str, Any]], float, bool]:
        """
        Executes full Phase 1 Hybrid Retrieval:
        1. Expand queries (Kannada + English)
        2. Query Dense ChromaDB (top 20)
        3. Query Sparse BM25 (top 20)
        4. Fuse candidates via RRF (top 20)
        5. Rerank using BAAI/bge-reranker-v2-m3 (top 4-5)
        6. Evaluate confidence gate against settings.rerank_confidence_threshold

        Returns:
            Tuple of:
            - reranked_chunks (List[Dict])
            - top_confidence (float)
            - is_confident (bool)
        """
        search_queries = await cls.expand_queries(query, language)
        dense_candidates: List[Dict[str, Any]] = []
        bm25_candidates: List[Dict[str, Any]] = []

        pool_size = max(settings.top_k_retrieval, 20)
        retriever = ChromaRetriever.get_instance()
        bm25 = cls.get_bm25()

        # Gather dense & sparse results for all expanded queries
        for q in search_queries:
            # Dense retrieval
            try:
                dense_hits = retriever.search(query=q, n_results=pool_size)
                dense_candidates.extend(dense_hits)
            except Exception as d_err:
                logger.error(f"Dense search error for '{q[:30]}': {d_err}")

            # BM25 retrieval
            try:
                bm25_hits = bm25.search(query=q, top_k=pool_size)
                bm25_candidates.extend(bm25_hits)
            except Exception as b_err:
                logger.error(f"BM25 search error for '{q[:30]}': {b_err}")

        # Deduplicate candidates within each channel
        unique_dense = []
        seen_dense = set()
        for d in dense_candidates:
            key = (d.get("book"), d.get("page"), d.get("text", "")[:60])
            if key not in seen_dense:
                seen_dense.add(key)
                unique_dense.append(d)

        unique_bm25 = []
        seen_bm25 = set()
        for b in bm25_candidates:
            key = (b.get("book"), b.get("page"), b.get("text", "")[:60])
            if key not in seen_bm25:
                seen_bm25.add(key)
                unique_bm25.append(b)

        # Merge using Reciprocal Rank Fusion (take top 20 for cross-encoder reranking)
        fused = cls._reciprocal_rank_fusion(unique_dense, unique_bm25, rrf_k=60)
        top_candidates = fused[:pool_size]

        if not top_candidates:
            return [], 0.0, False

        # Cross-Encoder Reranking
        reranked = RerankerService.rerank(
            query=query,
            candidates=top_candidates,
            top_k=top_k,
            expanded_queries=search_queries,
        )

        top_confidence = reranked[0].get("rerank_score", 0.0) if reranked else 0.0
        is_confident = top_confidence >= settings.rerank_confidence_threshold

        return reranked, top_confidence, is_confident
