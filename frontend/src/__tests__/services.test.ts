import { describe, it, expect, vi, beforeEach } from 'vitest';
import { voiceService } from '../services/voiceService';

describe('Frontend API Services Unit Tests', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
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
        }),
      );
    });

    it('should throw error when speech transcription fails', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: false,
        status: 400,
        json: async () => ({ detail: 'Uploaded audio file is empty.' }),
      } as Response);

      const dummyBlob = new Blob([], { type: 'audio/wav' });
      await expect(voiceService.transcribe(dummyBlob, 'kn')).rejects.toThrow('Uploaded audio file is empty.');
    });
  });
});
