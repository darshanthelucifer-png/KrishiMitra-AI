import type { Language } from '../types';
import { APP_CLIENT_KEY } from './api';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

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
  audio_base64: string;
  model_stt: string;
  model_tts: string;
}

export const voiceService = {
  /**
   * Uploads recorded audio blob for speech-to-text transcription.
   */
  async transcribe(audioBlob: Blob, language: Language | 'auto' = 'auto'): Promise<TranscriptionResponse> {
    const formData = new FormData();
    formData.append('file', audioBlob, 'recording.wav');
    formData.append('language', language);

    const url = `${API_BASE_URL.replace(/\/+$/, '')}/voice/stt`;
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'X-App-Client-Key': APP_CLIENT_KEY,
      },
      body: formData,
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'STT transcription failed' }));
      throw new Error(err.detail || 'Failed to transcribe audio');
    }

    return response.json();
  },

  /**
   * Synthesizes text to base64 audio.
   */
  async synthesize(text: string, language: Language): Promise<TTSResponse> {
    const url = `${API_BASE_URL.replace(/\/+$/, '')}/voice/synthesize`;
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-App-Client-Key': APP_CLIENT_KEY,
      },
      body: JSON.stringify({ text, language, format: 'wav' }),
    });

    if (!response.ok) {
      throw new Error('TTS synthesis failed');
    }

    return response.json();
  },

  /**
   * Executes a full hands-free round-trip: speech audio ➔ RAG ➔ synthesized speech reply.
   */
  async voiceQuery(audioBlob: Blob, language: Language | 'auto' = 'auto'): Promise<VoiceQueryResponse> {
    const formData = new FormData();
    formData.append('file', audioBlob, 'voice_query.wav');
    formData.append('language', language);

    const url = `${API_BASE_URL.replace(/\/+$/, '')}/voice/query`;
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'X-App-Client-Key': APP_CLIENT_KEY,
      },
      body: formData,
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Voice query failed' }));
      throw new Error(err.detail || 'Failed to process voice query');
    }

    return response.json();
  },
};
