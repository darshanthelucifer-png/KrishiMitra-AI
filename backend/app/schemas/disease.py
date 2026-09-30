"""
Pydantic schemas for AgriSaarthi AI plant disease vision detection & RAG advisory.
Phase 3: Reliable, Honest Leaf Disease Detection with Image Quality Gating,
Vision-Language Symptoms, Top-3 Ensemble Diagnostics, and Safety Protocols.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ImageQualityResult(BaseModel):
    """Result of image pre-validation (blur, lighting, leaf presence)."""
    is_valid: bool = Field(..., description="Whether image meets diagnostic quality standards")
    issue: Optional[str] = Field(default=None, description="Quality issue: 'blurry', 'too_dark', 'overexposed', 'no_leaf_detected', 'too_small'")
    guidance: Optional[str] = Field(default=None, description="Actionable photo-taking guidance in the farmer's language")


class VisualSymptoms(BaseModel):
    """Structured visual symptoms extracted by Vision-Language Model (VLM)."""
    crop_guess: str = Field(default="Field Crop", description="Visual crop estimate")
    spot_shape: str = Field(default="irregular", description="Shape of lesions (concentric, circular, angular, spindle)")
    spot_color: str = Field(default="brown", description="Color of spots (brown with yellow halo, black, ash center)")
    location_on_leaf: str = Field(default="leaf surface", description="Location (margins, veins, tips, base, scattered)")
    yellowing_pattern: str = Field(default="none", description="Chlorosis pattern (interveinal, marginal, diffuse)")
    mould_or_fungal_growth: str = Field(default="none", description="Fungal growth (white powdery, velvety olive, none)")
    insects_or_pests: str = Field(default="none visible", description="Visible pests (aphids, whitefly, mites, none)")
    summary: str = Field(default="", description="Natural language visual summary")


class CandidateDiagnosis(BaseModel):
    """One of the top-3 candidate disease diagnoses from the ensemble."""
    disease_name: str = Field(..., description="Standard pathology name")
    localized_name: str = Field(..., description="Name in the requested regional language")
    crop: str = Field(..., description="Host crop name")
    likelihood: float = Field(..., ge=0.0, le=1.0, description="Calibrated likelihood probability (0.0 to 1.0)")
    severity: str = Field(default="moderate", description="Estimated severity: 'low', 'moderate', 'severe'")
    what_to_check: str = Field(..., description="Physical verification cues for the farmer to confirm/rule out this cause")


class TreatmentStep(BaseModel):
    """Specific step for treating or curing the identified crop disease."""
    step_number: int = Field(..., description="Sequential step index")
    title: str = Field(..., description="Treatment title")
    description: str = Field(..., description="Detailed practical instruction or dosage")
    category: str = Field(..., description="Category: 'organic', 'chemical', 'cultural_prevention'")
    safety_notes: Optional[str] = Field(default=None, description="Handling and environmental safety instructions")


class DiseaseCitation(BaseModel):
    """Grounded reference from indexed Kannada agriculture books or accredited university sites."""
    book: str = Field(..., description="Title of source agriculture handbook or extension portal")
    page: int = Field(default=1, description="Page number of cited treatment")
    excerpt: str = Field(..., description="Extracted guidance snippet")
    url: Optional[str] = Field(default=None, description="Accredited reference URL if retrieved from extension site")


class DiseaseDetectionResponse(BaseModel):
    """Complete diagnostic report returned to the farmer."""
    crop: str = Field(..., description="Identified host crop (e.g. 'Ragi', 'Paddy', 'Tomato')")
    disease_name: str = Field(..., description="Primary identified disease or condition name")
    is_healthy: bool = Field(..., description="True if no pathology or lesions detected")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall calibrated diagnostic confidence (never shown as 100% certain)")
    severity: str = Field(..., description="Estimated severity: 'low', 'moderate', 'severe', 'none'")
    symptoms: List[str] = Field(default_factory=list, description="Key visual leaf symptoms observed")
    visual_symptoms: Optional[VisualSymptoms] = Field(default=None, description="Detailed structured VLM observations")
    top_causes: List[CandidateDiagnosis] = Field(default_factory=list, description="Top 3 possible causes with likelihoods and physical checks")
    what_to_check_to_confirm: List[str] = Field(default_factory=list, description="Distinguishing physical cues to confirm the diagnosis")
    treatments: List[TreatmentStep] = Field(default_factory=list, description="Organic, chemical, and cultural treatment protocol")
    when_to_consult_expert: str = Field(default="", description="Specific threshold to consult local Krishi Vigyan Kendra (KVK)")
    follow_up_questions: List[str] = Field(default_factory=list, description="Follow-up field questions if confidence is low")
    citations: List[DiseaseCitation] = Field(default_factory=list, description="Grounded university literature and extension citations")
    recommended_products: List[dict] = Field(default_factory=list, description="Verified commercial and organic products with direct store purchase links")
    image_quality: Optional[ImageQualityResult] = Field(default=None, description="Image quality validation result")
    language: str = Field(..., description="Response language code")
    disclaimer: str = Field(
        default="ಗಮನಿಸಿ: ಈ ರೋಗ ನಿರ್ಣಯವು ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ ಆಧಾರಿತ ಅಂದಾಜು ಸಲಹೆಯಾಗಿದೆ. ರಾಸಾಯನಿಕ ಸಿಂಪಡಣೆಗೆ ಮುನ್ನ ಎಲೆಯ ಲಕ್ಷಣಗಳನ್ನು ಪರೀಕ್ಷಿಸಿ ಅಥವಾ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾಧಿಕಾರಿಗಳನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        description="Mandatory advisory disclaimer (never presented as certain)"
    )
