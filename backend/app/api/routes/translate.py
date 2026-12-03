"""
========================================================================================
AGRISAARTHI AI - TRANSLATION ROUTES (PHASE 10)
========================================================================================
Learning Focus (Python & FastAPI Concepts):
1. Input Validation with Pydantic: Ensures invalid language codes, empty strings,
   or payload sizes exceeding limits are rejected with 422 before reaching service logic.
2. Async/Await Non-Blocking Controllers: Translation service calls (both local and remote)
   operate asynchronously without blocking the event loop.
3. Batch Processing: Enables UI dashboards to translate multiple UI strings in a single
   network round-trip, minimizing mobile data overhead for rural farmers.
========================================================================================
"""

from fastapi import APIRouter, Request, status

from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.schemas.translation import (
    BatchTranslationRequest,
    BatchTranslationResponse,
    SupportedLanguagesResponse,
    TranslationRequest,
    TranslationResponse,
)
from app.services.translation_service import translation_service

logger = get_logger(__name__)

router = APIRouter(prefix="/translate", tags=["translate"])


@router.post(
    "",
    response_model=TranslationResponse,
    status_code=status.HTTP_200_OK,
    summary="Translate text across Indian languages",
    description="Translates agricultural text between Kannada, Hindi, Telugu, and English with auto script detection and offline dictionary fallback.",
)
@limiter.limit("60/minute")
async def translate_text(request: Request, payload: TranslationRequest) -> TranslationResponse:
    """Translates single text string with script detection and domain fallback."""
    logger.info(
        f"Translation requested from {payload.source_language} -> {payload.target_language} "
        f"for text length={len(payload.text)}"
    )
    return await translation_service.translate(
        text=payload.text,
        target_language=payload.target_language,
        source_language=payload.source_language,
        domain=payload.domain or "agriculture",
    )


@router.post(
    "/batch",
    response_model=BatchTranslationResponse,
    status_code=status.HTTP_200_OK,
    summary="Batch translate multiple strings",
    description="Translates up to 50 text items in a single request for UI components or tabular content.",
)
@limiter.limit("30/minute")
async def translate_batch(request: Request, payload: BatchTranslationRequest) -> BatchTranslationResponse:
    """Translates a batch list of strings."""
    logger.info(f"Batch translation requested for {len(payload.texts)} items -> {payload.target_language}")
    return await translation_service.translate_batch(
        texts=payload.texts,
        target_language=payload.target_language,
        source_language=payload.source_language,
    )


@router.get(
    "/languages",
    response_model=SupportedLanguagesResponse,
    status_code=status.HTTP_200_OK,
    summary="List supported translation languages",
    description="Returns available language codes, names, native script titles, and NLLB codes.",
)
def get_languages() -> SupportedLanguagesResponse:
    """Returns metadata for all supported languages."""
    return translation_service.get_supported_languages()
