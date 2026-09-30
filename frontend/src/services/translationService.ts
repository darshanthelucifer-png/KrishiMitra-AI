import { api } from './api';
import type { Language } from '../types';

export interface TranslationResponse {
  original_text: string;
  translated_text: string;
  source_language: string;
  target_language: string;
  model: string;
  cached: boolean;
}

export interface BatchTranslationResponse {
  translations: TranslationResponse[];
  total_count: number;
}

export interface LanguageOption {
  code: string;
  name: string;
  native_name: string;
  nllb_code: string;
}

export interface SupportedLanguagesResponse {
  languages: LanguageOption[];
}

export const translationService = {
  /**
   * Translates single text into the target language.
   */
  async translate(
    text: string,
    targetLanguage: Language,
    sourceLanguage: string = 'auto'
  ): Promise<TranslationResponse> {
    return api.post<TranslationResponse>('/translate', {
      text,
      target_language: targetLanguage,
      source_language: sourceLanguage,
      domain: 'agriculture',
    });
  },

  /**
   * Batch translates an array of texts into the target language.
   */
  async translateBatch(
    texts: string[],
    targetLanguage: Language,
    sourceLanguage: string = 'auto'
  ): Promise<BatchTranslationResponse> {
    return api.post<BatchTranslationResponse>('/translate/batch', {
      texts,
      target_language: targetLanguage,
      source_language: sourceLanguage,
    });
  },

  /**
   * Retrieves all supported languages from the backend.
   */
  async getLanguages(): Promise<SupportedLanguagesResponse> {
    return api.get<SupportedLanguagesResponse>('/translate/languages');
  },
};
