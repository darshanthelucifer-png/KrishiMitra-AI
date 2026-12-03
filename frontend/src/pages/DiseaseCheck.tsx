import React, { useState, useEffect } from 'react';
import {
  Camera,
  CheckCircle,
  AlertTriangle,
  ShieldCheck,
  BookOpen,
  Sparkles,
  ChevronDown,
  ChevronUp,
  RotateCcw,
  Activity,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { capturePhoto, type CapturedImage } from '../capacitor/camera';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import { api } from '../services/api';
import { friendlyError, voiceUnavailableMessage } from '../utils/errors';
import { speakText, stopSpeech } from '../services/speech';

interface DiseaseCheckProps {
  setCurrentTab?: (tab: string) => void;
}

interface Citation {
  book: string;
  page: number;
  excerpt: string;
}

interface CandidateDiagnosis {
  label: string;
  crop: string | null;
  disease_name: string;
  likelihood: number;
}

/** Mirrors backend schemas/disease.py. Every number comes from the classifier. */
interface DiseaseDetectionResponse {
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

const STR = {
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

const pct = (x: number) => `${Math.round(x * 100)}%`;

export const DiseaseCheck: React.FC<DiseaseCheckProps> = () => {
  const { language } = useAuth();
  const t = translations[language];
  const s = STR[language] || STR.en;

  const [image, setImage] = useState<CapturedImage | null>(null);
  const [isCapturing, setIsCapturing] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<DiseaseDetectionResponse | null>(null);
  const [showCitations, setShowCitations] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [progressStep, setProgressStep] = useState(0);

  // Animated progress steps during analysis
  const progressSteps: Record<string, string[]> = {
    kn: [
      '📤 ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಆಗುತ್ತಿದೆ...',
      '🔍 ಚಿತ್ರದ ಗುಣಮಟ್ಟ ಪರಿಶೀಲನೆ...',
      '🧠 AI ರೋಗ ವರ್ಗೀಕರಣ...',
      '📋 ವರದಿ ತಯಾರಿಸಲಾಗುತ್ತಿದೆ...',
    ],
    hi: [
      '📤 फोटो अपलोड हो रही है...',
      '🔍 छवि गुणवत्ता जाँच...',
      '🧠 AI रोग वर्गीकरण...',
      '📋 रिपोर्ट तैयार हो रही है...',
    ],
    te: ['📤 చిత్రం అప్‌లోడ్ అవుతోంది...', '🔍 చిత్ర నాణ్యత తనిఖీ...', '🧠 AI వ్యాధి వర్గీకరణ...', '📋 నివేదిక తయారవుతోంది...'],
    en: [
      '📤 Uploading image...',
      '🔍 Checking image quality...',
      '🧠 AI disease classification...',
      '📋 Generating diagnosis report...',
    ],
  };
  const currentSteps = progressSteps[language] || progressSteps.en;

  // Cycle through progress steps while analyzing
  useEffect(() => {
    if (!analyzing) {
      setProgressStep(0);
      return;
    }
    // Step 0 immediately, then advance every 2.5s
    const timers = [
      setTimeout(() => setProgressStep(1), 1500),
      setTimeout(() => setProgressStep(2), 4000),
      setTimeout(() => setProgressStep(3), 8000),
    ];
    return () => timers.forEach(clearTimeout);
  }, [analyzing]);

  // Clean up any ongoing speech synthesis on unmount
  useEffect(() => {
    return () => stopSpeech();
  }, []);

  const handleCapture = async () => {
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
    }
    setError(null);
    setIsCapturing(true);
    try {
      const captured = await capturePhoto();
      setImage(captured);
      setResult(null);
    } catch (err: any) {
      console.warn('Capture canceled or failed:', err);
    } finally {
      setIsCapturing(false);
    }
  };

  /** Reads the result aloud in the farmer's language via the shared speech service. */
  const toggleReadAloud = async () => {
    if (!result) return;
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
      return;
    }
    const parts = [
      [result.crop, result.disease_name].filter(Boolean).join(' '),
      result.advice || result.follow_up_questions.join(' '),
    ];
    setIsSpeaking(true);
    const spoke = await speakText(parts.join('. '), result.language);
    setIsSpeaking(false);
    if (!spoke) setError(voiceUnavailableMessage(language));
  };

  const analyzeImage = async () => {
    if (!image) return;
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
    }
    setAnalyzing(true);
    setError(null);

    try {
      const formData = new FormData();
      const uploadName = image.fileName || 'leaf.jpg';

      // If we have blob, use it, otherwise convert dataUrl to blob
      if (image.blob) {
        formData.append('file', image.blob, uploadName);
      } else {
        const fetchRes = await fetch(image.dataUrl);
        const blob = await fetchRes.blob();
        formData.append('file', blob, uploadName);
      }

      const data = await api.upload<DiseaseDetectionResponse>(`disease?language=${language}`, formData);
      setResult(data);
    } catch (err: any) {
      setError(friendlyError(err, language));
    } finally {
      setAnalyzing(false);
    }
  };

  const resetScanner = () => {
    if (isSpeaking) {
      stopSpeech();
      setIsSpeaking(false);
    }
    setImage(null);
    setResult(null);
    setError(null);
  };

  return (
    <div style={{ maxWidth: '780px', margin: '0 auto', paddingBottom: '32px' }}>
      {/* Header Banner */}
      <div
        className="card"
        style={{
          marginBottom: '20px',
          padding: '16px 20px',
          background: 'linear-gradient(135deg, #b45309 0%, #92400e 100%)',
          color: 'white',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ background: 'rgba(255,255,255,0.2)', padding: '10px', borderRadius: '12px' }}>
            <Camera size={24} color="#fef3c7" />
          </div>
          <div>
            <h2 style={{ fontSize: '1.25rem', margin: 0, fontWeight: 700, color: '#fef3c7' }}>
              {t.diseaseCheckTitle}
            </h2>
            <p style={{ margin: '2px 0 0', fontSize: '0.85rem', color: '#fde68a' }}>{t.diseaseCheckDesc}</p>
          </div>
        </div>

        <span className="badge badge-gold" style={{ background: 'rgba(255,255,255,0.25)', color: 'white' }}>
          Phase 9 Vision
        </span>
      </div>

      {error && (
        <div
          style={{
            padding: '12px 16px',
            background: '#fee2e2',
            border: '1px solid #f87171',
            borderRadius: '10px',
            color: '#991b1b',
            marginBottom: '18px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <AlertTriangle size={18} />
          <span>{error}</span>
        </div>
      )}

      {/* Main Scanner Card */}
      <div className="card" style={{ padding: '24px 20px', textAlign: 'center' }}>
        {!image ? (
          /* Empty State - Photo Upload Prompt */
          <div
            onClick={handleCapture}
            style={{
              border: '2px dashed var(--primary-300)',
              borderRadius: '16px',
              padding: '48px 24px',
              cursor: 'pointer',
              background: 'var(--primary-50)',
              transition: 'var(--transition-normal)',
            }}
          >
            <div
              className="brand-icon-box"
              style={{
                margin: '0 auto 16px',
                width: '64px',
                height: '64px',
                background: 'linear-gradient(135deg, #d97706, #b45309)',
                boxShadow: '0 8px 16px rgba(217, 119, 6, 0.25)',
              }}
            >
              <Camera size={32} />
            </div>

            <h3 style={{ fontSize: '1.2rem', marginBottom: '8px', color: 'var(--primary-950)' }}>
              {t.uploadHint}
            </h3>
            <p
              style={{
                color: 'var(--text-muted)',
                fontSize: '0.9rem',
                maxWidth: '420px',
                margin: '0 auto 20px',
              }}
            >
              Take a close-up photo of the affected leaf in good lighting for high-accuracy diagnostic
              identification.
            </p>

            <button
              type="button"
              className="btn btn-primary"
              disabled={isCapturing}
              style={{ minHeight: '44px', display: 'inline-flex', alignItems: 'center', gap: '8px' }}
            >
              <Camera size={18} />
              <span>{isCapturing ? t.loading : t.diseaseCheckTitle}</span>
            </button>
          </div>
        ) : (
          /* Captured Image Preview & Action Controls */
          <div>
            <div
              style={{
                position: 'relative',
                display: 'inline-block',
                borderRadius: '16px',
                overflow: 'hidden',
                border: '3px solid var(--primary-500)',
                boxShadow: 'var(--shadow-lg)',
                maxHeight: '320px',
                width: '100%',
                maxWidth: '460px',
                background: '#000',
              }}
            >
              <img
                src={image.dataUrl}
                alt="Crop leaf"
                style={{ width: '100%', maxHeight: '320px', objectFit: 'contain', display: 'block' }}
              />

              {/* Scanning Overlay Animation when analyzing */}
              {analyzing && (
                <div
                  style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    background: 'rgba(0,0,0,0.65)',
                    backdropFilter: 'blur(2px)',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: 'white',
                    gap: '16px',
                    padding: '20px',
                  }}
                >
                  {/* Scanning line animation */}
                  <div
                    style={{
                      position: 'absolute',
                      top: 0,
                      left: 0,
                      right: 0,
                      height: '3px',
                      background: 'linear-gradient(90deg, transparent, #fbbf24, transparent)',
                      animation: 'scanLine 2s ease-in-out infinite',
                    }}
                  />
                  <style>{`
                    @keyframes scanLine {
                      0% { transform: translateY(0); opacity: 0.3; }
                      50% { transform: translateY(160px); opacity: 1; }
                      100% { transform: translateY(320px); opacity: 0.3; }
                    }
                    @keyframes fadeStep {
                      0% { opacity: 0; transform: translateY(8px); }
                      100% { opacity: 1; transform: translateY(0); }
                    }
                  `}</style>
                  <div
                    className="spinner"
                    style={{
                      width: '40px',
                      height: '40px',
                      borderWidth: '3px',
                      borderColor: '#fbbf24',
                      borderTopColor: 'transparent',
                    }}
                  />

                  {/* Progress steps */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px' }}>
                    <span
                      key={progressStep}
                      style={{
                        fontWeight: 700,
                        fontSize: '1.1rem',
                        textShadow: '0 2px 6px rgba(0,0,0,0.7)',
                        animation: 'fadeStep 0.4s ease-out',
                      }}
                    >
                      {currentSteps[progressStep]}
                    </span>

                    {/* Step indicator dots */}
                    <div style={{ display: 'flex', gap: '6px', marginTop: '6px' }}>
                      {currentSteps.map((_, idx) => (
                        <div
                          key={idx}
                          style={{
                            width: '8px',
                            height: '8px',
                            borderRadius: '50%',
                            background: idx <= progressStep ? '#fbbf24' : 'rgba(255,255,255,0.3)',
                            transition: 'background 0.3s ease',
                            boxShadow: idx <= progressStep ? '0 0 6px rgba(251,191,36,0.6)' : 'none',
                          }}
                        />
                      ))}
                    </div>

                    {/* Progress bar */}
                    <div
                      style={{
                        width: '180px',
                        height: '4px',
                        borderRadius: '2px',
                        background: 'rgba(255,255,255,0.15)',
                        marginTop: '8px',
                        overflow: 'hidden',
                      }}
                    >
                      <div
                        style={{
                          width: `${((progressStep + 1) / currentSteps.length) * 100}%`,
                          height: '100%',
                          borderRadius: '2px',
                          background: 'linear-gradient(90deg, #fbbf24, #f59e0b)',
                          transition: 'width 0.6s ease',
                        }}
                      />
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Action Buttons */}
            <div
              style={{
                marginTop: '18px',
                display: 'flex',
                justifyContent: 'center',
                gap: '12px',
                flexWrap: 'wrap',
              }}
            >
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleCapture}
                disabled={analyzing}
                style={{ minHeight: '44px', display: 'flex', alignItems: 'center', gap: '6px' }}
              >
                <RotateCcw size={16} />
                <span>{t.retakePhoto}</span>
              </button>

              {!result && (
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={analyzeImage}
                  disabled={analyzing}
                  style={{ minHeight: '44px', display: 'flex', alignItems: 'center', gap: '8px' }}
                >
                  <Sparkles size={18} />
                  <span>{analyzing ? t.analyzing : t.analyzeDisease}</span>
                </button>
              )}
            </div>
          </div>
        )}

        {/* Diagnosis Results Section */}
        {result && (
          <div className="diagnosis" style={{ marginTop: '28px', textAlign: 'left' }}>
            {result.status === 'retake_photo' ? (
              <div className="diag-callout warn">
                <AlertTriangle size={24} />
                <div>
                  <strong>{s.retake}</strong>
                  <p>{result.image_quality?.guidance}</p>
                </div>
              </div>
            ) : (
              <>
                <div className={`diag-callout ${result.status === 'healthy' ? 'ok' : 'warn'}`}>
                  {result.status === 'healthy' ? <CheckCircle size={24} /> : <AlertTriangle size={24} />}
                  <div style={{ flex: 1 }}>
                    <span className="diag-kicker">
                      {result.status === 'healthy'
                        ? t.healthyPlant
                        : result.status === 'uncertain'
                          ? s.uncertain
                          : s.likely}
                    </span>
                    <h3 style={{ margin: '2px 0' }}>
                      {[result.crop, result.disease_name].filter(Boolean).join(' — ')}
                    </h3>
                    <small>
                      {s.modelScore}: {pct(result.confidence)}
                    </small>
                  </div>
                  <button type="button" className="btn btn-secondary" onClick={toggleReadAloud}>
                    {isSpeaking ? <VolumeX size={17} /> : <Volume2 size={17} />}
                  </button>
                </div>

                {/* Top-3 possibilities with the classifier's own scores */}
                <h4 className="diag-h">{s.possibilities}</h4>
                <ul className="diag-list">
                  {result.top_causes.map((c) => (
                    <li key={c.label}>
                      <span>{[c.crop, c.disease_name].filter(Boolean).join(' — ')}</span>
                      <span className="diag-bar">
                        <span style={{ width: pct(c.likelihood) }} />
                      </span>
                      <span>{pct(c.likelihood)}</span>
                    </li>
                  ))}
                </ul>

                {result.symptoms && (
                  <>
                    <h4 className="diag-h">
                      <Activity size={16} /> {t.symptoms}
                    </h4>
                    <p className="diag-p">{result.symptoms}</p>
                  </>
                )}

                {result.advice && (
                  <>
                    <h4 className="diag-h">
                      <ShieldCheck size={16} /> {s.advice}
                    </h4>
                    <p className="diag-p" style={{ whiteSpace: 'pre-line' }}>
                      {result.advice}
                    </p>
                  </>
                )}
                {result.status === 'diagnosed' && !result.advice && <p className="diag-p">{s.noBook}</p>}

                {result.follow_up_questions.length > 0 && (
                  <>
                    <h4 className="diag-h">{s.followUp}</h4>
                    <ul className="diag-p">
                      {result.follow_up_questions.map((q) => (
                        <li key={q}>{q}</li>
                      ))}
                    </ul>
                  </>
                )}

                {result.citations.length > 0 && (
                  <div style={{ marginTop: '10px' }}>
                    <button
                      type="button"
                      className="sources-toggle"
                      aria-expanded={showCitations}
                      onClick={() => setShowCitations(!showCitations)}
                    >
                      <BookOpen size={13} /> {t.sourcesTitle} ({result.citations.length})
                      {showCitations ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                    </button>
                    {showCitations &&
                      result.citations.map((c, i) => (
                        <p key={i} className="diag-cite">
                          📖 {c.book}, {t.page} {c.page}: “{c.excerpt}”
                        </p>
                      ))}
                  </div>
                )}

                <p className="diag-note">{result.when_to_consult_expert}</p>
              </>
            )}
            <p className="diag-note">{result.disclaimer}</p>

            <div style={{ marginTop: '20px', textAlign: 'center' }}>
              <button type="button" className="btn btn-secondary" onClick={resetScanner}>
                <RotateCcw size={16} /> {s.again}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
