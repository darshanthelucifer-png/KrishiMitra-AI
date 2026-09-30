import { describe, it, expect } from 'vitest';
import { translations, TranslationStrings } from '../utils/translations';
import type { Language } from '../types';

describe('Multilingual Translation Dictionary Suite', () => {
  const supportedLanguages: Language[] = ['kn', 'hi', 'te', 'en'];

  it('should support all 4 official project languages', () => {
    supportedLanguages.forEach((lang) => {
      expect(translations[lang]).toBeDefined();
    });
  });

  it('should have non-empty core navigation and actions for each language', () => {
    supportedLanguages.forEach((lang) => {
      const t = translations[lang];
      expect(t.appName.length).toBeGreaterThan(0);
      expect(t.navHome.length).toBeGreaterThan(0);
      expect(t.navChat.length).toBeGreaterThan(0);
      expect(t.navDisease.length).toBeGreaterThan(0);
      expect(t.navWeather.length).toBeGreaterThan(0);
      expect(t.login.length).toBeGreaterThan(0);
      expect(t.register.length).toBeGreaterThan(0);
    });
  });

  it('should have consistent keys populated across all language dictionaries', () => {
    const enKeys = Object.keys(translations.en) as Array<keyof TranslationStrings>;

    supportedLanguages.forEach((lang) => {
      const langKeys = Object.keys(translations[lang]) as Array<keyof TranslationStrings>;
      expect(langKeys.sort()).toEqual(enKeys.sort());

      // Ensure no values are undefined or null
      enKeys.forEach((key) => {
        expect(translations[lang][key]).toBeDefined();
        expect(typeof translations[lang][key]).toBe('string');
      });
    });
  });

  it('should include voice and disease strings for all languages', () => {
    supportedLanguages.forEach((lang) => {
      const t = translations[lang];
      expect(t.voiceInput).toBeDefined();
      expect(t.recordingVoice).toBeDefined();
      expect(t.analyzeDisease).toBeDefined();
      expect(t.symptoms).toBeDefined();
      expect(t.treatmentProtocol).toBeDefined();
    });
  });
});
