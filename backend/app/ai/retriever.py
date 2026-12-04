"""ChromaDB vector store. Vectors are always computed by app.ai.embeddings (bge-m3) and passed in
explicitly, so the store can never mix vectors from two different models."""

from pathlib import Path
from typing import Any

from app.ai.local_store import LocalCollection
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


def get_local_index_path() -> Path:
    return get_chroma_persist_dir().parent / "local_index" / f"{COLLECTION_NAME}.json"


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
                    f"Connecting to ChromaDB HTTP server at " f"{settings.chroma_host}:{settings.chroma_port}"
                )
                cls._client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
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
            metadata = {
                "hnsw:space": "cosine",
                "embedding_model": settings.embedding_model,
                "embedding_dim": settings.embedding_dim,
            }
            if settings.is_local:
                collection = LocalCollection(get_local_index_path(), metadata)
            else:
                collection = cls.get_client().get_or_create_collection(
                    name=COLLECTION_NAME, embedding_function=None, metadata=metadata
                )
            meta = collection.metadata or {}
            if meta.get("embedding_model") != settings.embedding_model or (
                meta.get("embedding_dim") != settings.embedding_dim
            ):
                raise RuntimeError(
                    f"Collection was built with {meta.get('embedding_model')}/{meta.get('embedding_dim')}, "
                    f"config says {settings.embedding_model}/{settings.embedding_dim}. Re-run ingest_books.py."
                )
            cls._collection = collection
        return cls._collection

    @classmethod
    def reset_collection(cls) -> None:
        """Deletes and recreates the collection to wipe old or corrupted chunks."""
        if settings.is_local:
            get_local_index_path().unlink(missing_ok=True)
            cls._collection = None
            cls.get_collection()
            return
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
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        ids: list[str],
    ) -> int:
        """Upserts chunks with their precomputed bge-m3 vectors."""
        if not documents:
            return 0
        if any(len(v) != settings.embedding_dim for v in embeddings):
            raise ValueError(f"All embeddings must have dim {settings.embedding_dim}")
        cls.get_collection().upsert(documents=documents, embeddings=embeddings, metadatas=metadatas, ids=ids)
        return len(documents)

    @classmethod
    def search_by_vector(cls, vector: list[float], top_k: int = 20) -> list[dict[str, Any]]:
        """Nearest chunks to a query vector, with book/page metadata and cosine similarity."""
        try:
            collection = cls.get_collection()
            count = collection.count()
            if count == 0:
                logger.warning("ChromaDB collection is empty.")
                return []
            results = collection.query(
                query_embeddings=[vector],
                n_results=min(top_k, count),
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            logger.error(f"Vector search failed: {exc}")
            return []

        ids = results.get("ids", [[]])[0]
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        return [
            {
                "id": ids[i],
                "text": docs[i],
                "book": (metas[i] or {}).get("book", ""),
                "page": (metas[i] or {}).get("page", 1),
                "file_name": (metas[i] or {}).get("file_name", ""),
                "score": round(1.0 - distances[i], 3),
            }
            for i in range(len(docs))
        ]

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
