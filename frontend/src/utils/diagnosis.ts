import type { Language } from '../types';

export interface Citation {
  book: string;
  page: number;
  excerpt: string;
}

export interface CandidateDiagnosis {
  label: string;
  crop: string | null;
  disease_name: string;
  likelihood: number;
}

/** Mirrors backend schemas/disease.py. Every number comes from the classifier. */
export interface DiseaseDetectionResponse {
  status: 'retake_photo' | 'uncertain' | 'healthy' | 'diagnosed';
  crop: string | null;
  disease_name: string | null;
  confidence: number;
  top_causes: CandidateDiagnosis[];
  symptoms: string | null;
  advice: string | null;
  citations: Citation[];
  follow_up_questions: string[];
  when_to_consult_expert: string;
  image_quality: { is_valid: boolean; issue: string | null; guidance: string | null } | null;
  language: string;
  disclaimer: string;
}

export const DIAGNOSIS_TEXT = {
  kn: {
    retake: 'ಫೋಟೋ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ — ಮತ್ತೆ ತೆಗೆಯಿರಿ',
    uncertain: 'ಖಚಿತವಾಗಿ ಹೇಳಲು ಆಗುತ್ತಿಲ್ಲ',
    likely: 'ಸಾಧ್ಯತೆ ಹೆಚ್ಚು',
    modelScore: 'ಮಾದರಿಯ ಅಂಕ',
    possibilities: 'ಸಾಧ್ಯವಿರುವ 3 ಕಾರಣಗಳು',
    advice: 'ಪುಸ್ತಕಗಳಿಂದ ಸಲಹೆ',
    noBook: 'ನಮ್ಮ ಪುಸ್ತಕಗಳಲ್ಲಿ ಈ ರೋಗದ ಬಗ್ಗೆ ಖಚಿತ ಮಾಹಿತಿ ಸಿಗಲಿಲ್ಲ. ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ.',
    followUp: 'ಖಚಿತಪಡಿಸಲು ಈ ಪ್ರಶ್ನೆಗಳಿಗೆ ಉತ್ತರಿಸಿ (ಚಾಟ್‌ನಲ್ಲಿ ಕೇಳಿ)',
    again: 'ಇನ್ನೊಂದು ಎಲೆ ಪರೀಕ್ಷಿಸಿ',
  },
  hi: {
    retake: 'फ़ोटो साफ़ नहीं है — दोबारा लें',
    uncertain: 'पक्का नहीं कह सकते',
    likely: 'सबसे संभावित',
    modelScore: 'मॉडल स्कोर',
    possibilities: '3 संभावित कारण',
    advice: 'किताबों से सलाह',
    noBook: 'हमारी किताबों में इस रोग की पक्की जानकारी नहीं मिली। कृषि अधिकारी से संपर्क करें।',
    followUp: 'पक्का करने के लिए इन सवालों के जवाब दें (चैट में पूछें)',
    again: 'दूसरी पत्ती जाँचें',
  },
  te: {
    retake: 'ఫోటో స్పష్టంగా లేదు — మళ్లీ తీయండి',
    uncertain: 'ఖచ్చితంగా చెప్పలేము',
    likely: 'ఎక్కువ అవకాశం',
    modelScore: 'మోడల్ స్కోర్',
    possibilities: '3 సాధ్యమైన కారణాలు',
    advice: 'పుస్తకాల నుండి సలహా',
    noBook: 'మా పుస్తకాల్లో ఈ తెగులు గురించి ఖచ్చితమైన సమాచారం లేదు. వ్యవసాయ అధికారిని సంప్రదించండి.',
    followUp: 'నిర్ధారించడానికి ఈ ప్రశ్నలకు జవాబు ఇవ్వండి (చాట్‌లో అడగండి)',
    again: 'మరో ఆకును పరీక్షించండి',
  },
  en: {
    retake: 'Photo is not clear enough — please retake',
    uncertain: 'Not sure yet',
    likely: 'Most likely',
    modelScore: 'Model score',
    possibilities: '3 possible causes',
    advice: 'Advice from the books',
    noBook: 'Our books have no reliable advice for this disease. Please contact an agriculture officer.',
    followUp: 'Answer these to confirm (ask in Chat)',
    again: 'Check another leaf',
  },
};

export const pct = (x: number) => `${Math.round(x * 100)}%`;

/** The diagnosis as a chat message. Shows only what the API returned: nothing is invented. */
export function diagnosisMessage(
  r: DiseaseDetectionResponse,
  language: Language,
  healthyLabel: string,
): string {
  const s = DIAGNOSIS_TEXT[language];
  if (r.status === 'retake_photo') return `${s.retake}\n${r.image_quality?.guidance ?? ''}`;
  const heading = r.status === 'healthy' ? healthyLabel : r.status === 'uncertain' ? s.uncertain : s.likely;
  const lines = [
    `${heading}: ${[r.crop, r.disease_name].filter(Boolean).join(' — ')} (${s.modelScore} ${pct(r.confidence)})`,
  ];
  lines.push('', `${s.possibilities}:`);
  r.top_causes.forEach((c) =>
    lines.push(`• ${[c.crop, c.disease_name].filter(Boolean).join(' — ')} ${pct(c.likelihood)}`),
  );
  if (r.advice) lines.push('', `${s.advice}:`, r.advice);
  else if (r.status === 'diagnosed') lines.push('', s.noBook);
  if (r.follow_up_questions.length)
    lines.push('', `${s.followUp}:`, ...r.follow_up_questions.map((q) => `• ${q}`));
  lines.push('', r.disclaimer);
  return lines.join('\n');
}
