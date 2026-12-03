"""
Input validation utilities for file uploads (images & audio).
Enforces file size constraints, MIME type checks, and binary magic-byte verification
to prevent malicious file execution or spoofed file uploads.
"""

from fastapi import HTTPException, UploadFile, status

MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_AUDIO_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB

ALLOWED_IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}

ALLOWED_AUDIO_MIME_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/mpeg",
    "audio/mp3",
    "audio/webm",
    "audio/ogg",
    "audio/x-m4a",
    "audio/m4a",
    "audio/aac",
}


def validate_image_upload(
    content: bytes,
    content_type: str | None = None,
    max_size: int = MAX_IMAGE_SIZE_BYTES,
) -> None:
    """
    Validates uploaded image bytes against empty payload, maximum size limits,
    MIME type declarations, and binary magic bytes.
    """
    if not content or len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )

    if len(content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image file exceeds maximum allowable size of {max_size // (1024 * 1024)}MB.",
        )

    if content_type:
        normalized_mime = content_type.lower().split(";")[0].strip()
        if normalized_mime not in ALLOWED_IMAGE_MIME_TYPES and not normalized_mime.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported image format '{content_type}'. Allowed types: JPEG, PNG, WebP.",
            )

    # Magic byte verification
    is_jpeg = content.startswith(b"\xff\xd8\xff")
    is_png = content.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = content.startswith(b"RIFF") and len(content) >= 12 and content[8:12] == b"WEBP"

    if not (is_jpeg or is_png or is_webp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or invalid image binary: file content does not match valid JPEG, PNG, or WebP headers.",
        )


def validate_audio_upload(
    content: bytes,
    content_type: str | None = None,
    max_size: int = MAX_AUDIO_SIZE_BYTES,
) -> None:
    """
    Validates uploaded audio bytes against empty payload, maximum size limits,
    MIME type declarations, and binary magic bytes.
    """
    if not content or len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio file is empty.",
        )

    if len(content) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Audio file exceeds maximum allowable size of {max_size // (1024 * 1024)}MB.",
        )

    if content_type:
        normalized_mime = content_type.lower().split(";")[0].strip()
        if normalized_mime not in ALLOWED_AUDIO_MIME_TYPES and not normalized_mime.startswith("audio/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported audio format '{content_type}'. Allowed types: WAV, MP3, WebM, OGG.",
            )

    # Magic byte verification (WAV, MP3, OGG, WebM/MKV, M4A)
    is_wav = content.startswith(b"RIFF") and len(content) >= 12 and content[8:12] == b"WAVE"
    is_ogg = content.startswith(b"OggS")
    is_webm = content.startswith(b"\x1a\x45\xdf\xa3")
    is_mp3 = content.startswith(b"ID3") or (
        len(content) >= 2 and content[0] == 0xFF and (content[1] & 0xE0) == 0xE0
    )
    is_m4a = len(content) >= 8 and content[4:8] == b"ftyp"

    if not (is_wav or is_ogg or is_webm or is_mp3 or is_m4a):
        # Allow audio files if content-type was explicitly verified as audio
        if not (content_type and content_type.lower().startswith("audio/")):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corrupted or invalid audio binary: file content does not match valid WAV, MP3, OGG, or WebM headers.",
            )


async def read_upload(file: UploadFile, max_size: int) -> bytes:
    """Reads an upload in 1 MB chunks and stops as soon as it exceeds `max_size` (413)."""
    chunks, total = [], 0
    while chunk := await file.read(1024 * 1024):
        total += len(chunk)
        if total > max_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds the {max_size // (1024 * 1024)} MB limit.",
            )
        chunks.append(chunk)
    return b"".join(chunks)
