"""Tiny on-disk vector store for local mode, with the part of the ChromaDB collection interface that
ChromaRetriever uses. A few books mean a few thousand chunks at most, so exact cosine search over a
numpy array is instant and needs no database server or native database libraries.
"""

import json
from pathlib import Path
from typing import Any


class LocalCollection:
    def __init__(self, path: Path, metadata: dict[str, Any]):
        self.path = path
        if path.exists():
            data = json.loads(path.read_text("utf-8"))
        else:
            data = {"metadata": metadata, "rows": {}}
        self.metadata: dict[str, Any] = data["metadata"]
        self._rows: dict[str, dict[str, Any]] = data["rows"]  # id -> {document, metadata, embedding}

    def count(self) -> int:
        return len(self._rows)

    def get(self, include: list[str] | None = None) -> dict[str, list]:
        return {
            "ids": list(self._rows),
            "documents": [r["document"] for r in self._rows.values()],
            "metadatas": [r["metadata"] for r in self._rows.values()],
        }

    def upsert(
        self,
        documents: list[str],
        embeddings: list,
        metadatas: list[dict],
        ids: list[str],
    ) -> None:
        for i, row_id in enumerate(ids):
            self._rows[row_id] = {
                "document": documents[i],
                "metadata": metadatas[i],
                "embedding": embeddings[i],
            }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"metadata": self.metadata, "rows": self._rows}, ensure_ascii=False),
            "utf-8",
        )
        tmp.replace(self.path)

    def query(
        self, query_embeddings: list, n_results: int, include: list[str] | None = None
    ) -> dict[str, list]:
        import numpy as np

        ids = list(self._rows)
        matrix = np.array([self._rows[i]["embedding"] for i in ids], dtype="float32")
        query = np.array(query_embeddings[0], dtype="float32")
        norms = np.linalg.norm(matrix, axis=1) * np.linalg.norm(query)
        similarity = matrix @ query / np.where(norms == 0, 1.0, norms)
        top = np.argsort(-similarity)[:n_results]
        picked = [ids[i] for i in top]
        return {
            "ids": [picked],
            "documents": [[self._rows[i]["document"] for i in picked]],
            "metadatas": [[self._rows[i]["metadata"] for i in picked]],
            "distances": [[float(1.0 - similarity[i]) for i in top]],
        }
