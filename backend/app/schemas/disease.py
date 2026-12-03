"""Leaf-photo diagnosis response. Every number shown to the farmer comes from a model output."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.chat import Citation


class ImageQualityResult(BaseModel):
    """Pre-check of the photo (blur, light, leaf present) before any model is called."""

    is_valid: bool
    issue: str | None = Field(
        default=None, description="'blurry', 'too_dark', 'overexposed', 'no_leaf_detected', 'too_small'"
    )
    guidance: str | None = Field(
        default=None, description="How to retake the photo, in the farmer's language"
    )


class CandidateDiagnosis(BaseModel):
    """One of the classifier's top-3 labels, with the model's own score."""

    label: str = Field(..., description="Raw classifier label")
    crop: str | None = None
    disease_name: str
    likelihood: float = Field(
        ..., ge=0.0, le=1.0, description="Classifier score, not a calibrated probability"
    )


class DiseaseDetectionResponse(BaseModel):
    status: Literal["retake_photo", "uncertain", "healthy", "diagnosed"]
    crop: str | None = None
    disease_name: str | None = None
    confidence: float = Field(0.0, ge=0.0, le=1.0, description="Top classifier score")
    top_causes: list[CandidateDiagnosis] = Field(default_factory=list)
    symptoms: str | None = Field(default=None, description="What the vision-language model sees (English)")
    advice: str | None = Field(default=None, description="Grounded answer from the books, or None")
    citations: list[Citation] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    when_to_consult_expert: str = ""
    image_quality: ImageQualityResult | None = None
    language: str
    disclaimer: str
    model_used: str = ""
