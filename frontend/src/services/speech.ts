import { voiceService } from './voiceService';
import type { Language } from '../types';

let player: HTMLAudioElement | null = null;
let finishCurrent: (() => void) | null = null;

/** Stops whatever is being spoken and settles the pending speak() call. */
export function stopSpeech() {
  player?.pause();
  player = null;
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  finishCurrent?.();
  finishCurrent = null;
}

function playBase64(b64: string, onStart?: () => void): Promise<void> {
  return new Promise((resolve, reject) => {
    player = new Audio(`data:audio/wav;base64,${b64}`);
    finishCurrent = resolve;
    player.onended = () => resolve();
    player.onerror = () => reject(new Error('playback failed'));
    onStart?.();
    player.play().catch(reject);
  });
}

/** Device TTS only if the phone really has a voice for this language (else it reads Kannada as English). */
function speakWithDeviceVoice(text: string, lang: string, onStart?: () => void): Promise<boolean> {
  if (!('speechSynthesis' in window)) return Promise.resolve(false);
  const voice = window.speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith(lang));
  if (!voice) return Promise.resolve(false);
  return new Promise((resolve) => {
    const utterance = new SpeechSynthesisUtterance(text.replace(/[*#_`•]/g, ' ').slice(0, 480));
    utterance.voice = voice;
    utterance.lang = voice.lang;
    utterance.onstart = () => onStart?.();
    utterance.onend = utterance.onerror = () => resolve(true);
    finishCurrent = () => resolve(true);
    window.speechSynthesis.speak(utterance);
  });
}

/**
 * Speaks text in the language it is written in: backend TTS (Indic Parler-TTS) first, then a matching
 * device voice. Resolves when speech ends; resolves false if no voice exists for that language.
 */
export async function speakText(
  text: string,
  lang: string,
  opts: { preparedAudio?: string | null; onStart?: () => void } = {},
): Promise<boolean> {
  stopSpeech();
  try {
    const audio = opts.preparedAudio || (await voiceService.synthesize(text, lang as Language)).audio_base64;
    await playBase64(audio, opts.onStart);
    return true;
  } catch {
    // backend voice unavailable or playback failed: try the device voice
  }
  return speakWithDeviceVoice(text, lang, opts.onStart);
}
