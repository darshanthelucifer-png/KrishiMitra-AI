"""
Crop Disease Vision API route for AgriSaarthi AI.

Learning Focus (Python Concepts):
- Multipart File Upload Handling (FastAPI UploadFile): Efficiently streaming uploaded
  leaf image bytes into memory without saving temporary files to disk.
- MIME-Type Validation: Rejecting malicious or unreadable file uploads early (HTTP 400).
"""

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile, status

from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.core.validation import MAX_IMAGE_SIZE_BYTES, read_upload, validate_image_upload
from app.schemas.disease import DiseaseDetectionResponse
from app.services.disease_service import DiagnosisUnavailableError, DiseaseService

logger = get_logger(__name__)

router = APIRouter(prefix="/disease", tags=["disease"])


@router.post(
    "",
    response_model=DiseaseDetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze crop leaf photo for disease detection",
)
@limiter.limit("20/minute")
async def detect_disease(
    request: Request,
    file: UploadFile = File(..., description="Crop leaf photo (JPEG, PNG, WEBP)"),
    language: str = Query(default="kn", description="Preferred response language: kn, hi, te, en"),
) -> DiseaseDetectionResponse:
    """Classifies plant leaf photo and provides grounded university remedies (rate limited: 20/min)."""
    try:
        image_bytes = await read_upload(file, MAX_IMAGE_SIZE_BYTES)
        validate_image_upload(image_bytes, file.content_type)

        return await DiseaseService.analyze_leaf(
            image_bytes=image_bytes, filename=file.filename or "leaf.jpg", language=language
        )
    except DiagnosisUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="diagnosis_unavailable") from exc
    except HTTPException:
        raise
    except Exception as exc:
        # Log the cause; never send internals to the client.
        logger.exception(f"Error analyzing leaf photo: {exc}")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Diagnosis failed.") from exc
