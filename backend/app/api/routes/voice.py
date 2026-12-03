"""
========================================================================================
AGRISAARTHI AI - VOICE ENDPOINTS (PHASE 11)
========================================================================================
Learning Focus (FastAPI & Full-Stack Voice Concepts):
1. Binary Audio Ingestion: Handling multipart/form-data audio streams with file size
   boundaries and content type validation.
2. Raw Binary Streaming Response: Using starlette.responses.Response to stream raw
   PCM/WAVE audio bytes directly to the browser for zero-overhead HTML5 <audio> playback.
3. Full Multimodal Round-Trip Orchestration: Combining Speech-to-Text, Grounded RAG,
   and Text-to-Speech in a single high-efficiency endpoint for voice-first farmer experiences.
========================================================================================
"""

import base64

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status

from app.core.logging import get_logger
from app.core.rate_limit import limiter
from app.core.validation import MAX_AUDIO_SIZE_BYTES, read_upload, validate_audio_upload
from app.schemas.voice import (
    TranscriptionResponse,
    TTSRequest,
    TTSResponse,
    VoiceQueryResponse,
)
from app.services.voice_service import voice_service

logger = get_logger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post(
    "/stt",
    response_model=TranscriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Transcribe farmer speech to text (STT)",
    description="Accepts recorded audio in WAV, MP3, WebM, or OGG and transcribes it into Kannada, Hindi, Telugu, or English using Whisper.",
)
@limiter.limit("30/minute")
async def transcribe_speech(
    request: Request,
    file: UploadFile = File(..., description="Audio recording of farmer speech."),
    language: str = Form(default="auto", description="Language hint ('kn', 'hi', 'te', 'en', or 'auto')."),
) -> TranscriptionResponse:
    """Transcribes audio file to text with language detection."""
    content = await read_upload(file, MAX_AUDIO_SIZE_BYTES)
    validate_audio_upload(content, file.content_type)

    try:
        return await voice_service.transcribe_audio(
            audio_bytes=content,
            filename=file.filename or "audio.wav",
            language_hint=language,
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err),
        ) from val_err


@router.post(
    "/synthesize",
    response_model=TTSResponse,
    status_code=status.HTTP_200_OK,
    summary="Synthesize speech returning Base64 JSON",
    description="Converts text into base64-encoded emotional audio with caching for mobile app consumption.",
)
@limiter.limit("30/minute")
async def text_to_speech_json(
    request: Request,
    payload: TTSRequest,
) -> TTSResponse:
    """Returns base64-encoded audio within a JSON payload."""
    output = await voice_service.synthesize_speech(
        text=payload.text,
        language=payload.language,
        speed=payload.speed,
        emotion=payload.emotion,
        caption=payload.caption,
    )
    audio_b64 = base64.b64encode(output.audio_bytes).decode("utf-8")
    return TTSResponse(
        audio_base64=audio_b64,
        format=payload.format or "wav",
        media_type=output.media_type,
        language=payload.language,
        model=output.model_name,
        character_count=len(payload.text),
        emotion=output.emotion,
        caption=output.caption,
        cached=output.cached,
        spoken_text=output.spoken_text,
    )


@router.post(
    "/query",
    response_model=VoiceQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Full Voice Round-Trip Assistant",
    description="Hands-free pipeline: Farmer speaks ➔ Whisper STT ➔ Grounded RAG with citations ➔ MMS-TTS spoken response.",
)
@limiter.limit("20/minute")
async def voice_query_round_trip(
    request: Request,
    file: UploadFile = File(..., description="Audio recording of question."),
    language: str = Form(default="auto", description="Language hint."),
) -> VoiceQueryResponse:
    """Executes the complete hands-free speech-to-speech advisory loop."""
    content = await read_upload(file, MAX_AUDIO_SIZE_BYTES)
    validate_audio_upload(content, file.content_type)

    try:
        return await voice_service.process_voice_query(
            audio_bytes=content,
            filename=file.filename or "audio.wav",
            language_hint=language,
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err),
        ) from val_err
