"""
BM25 (Best Matching 25) Sparse Keyword Retriever for AgriSaarthi AI.
Provides lexical matching for agricultural terminology, chemical names,
crop varieties (e.g. GPU-28, SRI, Koleroga), and exact Kannada phrases.
"""

import math
import re
from typing import Any, Dict, List, Optional


class BM25Retriever:
    """
    In-memory BM25Okapi search engine designed for multilingual
    (Kannada, English, Hindi) agricultural knowledge chunks.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.documents: List[Dict[str, Any]] = []
        self.doc_lengths: List[int] = []
        self.avg_doc_len: float = 0.0
        self.doc_freqs: Dict[str, int] = {}
        self.total_docs: int = 0
        self.term_freqs: List[Dict[str, int]] = []

    @staticmethod
    def tokenize(text: str) -> List[str]:
        """
        Tokenizes text into words and sub-words:
        - Normalizes Unicode
        - Strips punctuation while keeping Kannada compound characters
        - Splits on whitespace, dashes, slashes, and periods
        """
        if not text:
            return []
        # Lowercase Latin and clean punctuation
        cleaned = text.lower()
        cleaned = re.sub(r"[^\w\s\u0C80-\u0CFF]", " ", cleaned)
        tokens = [tok for tok in cleaned.split() if len(tok) > 1]
        return tokens

    def index_documents(self, docs: List[Dict[str, Any]]) -> None:
        """
        Indexes a list of document dicts: [{"id": ..., "text": ..., "book": ..., "page": ...}]
        """
        self.documents = docs
        self.total_docs = len(docs)
        self.doc_lengths = []
        self.doc_freqs = {}
        self.term_freqs = []

        total_length = 0

        for doc in docs:
            tokens = self.tokenize(doc.get("text", ""))
            doc_len = len(tokens)
            self.doc_lengths.append(doc_len)
            total_length += doc_len

            tf: Dict[str, int] = {}
            for token in tokens:
                tf[token] = tf.get(token, 0) + 1
            self.term_freqs.append(tf)

            for token in tf.keys():
                self.doc_freqs[token] = self.doc_freqs.get(token, 0) + 1

        self.avg_doc_len = (total_length / self.total_docs) if self.total_docs > 0 else 1.0

    def _idf(self, term: str) -> float:
        """Calculates smoothed Inverse Document Frequency."""
        df = self.doc_freqs.get(term, 0)
        return math.log(1.0 + (self.total_docs - df + 0.5) / (df + 0.5))

    def search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """
        Scores all indexed documents against query using BM25Okapi.
        Returns top_k matches sorted by score descending.
        """
        if not self.documents:
            return []

        query_tokens = self.tokenize(query)
        if not query_tokens:
            return []

        scores: List[float] = [0.0] * self.total_docs

        for token in query_tokens:
            if token not in self.doc_freqs:
                continue
            idf = self._idf(token)

            for i in range(self.total_docs):
                tf = self.term_freqs[i].get(token, 0)
                if tf == 0:
                    continue
                doc_len = self.doc_lengths[i]
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_len))
                scores[i] += idf * (numerator / denominator)

        # Rank documents
        ranked_indices = sorted(
            [i for i in range(self.total_docs) if scores[i] > 0.0],
            key=lambda idx: scores[idx],
            reverse=True,
        )

        results = []
        for idx in ranked_indices[:top_k]:
            doc = dict(self.documents[idx])
            doc["bm25_score"] = round(scores[idx], 4)
            results.append(doc)

        return results
