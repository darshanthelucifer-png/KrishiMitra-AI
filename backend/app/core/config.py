import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings loaded from environment variables."""

    app_name: str = "AgriSaarthi AI"
    api_prefix: str = "/api/v1"
    environment: str = Field(
        default="development",
        description="Runtime environment ('development', 'staging', 'production', 'testing')",
    )
    enforce_https: bool = Field(
        default=False, description="Enforce strict HTTPS redirection and HSTS in production"
    )
    database_url: str = Field(default="postgresql+psycopg2://postgres:postgres@localhost:5432/agri_saarthi")
    jwt_secret: str = Field(default="", description="32+ byte secret; required in production")
    jwt_access_expiry_minutes: int = Field(
        default=30, description="Short-lived JWT access token lifespan (30-60 min)"
    )
    jwt_refresh_expiry_days: int = Field(default=7, description="JWT refresh token lifespan (7 days)")
    app_client_key: str = Field(
        default="agrisaarthi-app-v1-client",
        description="Lightweight shared mobile app identity key (bot mitigation obfuscation)",
    )
    app_client_key_enforce: bool = Field(
        default=False, description="Enforce app client key header check on protected API endpoints"
    )
    hf_token: str = Field(default="")
    hf_model: str = Field(
        default="meta-llama/Llama-3.1-8B-Instruct", description="Hugging Face chat model ID"
    )
    hf_chat_url: str = Field(default="https://router.huggingface.co/v1/chat/completions")
    hf_inference_base_url: str = Field(default="https://router.huggingface.co/hf-inference/models")

    inference_mode: str = Field(
        default="hf", description="'hf' = Hugging Face API; 'local' = run the models on this computer"
    )
    model_dir: str = Field(default="", description="Local model cache (default: backend/model_cache)")
    # ONNX copies run by onnxruntime in local mode (int8 where available).
    local_embedding_repo: str = Field(default="Xenova/bge-m3")
    local_reranker_repo: str = Field(default="onnx-community/bge-reranker-v2-m3-ONNX")
    local_tts_repo: str = Field(default="willwade/mms-tts-multilingual-models-onnx")
    local_stt_model: str = Field(default="onnx-community/whisper-small", description="Local speech-to-text")
    local_classifier_repo: str = Field(
        default="onnx-community/mobilenet_v2_1.0_224-plant-disease-identification-ONNX"
    )

    db_provider: str = Field(default="postgresql", description="Swappable DB provider flag")
    vector_provider: str = Field(default="chromadb", description="Swappable vector store provider flag")
    chroma_persist_dir: str = Field(
        default="", description="Optional explicit directory path for ChromaDB persistence"
    )
    chroma_host: str = Field(default="", description="ChromaDB HTTP host (empty = use embedded local mode)")
    chroma_port: int = Field(default=8000, description="ChromaDB HTTP port when using client-server mode")

    debug_rag: bool = Field(
        default=False,
        description="Flag to return retrieved chunks and similarity/distance scores in ChatResponse",
    )

    # Phase 1: Swappable AI Models & RAG Parameters
    embedding_model: str = Field(default="BAAI/bge-m3", description="Multilingual embedding model ID")
    heavy_rain_alert_mm: float = Field(
        default=20.0, description="Tomorrow's forecast rain (mm) at or above which the farmer is notified"
    )
    rain_alert_probability: int = Field(
        default=60, description="Tomorrow's rain probability (%) at or above which the farmer is notified"
    )
    embedding_dim: int = Field(default=1024, description="Vector size of embedding_model (bge-m3 = 1024)")
    reranker_model: str = Field(
        default="BAAI/bge-reranker-v2-m3", description="Cross-encoder reranker model ID"
    )
    translation_model: str = Field(
        default="ai4bharat/indictrans2-indic-en-1B", description="Primary Indic translation model ID"
    )
    translation_fallback_model: str = Field(
        default="facebook/nllb-200-distilled-600M", description="Fallback Indic translation model ID"
    )
    rag_temperature: float = Field(
        default=0.2, ge=0.0, le=1.0, description="Temperature for grounded RAG generation (0.1 - 0.3)"
    )
    rerank_confidence_threshold: float = Field(
        default=0.40,
        ge=0.0,
        le=1.0,
        description="Confidence threshold below which AI replies 'I am not sure'",
    )
    top_k_retrieval: int = Field(
        default=20, ge=5, le=50, description="Candidate pool size from dense + BM25 retrieval"
    )
    top_k_rerank: int = Field(
        default=5, ge=1, le=10, description="Top chunks retained after cross-encoder reranking"
    )

    # Phase 2: Kannada Voice In, Emotional Voice Out Parameters
    stt_model: str = Field(
        default="ai4bharat/indic-conformer-600m-multilingual",
        description="Primary Indic speech-to-text model ID",
    )
    stt_fallback_model: str = Field(default="openai/whisper-large-v3", description="Fallback STT model ID")
    stt_space_url: str = Field(
        default="", description="Optional Hugging Face Space ID/URL for Indic Conformer STT"
    )
    tts_model: str = Field(
        default="ai4bharat/indic-parler-tts", description="Primary emotional Indic TTS model ID"
    )
    tts_fallback_model: str = Field(default="facebook/mms-tts-kan", description="Fallback Indic TTS model ID")
    tts_space_url: str = Field(
        default="", description="Optional Hugging Face Space ID/URL for Indic Parler TTS"
    )
    audio_cache_dir: str = Field(
        default="data/audio_cache", description="Directory to cache synthesized speech audio"
    )
    max_spoken_words: int = Field(
        default=110, description="Max words spoken aloud (long enough to include the control measures)"
    )
    enable_asr_spell_check: bool = Field(default=True, description="Enable post-ASR spelling normalization")

    # Phase 3: Reliable Leaf Disease Detection Ensemble Parameters
    vlm_model: str = Field(
        default="Qwen/Qwen2.5-VL-7B-Instruct",
        description="Vision-language model ID for structured symptom extraction",
    )
    vision_classifier_model: str = Field(
        default="linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification",
        description="Plant disease classifier model ID",
    )
    disease_min_confidence: float = Field(
        default=0.60,
        ge=0.0,
        le=1.0,
        description="Confidence threshold below which follow-up questions are asked",
    )

    # Phase 4: Land Photo to Farm Plan (Blueprint) Parameters
    flux_model: str = Field(
        default="black-forest-labs/FLUX.1-schnell", description="Decorative farm illustration model ID"
    )
    soilgrids_api_url: str = Field(
        default="https://rest.isric.org/soilgrids/v2.0/properties/query",
        description="ISRIC SoilGrids REST API base URL",
    )

    # Capacitor Android serves the app from https://localhost; add the web origin when one is deployed.
    cors_origins: str = Field(default="https://localhost,capacitor://localhost")
    dev_cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")
    max_request_bytes: int = Field(default=26 * 1024 * 1024, description="Hard cap on request body size")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def is_local(self) -> bool:
        return self.inference_mode.lower() == "local"

    @property
    def model_cache_path(self) -> Path:
        return Path(self.model_dir) if self.model_dir else Path(__file__).resolve().parents[2] / "model_cache"

    @property
    def stt_models(self) -> tuple[str, ...]:
        return (self.local_stt_model,) if self.is_local else (self.stt_model, self.stt_fallback_model)

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        """Explicit origins only (never '*'); dev origins are added outside production."""
        raw = self.cors_origins if self.is_production else f"{self.cors_origins},{self.dev_cors_origins}"
        return [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]


@lru_cache
def get_settings() -> Settings:
    """Cached settings. Refuses to start in production without a strong JWT secret."""
    s = Settings()
    if len(s.jwt_secret) < 32:
        if s.is_production:
            raise RuntimeError("JWT_SECRET must be set (32+ chars) in production.")
        # Dev/test only: an ephemeral random secret (tokens die on restart).
        s.jwt_secret = secrets.token_urlsafe(48)
    return s


settings = get_settings()
