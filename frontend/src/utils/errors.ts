import { ApiError, type ApiErrorKind } from '../services/api';
import type { Language } from '../types';

type Table = Record<ApiErrorKind | 'voice_unavailable', Record<Language, string>>;

/** Short, calm messages a farmer can act on. Never shows stack traces or raw server text. */
const MESSAGES: Table = {
  offline: {
    en: 'No internet connection. Please check your network and try again.',
    kn: 'ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಇಲ್ಲ. ನೆಟ್‌ವರ್ಕ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    hi: 'इंटरनेट कनेक्शन नहीं है। नेटवर्क जाँचें और फिर से कोशिश करें।',
    te: 'ఇంటర్నెట్ కనెక్షన్ లేదు. నెట్‌వర్క్ చూసి మళ్లీ ప్రయత్నించండి.',
  },
  rate_limited: {
    en: 'Too many requests. Please wait a minute and try again.',
    kn: 'ತುಂಬಾ ಹೆಚ್ಚು ಪ್ರಶ್ನೆಗಳು. ಒಂದು ನಿಮಿಷ ಕಾಯಿರಿ ಮತ್ತು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    hi: 'बहुत ज़्यादा अनुरोध। एक मिनट रुककर फिर कोशिश करें।',
    te: 'చాలా ఎక్కువ అభ్యర్థనలు. ఒక నిమిషం ఆగి మళ్లీ ప్రయత్నించండి.',
  },
  busy: {
    en: 'The AI service is busy right now. Please try again in a little while.',
    kn: 'AI ಸೇವೆ ಈಗ ಕಾರ್ಯನಿರತವಾಗಿದೆ. ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಪ್ರಯತ್ನಿಸಿ.',
    hi: 'AI सेवा अभी व्यस्त है। थोड़ी देर बाद कोशिश करें।',
    te: 'AI సేవ ఇప్పుడు బిజీగా ఉంది. కొద్దిసేపటి తర్వాత ప్రయత్నించండి.',
  },
  voice_unavailable: {
    en: 'Voice is not available right now. You can read the answer on screen.',
    kn: 'ಧ್ವನಿ ಸೇವೆ ಈಗ ಲಭ್ಯವಿಲ್ಲ. ಉತ್ತರವನ್ನು ಪರದೆಯ ಮೇಲೆ ಓದಬಹುದು.',
    hi: 'आवाज़ सेवा अभी उपलब्ध नहीं है। उत्तर स्क्रीन पर पढ़ें।',
    te: 'వాయిస్ సేవ ఇప్పుడు అందుబాటులో లేదు. సమాధానాన్ని స్క్రీన్‌పై చదవండి.',
  },
  auth: {
    en: 'Your session has ended. Please log in again.',
    kn: 'ನಿಮ್ಮ ಸೆಷನ್ ಮುಗಿದಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಲಾಗಿನ್ ಮಾಡಿ.',
    hi: 'आपका सत्र समाप्त हो गया है। कृपया फिर से लॉगिन करें।',
    te: 'మీ సెషన్ ముగిసింది. దయచేసి మళ్లీ లాగిన్ అవ్వండి.',
  },
  too_large: {
    en: 'The file is too large. Please use a smaller photo or a shorter recording.',
    kn: 'ಫೈಲ್ ತುಂಬಾ ದೊಡ್ಡದಾಗಿದೆ. ಚಿಕ್ಕ ಫೋಟೋ ಅಥವಾ ಕಡಿಮೆ ಅವಧಿಯ ಧ್ವನಿ ಬಳಸಿ.',
    hi: 'फ़ाइल बहुत बड़ी है। छोटी फ़ोटो या छोटी रिकॉर्डिंग भेजें।',
    te: 'ఫైల్ చాలా పెద్దది. చిన్న ఫోటో లేదా చిన్న రికార్డింగ్ ఉపయోగించండి.',
  },
  client: {
    en: 'Something in the request was not right. Please check and try again.',
    kn: 'ವಿನಂತಿಯಲ್ಲಿ ತಪ್ಪಿದೆ. ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    hi: 'अनुरोध में कुछ गलत है। जाँचकर फिर कोशिश करें।',
    te: 'అభ్యర్థనలో పొరపాటు ఉంది. చూసి మళ్లీ ప్రయత్నించండి.',
  },
  server: {
    en: 'Something went wrong on our side. Please try again.',
    kn: 'ನಮ್ಮ ಕಡೆ ಏನೋ ತಪ್ಪಾಗಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
    hi: 'हमारी तरफ़ कुछ गड़बड़ हुई। फिर से कोशिश करें।',
    te: 'మా వైపు ఏదో పొరపాటు జరిగింది. మళ్లీ ప్రయత్నించండి.',
  },
};

/**
 * @param useServerDetail on login/register a 401/400 means "wrong phone or password", which our own
 *   API words for the user; elsewhere a 401 means the session ended.
 */
export function friendlyError(err: unknown, language: Language, useServerDetail = false): string {
  if (err instanceof ApiError) {
    if (err.data?.detail === 'voice_unavailable') return MESSAGES.voice_unavailable[language];
    const detail = typeof err.data?.detail === 'string' ? err.data.detail : null;
    // 4xx validation messages from our own API are already user-facing (e.g. "Unsupported image format").
    if (detail && (err.kind === 'client' || (useServerDetail && err.kind === 'auth'))) return detail;
    return MESSAGES[err.kind][language];
  }
  return MESSAGES.server[language];
}

export const voiceUnavailableMessage = (language: Language) => MESSAGES.voice_unavailable[language];
