from typing import Any, Literal

from pydantic import BaseModel, Field

SupportedVoiceLanguage = Literal["kn", "hi", "te", "en"]


class TranscriptionResponse(BaseModel):
    """Result of Speech-to-Text (STT) transcription with post-ASR spelling normalization."""

    text: str = Field(..., description="Normalized and transcribed text from speech.")
    raw_text: str | None = Field(default=None, description="Raw transcription before spelling normalization.")
    was_cleaned: bool = Field(
        default=False, description="Whether ASR spelling normalization modified the raw text."
    )
    language: str = Field(..., description="Detected or provided language code (kn, hi, te, en).")
    confidence: float = Field(..., description="Confidence score between 0.0 and 1.0.")
    duration_seconds: float | None = Field(
        default=None, description="Estimated duration of the audio clip in seconds."
    )
    model: str = Field(..., description="Model identifier used for transcription.")


class TTSRequest(BaseModel):
    """Payload for emotional text-to-speech audio synthesis."""

    text: str = Field(..., min_length=1, max_length=3000, description="Text to synthesize into speech.")
    language: SupportedVoiceLanguage = Field(
        ..., description="Voice language code: 'kn', 'hi', 'te', or 'en'."
    )
    format: str = Field(default="wav", description="Audio format (wav, mp3).")
    speed: float = Field(default=1.0, description="Playback speed multiplier.")
    emotion: str | None = Field(
        default=None,
        description="Emotion preset name: 'reassuring', 'cheerful', 'calm_clear', 'calm_clear'.",
    )
    caption: str | None = Field(default=None, description="Custom voice prompt caption for Indic Parler-TTS.")


class TTSResponse(BaseModel):
    """Response containing synthesized speech audio in base64 format."""

    audio_base64: str = Field(..., description="Base64-encoded audio bytes.")
    format: str = Field(default="wav", description="Audio format (e.g. wav).")
    media_type: str = Field(default="audio/wav", description="MIME media type.")
    language: str = Field(..., description="Synthesized language code.")
    model: str = Field(..., description="TTS model identifier.")
    character_count: int = Field(..., description="Length of synthesized text.")
    emotion: str | None = Field(default=None, description="Emotion preset used for synthesis.")
    caption: str | None = Field(
        default=None, description="Voice description caption used for Indic Parler-TTS."
    )
    cached: bool = Field(default=False, description="Whether the audio was retrieved from disk cache.")
    spoken_text: str | None = Field(default=None, description="Concise text synthesized (< 40s speech).")


class VoiceQueryResponse(BaseModel):
    """Full hands-free round-trip response: speech -> RAG answer -> emotional speech."""

    transcription: str = Field(..., description="What the farmer asked (transcribed and cleaned).")
    raw_transcription: str | None = Field(
        default=None, description="Raw transcription before spelling normalization."
    )
    was_cleaned: bool = Field(default=False, description="Whether transcription spelling was cleaned.")
    language: str = Field(..., description="Language used.")
    answer: str = Field(..., description="Grounded AI agricultural advisory (full text for screen display).")
    spoken_summary: str | None = Field(
        default=None, description="Shortened spoken version synthesized into audio (< 40s)."
    )
    emotion: str | None = Field(default=None, description="Emotion preset selected for speech delivery.")
    caption: str | None = Field(default=None, description="Voice caption passed to TTS engine.")
    citations: list[dict[str, Any]] = Field(
        default_factory=list, description="Book citations backing the answer."
    )
    sources_found: bool = Field(..., description="Whether grounded literature sources were located.")
    audio_base64: str | None = Field(default=None, description="Spoken reply; null if TTS is unavailable.")
    cached: bool = Field(default=False, description="Whether audio was served from cache.")
    model_stt: str = Field(..., description="Speech-to-Text model used.")
    model_tts: str = Field(..., description="Text-to-Speech model used.")
