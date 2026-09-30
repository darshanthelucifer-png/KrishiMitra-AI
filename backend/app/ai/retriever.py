"""
ChromaDB Vector Store and Document Retrieval wrapper for AgriSaarthi AI RAG pipeline.

Learning Focus (Python Concepts):
- Singleton Pattern: Managing a single shared ChromaDB PersistentClient instance.
- Decoupled Storage: Designed with swappable configuration so it can migrate from local ChromaDB
  to PostgreSQL pgvector in future phases without altering API callers.
"""

from pathlib import Path
from typing import Any

from app.ai.embeddings import EmbeddingService
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Base path for local ChromaDB persistence
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
DEFAULT_CHROMA_PERSIST_DIR = BASE_DIR / "data" / "chroma_db"
COLLECTION_NAME = "kannada_agriculture_books"


def get_chroma_persist_dir() -> Path:
    """Resolves Chroma persistence directory respecting environment and container mounts."""
    if settings.chroma_persist_dir:
        return Path(settings.chroma_persist_dir)
    if DEFAULT_CHROMA_PERSIST_DIR.exists():
        return DEFAULT_CHROMA_PERSIST_DIR
    container_dir = Path("/app/data/chroma_db")
    if container_dir.exists():
        return container_dir
    return DEFAULT_CHROMA_PERSIST_DIR


class ChromaRetriever:
    """Wrapper around ChromaDB for embedding storage and similarity search."""

    _client: Any = None
    _collection: Any = None

    @classmethod
    def get_client(cls) -> Any:
        """
        Initializes and returns the ChromaDB client.

        - If ``settings.chroma_host`` is set (Docker / production), connects to the
          standalone ChromaDB HTTP server (``HttpClient``).
        - Otherwise falls back to an embedded ``PersistentClient`` for local dev.
        """
        if cls._client is None:
            import chromadb

            if settings.chroma_host:
                logger.info(
                    f"Connecting to ChromaDB HTTP server at "
                    f"{settings.chroma_host}:{settings.chroma_port}"
                )
                cls._client = chromadb.HttpClient(
                    host=settings.chroma_host,
                    port=settings.chroma_port,
                )
            else:
                persist_dir = get_chroma_persist_dir()
                persist_dir.mkdir(parents=True, exist_ok=True)
                logger.info(f"Connecting to ChromaDB PersistentClient at {persist_dir}")
                cls._client = chromadb.PersistentClient(path=str(persist_dir))
        return cls._client

    @classmethod
    def get_collection(cls) -> Any:
        """Gets or creates the agricultural books collection with embedding function."""
        if cls._collection is None:
            client = cls.get_client()
            embedding_fn = EmbeddingService.get_embedding_function()
            cls._collection = client.get_or_create_collection(
                name=COLLECTION_NAME,
                embedding_function=embedding_fn,
                metadata={"hnsw:space": "cosine", "description": "20 Kannada Agriculture Reference Books"},
            )
        return cls._collection

    @classmethod
    def reset_collection(cls) -> None:
        """Deletes and recreates the collection to wipe old or corrupted chunks."""
        client = cls.get_client()
        try:
            client.delete_collection(name=COLLECTION_NAME)
            logger.info(f"Deleted old ChromaDB collection '{COLLECTION_NAME}'")
        except Exception:
            pass
        cls._collection = None
        cls.get_collection()

    @classmethod
    def add_documents(
        cls,
        documents: list[str],
        metadatas: list[dict[str, Any]],
        ids: list[str],
    ) -> int:
        """
        Adds or updates text chunks, their metadata (book, page), and unique IDs in the vector store.
        """
        if not documents:
            return 0

        collection = cls.get_collection()
        collection.upsert(
            documents=documents,
            metadatas=metadatas,
            ids=ids,
        )
        logger.info(f"Successfully upserted {len(documents)} chunks to ChromaDB.")
        return len(documents)

    @classmethod
    def similarity_search(
        cls,
        query: str,
        top_k: int = 4,
    ) -> list[dict[str, Any]]:
        """
        Performs vector similarity search against the indexed Kannada books.
        Returns list of top matches with chunk text, book name, page number, and similarity distance.
        """
        try:
            collection = cls.get_collection()
            count = collection.count()
            if count == 0:
                logger.warning("ChromaDB collection is currently empty.")
                return []

            k = min(top_k, count)
            results = collection.query(
                query_texts=[query],
                n_results=k,
                include=["documents", "metadatas", "distances"],
            )

            matches: list[dict[str, Any]] = []
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            distances = results.get("distances", [[]])[0]

            for i in range(len(docs)):
                meta = metas[i] if i < len(metas) else {}
                matches.append(
                    {
                        "text": docs[i],
                        "book": meta.get("book", "Kannada Agriculture Handbook"),
                        "page": meta.get("page", 1),
                        "file_name": meta.get("file_name", ""),
                        "score": round(1.0 - distances[i], 3) if i < len(distances) else 1.0,
                    }
                )

            return matches
        except Exception as exc:
            logger.error(f"Error during similarity search: {exc}")
            return []

    @classmethod
    def search(cls, query: str, n_results: int = 3) -> list[dict[str, Any]]:
        """Alias for similarity_search."""
        return cls.similarity_search(query=query, top_k=n_results)

    @classmethod
    def get_instance(cls) -> "type[ChromaRetriever]":
        """Singleton accessor returning class object."""
        return cls

    @classmethod
    def count(cls) -> int:
        """Returns total number of chunks currently indexed."""
        try:
            return cls.get_collection().count()
        except Exception:
            return 0
