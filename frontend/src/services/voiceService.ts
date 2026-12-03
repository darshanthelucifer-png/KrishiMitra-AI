import type { Language } from '../types';
import { api } from './api';

export interface TranscriptionResponse {
  text: string;
  language: string;
  confidence: number;
  duration_seconds?: number;
  model: string;
}

export interface TTSResponse {
  audio_base64: string;
  format: string;
  media_type: string;
  language: string;
  model: string;
  character_count: number;
}

export interface VoiceQueryResponse {
  transcription: string;
  language: string;
  answer: string;
  citations: Array<{
    book: string;
    page: number;
    excerpt: string;
    score?: number;
  }>;
  sources_found: boolean;
  recommended_products?: Array<{ id: string; category: string; name: string; description: string }>;
  /** null when no voice model is available; the text answer is still returned. */
  audio_base64: string | null;
  model_stt: string;
  model_tts: string;
}

export const voiceService = {
  /** Speech-to-text for a recorded audio blob. */
  transcribe(audioBlob: Blob, language: Language | 'auto' = 'auto'): Promise<TranscriptionResponse> {
    const form = new FormData();
    form.append('file', audioBlob, 'recording.wav');
    form.append('language', language);
    return api.upload<TranscriptionResponse>('voice/stt', form);
  },

  /** Text-to-speech; returns base64 audio. */
  synthesize(text: string, language: Language): Promise<TTSResponse> {
    return api.post<TTSResponse>('voice/synthesize', { text, language, format: 'wav' });
  },

  /** Full round trip: speech audio -> grounded answer -> synthesized reply. */
  voiceQuery(audioBlob: Blob, language: Language | 'auto' = 'auto'): Promise<VoiceQueryResponse> {
    const form = new FormData();
    form.append('file', audioBlob, 'voice_query.wav');
    form.append('language', language);
    return api.upload<VoiceQueryResponse>('voice/query', form);
  },
};
