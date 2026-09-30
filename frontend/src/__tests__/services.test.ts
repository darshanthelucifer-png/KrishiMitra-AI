import { describe, it, expect, vi, beforeEach } from 'vitest';
import { translationService } from '../services/translationService';
import { voiceService } from '../services/voiceService';

describe('Frontend API Services Unit Tests', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('TranslationService', () => {
    it('should format single translation POST request correctly', async () => {
      const mockResult = {
        original_text: 'ragi',
        translated_text: 'ರಾಗಿ',
        source_language: 'en',
        target_language: 'kn',
        model: 'agrisaarthi-indic-dictionary',
        cached: false,
      };

      const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => mockResult,
      } as Response);

      const res = await translationService.translate('ragi', 'kn', 'en');
      expect(res.translated_text).toBe('ರಾಗಿ');
      expect(fetchSpy).toHaveBeenCalledWith(
        expect.stringContaining('/translate'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            text: 'ragi',
            target_language: 'kn',
            source_language: 'en',
            domain: 'agriculture',
          }),
        })
      );
    });

    it('should format batch translation POST request correctly', async () => {
      const mockBatchResult = {
        translations: [
          { original_text: 'ragi', translated_text: 'ರಾಗಿ' },
          { original_text: 'paddy', translated_text: 'ಭತ್ತ' },
        ],
        total_count: 2,
      };

      const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => mockBatchResult,
      } as Response);

      const res = await translationService.translateBatch(['ragi', 'paddy'], 'kn', 'en');
      expect(res.total_count).toBe(2);
      expect(fetchSpy).toHaveBeenCalledWith(
        expect.stringContaining('/translate/batch'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            texts: ['ragi', 'paddy'],
            target_language: 'kn',
            source_language: 'en',
          }),
        })
      );
    });
  });

  describe('VoiceService', () => {
    it('should invoke synthesize endpoint and return base64 audio response', async () => {
      const mockTTSResult = {
        audio_base64: 'UklGRi4AAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=',
        format: 'wav',
        media_type: 'audio/wav',
        language: 'kn',
        model: 'facebook/mms-tts-kan',
        character_count: 10,
      };

      const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => mockTTSResult,
      } as Response);

      const res = await voiceService.synthesize('ರಾಗಿ ಬೆಳೆ', 'kn');
      expect(res.audio_base64).toBeDefined();
      expect(res.language).toBe('kn');
      expect(fetchSpy).toHaveBeenCalledWith(
        expect.stringContaining('/voice/synthesize'),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ text: 'ರಾಗಿ ಬೆಳೆ', language: 'kn', format: 'wav' }),
        })
      );
    });

    it('should throw error when speech transcription fails', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: false,
        status: 400,
        json: async () => ({ detail: 'Uploaded audio file is empty.' }),
      } as Response);

      const dummyBlob = new Blob([], { type: 'audio/wav' });
      await expect(voiceService.transcribe(dummyBlob, 'kn')).rejects.toThrow(
        'Uploaded audio file is empty.'
      );
    });
  });
});
