"""
Multilingual Embedding Service for AgriSaarthi AI (Phase 1: Accurate RAG).
Supports BAAI/bge-m3 with ChromaDB compatibility, sentence-transformers,
and robust zero-latency fallbacks for uninterrupted operations.
"""

from typing import Any, List, Optional, Union
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class MultilingualEmbeddingFunction:
    """
    ChromaDB-compatible EmbeddingFunction supporting BAAI/bge-m3
    and other multilingual SentenceTransformer models.
    """

    def supported_spaces(self) -> List[str]:
        return ["cosine", "l2", "ip"]

    def is_legacy(self) -> bool:
        return False

    def name(self) -> str:
        return "bge_m3_multilingual"

    def embed_query(self, input: Any) -> List[float]:
        """ChromaDB query embedding method."""
        if self._chroma_default is not None and hasattr(self._chroma_default, "embed_query"):
            return self._chroma_default.embed_query(str(input))
        res = self.__call__([str(input)])
        vec = res[0] if res else [0.0] * 384
        if hasattr(vec, "tolist"):
            return vec.tolist()
        return [float(x) for x in vec]

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.embedding_model
        self._model = None
        self._chroma_default = None
        self._init_model()

    def _init_model(self) -> None:
        """Initializes SentenceTransformer if available locally, or falls back to Chroma ONNX."""
        try:
            from sentence_transformers import SentenceTransformer
            token = settings.hf_token.strip() if settings.hf_token else None
            self._model = SentenceTransformer(self.model_name, token=token, local_files_only=True)
            logger.info(f"Loaded local SentenceTransformer model: {self.model_name}")
            return
        except Exception:
            pass

        # Use ChromaDB's ONNX default embedding function (fast, local CPU)
        try:
            from chromadb.utils import embedding_functions
            self._chroma_default = embedding_functions.DefaultEmbeddingFunction()
            logger.info("Using local fast ONNX embedding function for vector operations.")
        except Exception as exc:
            logger.warning(f"Could not load ONNX embedding function: {exc}. Using fallback.")

    def _normalize_input(self, input_data: Any) -> List[str]:
        """Flattens and normalizes arbitrary inputs to List[str]."""
        if not input_data:
            return []
        if isinstance(input_data, str):
            return [input_data]
        if isinstance(input_data, list):
            result = []
            for item in input_data:
                if isinstance(item, list):
                    result.extend([str(x) for x in item if str(x).strip()])
                elif item is not None:
                    result.append(str(item))
            return result
        return [str(input_data)]

    def __call__(self, input: Any) -> List[List[float]]:
        """Encodes list of text strings into normalized dense embedding vectors."""
        texts = self._normalize_input(input)
        if not texts:
            return []

        if self._model is not None:
            try:
                embeddings = self._model.encode(
                    texts,
                    normalize_embeddings=True,
                    show_progress_bar=False,
                )
                return [emb.tolist() for emb in embeddings]
            except Exception as err:
                logger.error(f"Error during SentenceTransformer encoding: {err}")

        if self._chroma_default is not None:
            try:
                return self._chroma_default(texts)
            except Exception as c_err:
                logger.error(f"Error during Chroma ONNX encoding: {c_err}")

        # Deterministic 384-dimensional normalized hash embedding
        out: List[List[float]] = []
        for text in texts:
            vec = [0.0] * 384
            for i, char in enumerate(text[:384]):
                idx = (ord(char) * 17 + i * 31) % 384
                vec[idx] += 1.0
            norm = sum(v * v for v in vec) ** 0.5 or 1.0
            out.append([v / norm for v in vec])
        return out


class EmbeddingService:
    """Provides vector embeddings for agricultural texts and queries."""

    _embedding_function: Any = None

    @classmethod
    def get_embedding_function(cls) -> Any:
        """Initializes and caches the multilingual embedding function."""
        if cls._embedding_function is None:
            cls._embedding_function = MultilingualEmbeddingFunction(model_name=settings.embedding_model)
        return cls._embedding_function

    @classmethod
    def embed_query(cls, text: str) -> List[float]:
        """Generate embedding vector for a search query."""
        fn = cls.get_embedding_function()
        results = fn([text])
        return results[0]

    @classmethod
    def embed_documents(cls, texts: List[str]) -> List[List[float]]:
        """Generate embedding vectors for multiple document chunks."""
        fn = cls.get_embedding_function()
        return fn(texts)
