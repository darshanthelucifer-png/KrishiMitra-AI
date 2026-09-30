"""
Crop Disease Vision API route for AgriSaarthi AI.

Learning Focus (Python Concepts):
- Multipart File Upload Handling (FastAPI UploadFile): Efficiently streaming uploaded
  leaf image bytes into memory without saving temporary files to disk.
- MIME-Type Validation: Rejecting malicious or unreadable file uploads early (HTTP 400).
"""

from fastapi import APIRouter, UploadFile, File, Query, HTTPException, Request, status
from app.core.rate_limit import limiter
from app.schemas.disease import DiseaseDetectionResponse
from app.services.disease_service import DiseaseService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/disease", tags=["disease"])

from app.core.validation import validate_image_upload


@router.post(
    "",
    response_model=DiseaseDetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze crop leaf photo for disease detection",
    description="Accepts a leaf image upload, classifies condition using vision inference, and returns grounded treatments with book citations."
)
@limiter.limit("20/minute")
async def detect_disease(
    request: Request,
    file: UploadFile = File(..., description="Crop leaf photo (JPEG, PNG, WEBP)"),
    language: str = Query(default="kn", description="Preferred response language: kn, hi, te, en")
) -> DiseaseDetectionResponse:
    """Classifies plant leaf photo and provides grounded university remedies (rate limited: 20/min)."""
    try:
        image_bytes = await file.read()
        validate_image_upload(image_bytes, file.content_type)

        return await DiseaseService.analyze_leaf(
            image_bytes=image_bytes,
            filename=file.filename or "leaf.jpg",
            language=language
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error analyzing disease leaf photo: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during disease diagnosis: {str(exc)}"
        )
