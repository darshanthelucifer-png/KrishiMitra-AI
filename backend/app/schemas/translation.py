from typing import List, Literal, Optional
from pydantic import BaseModel, Field


SupportedLanguage = Literal["kn", "hi", "te", "en", "auto"]
TargetLanguage = Literal["kn", "hi", "te", "en"]


class TranslationRequest(BaseModel):
    """Payload for translating text."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="The source text to translate (supports up to 5,000 characters).",
        examples=["What is the best fertilizer for Ragi in red soil?"],
    )
    source_language: str = Field(
        default="auto",
        description="Source language code ('kn', 'hi', 'te', 'en', or 'auto' for auto-detection).",
    )
    target_language: TargetLanguage = Field(
        ...,
        description="Target language code ('kn', 'hi', 'te', 'en').",
        examples=["kn"],
    )
    domain: Optional[str] = Field(
        default="agriculture",
        description="Domain context for terminology disambiguation (default: agriculture).",
    )


class TranslationResponse(BaseModel):
    """Structured response for translated text."""

    original_text: str = Field(..., description="Original input text.")
    translated_text: str = Field(..., description="Translated output text.")
    source_language: str = Field(..., description="Resolved source language code.")
    target_language: str = Field(..., description="Target language code.")
    model: str = Field(..., description="Model or engine used (e.g. NLLB-200, IndicTrans2, AgriSaarthi-Indic-Engine).")
    cached: bool = Field(default=False, description="Whether the result was served from cache.")


class BatchTranslationRequest(BaseModel):
    """Payload for batch translating multiple strings."""

    texts: List[str] = Field(
        ...,
        min_length=1,
        max_length=50,
        description="List of strings to translate (maximum 50 items per batch).",
    )
    source_language: str = Field(
        default="auto",
        description="Source language code ('kn', 'hi', 'te', 'en', or 'auto').",
    )
    target_language: TargetLanguage = Field(
        ...,
        description="Target language code ('kn', 'hi', 'te', 'en').",
    )


class BatchTranslationResponse(BaseModel):
    """Response containing multiple translated items."""

    translations: List[TranslationResponse]
    total_count: int


class LanguageOption(BaseModel):
    """Metadata describing a supported language."""

    code: str
    name: str
    native_name: str
    nllb_code: str


class SupportedLanguagesResponse(BaseModel):
    """List of all available languages supported by the translation engine."""

    languages: List[LanguageOption]
