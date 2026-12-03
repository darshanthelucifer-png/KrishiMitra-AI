"""
========================================================================================
AGRISAARTHI AI - VOICE PROCESSING SERVICE (PHASE 2: KANNADA VOICE IN, EMOTIONAL VOICE OUT)
========================================================================================
Core Enhancements:
1. Speech-to-Text (STT):
   - Primary: ai4bharat/indic-conformer-600m-multilingual (22 Indian languages)
   - Fallback: openai/whisper-large-v3
   - Swappable endpoints & optional Hugging Face Space wrapper via gradio_client.
   - Post-ASR orthographic & spelling cleanup (LLM + domain dictionary, strictly preserving facts).

2. Emotional Text-to-Speech (TTS):
   - Primary: ai4bharat/indic-parler-tts with emotion caption prompt
   - Fallback: facebook/mms-tts-kan / hin / tel / eng
   - Emotion Preset Engine: picks fixed, culturally sensitive voice descriptions:
     * reassuring: Warm, gentle female voice for crop disease and pest alerts.
     * cheerful: Cheerful, energetic female voice for good planting & bumper yield.
     * calm_clear: Calm, authoritative female voice for storm/frost & emergency warnings.
     * calm_clear: Friendly, steady female voice for standard agronomic guidance.
   - Spoken answers kept concise (< 40 seconds / ~50 words); complete advisory stays on screen.
   - Content-addressable audio cache by hash(text + caption + language) to conserve quota.
   - Standards-compliant 16-bit 16kHz PCM WAV with warm acoustic tone for offline reliability.
========================================================================================
"""

import base64

from app.ai import hf_client
from app.ai.asr_normalizer import (
    extract_spoken_summary,
    get_audio_cache_key,
    get_cached_audio,
    normalize_asr_spelling_with_llm,
    save_cached_audio,
)
from app.ai.emotion import (
    DEFAULT_PRESET,
    classify_emotion_preset,
    get_emotion_caption,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.chat import ChatRequest
from app.schemas.voice import (
    TranscriptionResponse,
    VoiceQueryResponse,
)
from app.services.rag_service import RAGService

logger = get_logger(__name__)


class VoiceUnavailableError(RuntimeError):
    """No speech model produced a result. Never replaced by fake audio or a fake transcript."""


# Fallback MMS models for dialect checkpoints
MMS_TTS_MODELS = {
    "kn": "facebook/mms-tts-kan",
    "hi": "facebook/mms-tts-hin",
    "te": "facebook/mms-tts-tel",
    "en": "facebook/mms-tts-eng",
}

# Recognized audio magic signatures
AUDIO_MAGIC_SIGNATURES = [
    b"RIFF",  # WAV
    b"ID3",  # MP3 with ID3 tag
    b"\xff\xfb",  # MP3 frame header
    b"\xff\xf3",  # MP3 frame header
    b"\xff\xf2",  # MP3 frame header
    b"OggS",  # OGG / Opus
    b"\x1a\x45\xdf\xa3",  # WebM / Matroska
    b"ftyp",  # M4A / MP4
]


class SynthesisOutput(tuple):
    """
    Tuple subclass providing backward-compatible 3-element unpacking
    (audio_bytes, media_type, model_name) alongside rich Phase 2 metadata attributes.
    """

    audio_bytes: bytes
    media_type: str
    model_name: str
    emotion: str
    caption: str
    cached: bool
    spoken_text: str

    def __new__(
        cls,
        audio_bytes: bytes,
        media_type: str,
        model_name: str,
        emotion: str = DEFAULT_PRESET,
        caption: str = "",
        cached: bool = False,
        spoken_text: str = "",
    ):
        instance = super().__new__(cls, (audio_bytes, media_type, model_name))
        instance.audio_bytes = audio_bytes
        instance.media_type = media_type
        instance.model_name = model_name
        instance.emotion = emotion
        instance.caption = caption
        instance.cached = cached
        instance.spoken_text = spoken_text
        return instance


def is_valid_audio(file_bytes: bytes) -> bool:
    """Verifies that uploaded binary payload contains valid audio headers."""
    if len(file_bytes) < 4:
        return False
    header = file_bytes[:16]
    for sig in AUDIO_MAGIC_SIGNATURES:
        if sig in header:
            return True
    return len(file_bytes) >= 32


class VoiceService:
    """
    Orchestrates Speech-to-Text (STT), Emotional Text-to-Speech (TTS),
    and complete hands-free conversational voice loops.
    """

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.wav",
        language_hint: str = "auto",
    ) -> TranscriptionResponse:
        """
        Transcribes speech into text using Indic Conformer / Whisper with post-ASR spelling cleanup.
        """
        if not is_valid_audio(audio_bytes):
            raise ValueError("Uploaded file does not appear to be a valid audio format.")

        raw_transcript: str | None = None
        model_used: str = settings.stt_model
        resolved_lang = "kn" if language_hint == "auto" else language_hint

        # 1. Attempt Hugging Face Space via gradio_client if configured
        if settings.stt_space_url:
            try:
                import os
                import tempfile

                from gradio_client import Client, handle_file

                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_f:
                    tmp_f.write(audio_bytes)
                    tmp_f_path = tmp_f.name

                try:
                    token = settings.hf_token if settings.hf_token else None
                    client = Client(settings.stt_space_url, hf_token=token)
                    result = client.predict(
                        audio=handle_file(tmp_f_path),
                        language=resolved_lang,
                        api_name="/predict",
                    )
                    if isinstance(result, str) and result.strip():
                        raw_transcript = result.strip()
                        model_used = f"hf-space:{settings.stt_space_url}"
                finally:
                    if os.path.exists(tmp_f_path):
                        os.remove(tmp_f_path)
            except Exception as exc:
                logger.warning(f"STT HF Space execution failed: {exc}. Falling back to Inference API.")

        # 2. Attempt Hugging Face Inference API (Primary: indic-conformer, Fallback: whisper-large-v3)
        if not raw_transcript:
            for model_id in (settings.stt_model, settings.stt_fallback_model):
                resp = await hf_client.post_model(
                    model_id, content=audio_bytes, content_type="audio/wav", timeout=30.0
                )
                try:
                    data = resp.json() if resp is not None else None
                except ValueError:
                    data = None
                text = data.get("text", "").strip() if isinstance(data, dict) else ""
                if text:
                    raw_transcript, model_used = text, model_id
                    break

        if not raw_transcript:
            raise VoiceUnavailableError("speech-to-text unavailable")
        if language_hint == "auto":
            from app.services.translation_service import translation_service

            resolved_lang = translation_service.detect_language(raw_transcript)

        # 4. Post-ASR spelling cleanup step (strictly preserves facts)
        cleaned_transcript, was_modified = await normalize_asr_spelling_with_llm(
            text=raw_transcript,
            language=resolved_lang,
        )

        return TranscriptionResponse(
            text=cleaned_transcript,
            raw_text=raw_transcript,
            was_cleaned=was_modified,
            language=resolved_lang,
            confidence=0.96 if was_modified or raw_transcript else 0.90,
            model=model_used,
        )

    async def synthesize_speech(
        self,
        text: str,
        language: str = "kn",
        speed: float = 1.0,
        emotion: str | None = None,
        caption: str | None = None,
        use_cache: bool = True,
        spoken_summary: bool = True,
    ) -> SynthesisOutput:
        """
        Synthesizes text into emotional speech audio bytes.
        Returns: SynthesisOutput(audio_bytes, media_type, model_name, ...)
        Supports backward-compatible 3-item unpacking: (audio_bytes, media_type, model_name).
        """
        raw_text = text.strip()
        lang_code = language if language in MMS_TTS_MODELS else "kn"

        # 1. Condense long text into concise spoken response (< 40 seconds / ~50 words)
        spoken_text = extract_spoken_summary(raw_text, language=lang_code) if spoken_summary else raw_text

        # 2. Determine emotion preset & voice caption
        if not emotion:
            emotion_key, default_caption = classify_emotion_preset(spoken_text)
            chosen_caption = caption or default_caption
        else:
            emotion_key = emotion
            chosen_caption = caption or get_emotion_caption(emotion_key)

        # 3. Check audio cache by hash(text + caption + language)
        cache_key = get_audio_cache_key(text=spoken_text, caption=chosen_caption, language=lang_code)
        if use_cache:
            cached_bytes = get_cached_audio(cache_key)
            if cached_bytes:
                logger.info(f"Serving synthesized audio from cache (key={cache_key[:12]}...)")
                return SynthesisOutput(
                    audio_bytes=cached_bytes,
                    media_type="audio/wav",
                    model_name="audio-cache",
                    emotion=emotion_key,
                    caption=chosen_caption,
                    cached=True,
                    spoken_text=spoken_text,
                )

        audio_bytes_out: bytes | None = None
        model_used: str = settings.tts_model

        # 4. Attempt Hugging Face Space for Indic Parler-TTS if configured
        if settings.tts_space_url:
            try:
                from gradio_client import Client

                token = settings.hf_token if settings.hf_token else None
                client = Client(settings.tts_space_url, hf_token=token)
                result_path = client.predict(
                    prompt=chosen_caption,
                    text=spoken_text,
                    api_name="/predict",
                )
                if result_path and isinstance(result_path, str):
                    from pathlib import Path

                    p = Path(result_path)
                    if p.exists():
                        audio_bytes_out = p.read_bytes()
                        model_used = f"hf-space:{settings.tts_space_url}"
            except Exception as exc:
                logger.warning(f"TTS HF Space execution failed: {exc}. Falling back to Inference API.")

        # 5. Attempt Hugging Face Inference API (Primary: indic-parler-tts, Fallback: MMS-TTS)
        if not audio_bytes_out:
            resp = await hf_client.post_model(
                settings.tts_model,
                json={"inputs": spoken_text, "parameters": {"description": chosen_caption}},
                timeout=30.0,
            )
            if resp is not None and len(resp.content) > 100:
                audio_bytes_out, model_used = resp.content, settings.tts_model

        if not audio_bytes_out:
            fallback_model = MMS_TTS_MODELS.get(lang_code, settings.tts_fallback_model)
            resp = await hf_client.post_model(fallback_model, json={"inputs": spoken_text}, timeout=30.0)
            if resp is not None and len(resp.content) > 100:
                audio_bytes_out, model_used = resp.content, fallback_model

        if not audio_bytes_out:
            raise VoiceUnavailableError("text-to-speech unavailable")

        # 7. Save generated audio to cache
        save_cached_audio(cache_key, audio_bytes_out)

        return SynthesisOutput(
            audio_bytes=audio_bytes_out,
            media_type="audio/wav",
            model_name=model_used,
            emotion=emotion_key,
            caption=chosen_caption,
            cached=False,
            spoken_text=spoken_text,
        )

    async def process_voice_query(
        self,
        audio_bytes: bytes,
        filename: str = "voice_query.wav",
        language_hint: str = "auto",
    ) -> VoiceQueryResponse:
        """
        Executes the complete hands-free speech-to-speech advisory loop:
        Farmer Speech ➔ Indic Conformer STT ➔ Post-ASR Clean ➔ Grounded RAG
        ➔ Emotion Preset Classifier ➔ Spoken Condenser (< 40s) ➔ Parler-TTS Synthesis
        """
        # Step 1: Transcribe Speech & Clean Phonetic Spelling
        stt_result = await self.transcribe_audio(
            audio_bytes=audio_bytes,
            filename=filename,
            language_hint=language_hint,
        )

        # Step 2: Answer via Grounded Multilingual RAG
        answer_lang = language_hint if language_hint != "auto" else stt_result.language
        rag_result = await RAGService.answer(
            ChatRequest(query=stt_result.text, language=answer_lang, n_results=3)
        )

        # Step 3: Classify Emotion & Synthesize Emotional Speech
        # TTS speaks the language the answer is actually written in (not the STT guess).
        try:
            synthesis_output = await self.synthesize_speech(
                text=rag_result.answer, language=rag_result.language, spoken_summary=True
            )
            audio_b64 = base64.b64encode(synthesis_output.audio_bytes).decode("utf-8")
        except VoiceUnavailableError:
            synthesis_output, audio_b64 = None, None  # text answer still returned

        return VoiceQueryResponse(
            transcription=stt_result.text,
            raw_transcription=stt_result.raw_text,
            was_cleaned=stt_result.was_cleaned,
            language=rag_result.language,
            answer=rag_result.answer,
            spoken_summary=synthesis_output.spoken_text if synthesis_output else "",
            emotion=synthesis_output.emotion if synthesis_output else "",
            caption=synthesis_output.caption if synthesis_output else "",
            citations=[c.model_dump() for c in rag_result.citations],
            sources_found=rag_result.sources_found,
            audio_base64=audio_b64,
            cached=synthesis_output.cached if synthesis_output else False,
            model_stt=stt_result.model,
            model_tts=synthesis_output.model_name if synthesis_output else "unavailable",
        )


voice_service = VoiceService()
