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
  ShoppingCart,
  ExternalLink
} from 'lucide-react';
import { capturePhoto, type CapturedImage } from '../capacitor/camera';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import { TOKEN_STORAGE_KEY, APP_CLIENT_KEY } from '../services/api';

interface DiseaseCheckProps {
  setCurrentTab?: (tab: string) => void;
}

interface TreatmentStep {
  step_number: number;
  title: string;
  description: string;
  category: string;
}

interface DiseaseCitation {
  book: string;
  page: number;
  excerpt: string;
}

interface DiseaseDetectionResponse {
  crop: string;
  disease_name: string;
  is_healthy: boolean;
  confidence: number;
  severity: string;
  symptoms: string[];
  treatments: TreatmentStep[];
  citations: DiseaseCitation[];
  recommended_products?: any[];
  language: string;
}

export const DiseaseCheck: React.FC<DiseaseCheckProps> = ({ setCurrentTab }) => {
  const { language } = useAuth();
  const t = translations[language];

  const [image, setImage] = useState<CapturedImage | null>(null);
  const [isCapturing, setIsCapturing] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<DiseaseDetectionResponse | null>(null);
  const [showCitations, setShowCitations] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [progressStep, setProgressStep] = useState(0);

  // Animated progress steps during analysis
  const progressSteps: Record<string, string[]> = {
    kn: ['📤 ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಆಗುತ್ತಿದೆ...', '🔍 ಚಿತ್ರದ ಗುಣಮಟ್ಟ ಪರಿಶೀಲನೆ...', '🧠 AI ರೋಗ ವರ್ಗೀಕರಣ...', '📋 ವರದಿ ತಯಾರಿಸಲಾಗುತ್ತಿದೆ...'],
    hi: ['📤 फोटो अपलोड हो रही है...', '🔍 छवि गुणवत्ता जाँच...', '🧠 AI रोग वर्गीकरण...', '📋 रिपोर्ट तैयार हो रही है...'],
    te: ['📤 చిత్రం అప్‌లోడ్ అవుతోంది...', '🔍 చిత్ర నాణ్యత తనిఖీ...', '🧠 AI వ్యాధి వర్గీకరణ...', '📋 నివేదిక తయారవుతోంది...'],
    en: ['📤 Uploading image...', '🔍 Checking image quality...', '🧠 AI disease classification...', '📋 Generating diagnosis report...'],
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
    return () => {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const handleCapture = async () => {
    if (isSpeaking && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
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

  const toggleReadAloud = () => {
    if (!result) return;

    if (isSpeaking) {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
      setIsSpeaking(false);
      return;
    }

    if (!('speechSynthesis' in window)) {
      alert('Speech synthesis is not supported on this browser.');
      return;
    }

    window.speechSynthesis.cancel();

    // Construct spoken text in the selected language
    let speechText = '';
    const treatmentText = result.treatments
      .map((t, idx) => `${idx + 1}. ${t.title}: ${t.description}`)
      .join('. ');

    if (language === 'kn') {
      if (result.is_healthy) {
        speechText = `ಪರಿಶೀಲನೆ ಪೂರ್ಣಗೊಂಡಿದೆ. ಬೆಳೆ: ${result.crop}. ${result.disease_name}. ಸಸ್ಯವು ಆರೋಗ್ಯಕರವಾಗಿದೆ. ಯಾವುದೇ ರೋಗ ಲಕ್ಷಣಗಳಿಲ್ಲ.`;
      } else {
        speechText = `ರೋಗ ಪತ್ತೆಯಾಗಿದೆ! ಬೆಳೆ: ${result.crop}. ರೋಗ: ${result.disease_name}. ತೀವ್ರತೆ: ${result.severity}. ಪ್ರಮುಖ ಲಕ್ಷಣಗಳು: ${result.symptoms.join(', ')}. ವಿಶ್ವವಿದ್ಯಾಲಯ ಶಿಫಾರಸು ಮಾಡಿದ ಚಿಕಿತ್ಸೆಗಳು: ${treatmentText}`;
      }
    } else if (language === 'hi') {
      if (result.is_healthy) {
        speechText = `जांच पूरी हुई। फसल: ${result.crop}. ${result.disease_name}. पौधा पूरी तरह स्वस्थ है।`;
      } else {
        speechText = `बीमारी पाई गई! फसल: ${result.crop}. रोग का नाम: ${result.disease_name}. गंभीरता: ${result.severity}. मुख्य लक्षण: ${result.symptoms.join(', ')}. अनुशंसित उपचार: ${treatmentText}`;
      }
    } else if (language === 'te') {
      if (result.is_healthy) {
        speechText = `పరీక్ష పూర్తయింది. పంట: ${result.crop}. ${result.disease_name}. మొక్క ఆరోగ్యంగా ఉంది.`;
      } else {
        speechText = `తెగులు గుర్తించబడింది! పంట: ${result.crop}. తెగులు పేరు: ${result.disease_name}. తీవ్రత: ${result.severity}. ప్రధాన లక్షణాలు: ${result.symptoms.join(', ')}. నివారణ చర్యలు: ${treatmentText}`;
      }
    } else {
      if (result.is_healthy) {
        speechText = `Analysis complete. Crop: ${result.crop}. ${result.disease_name}. The plant is healthy with no disease symptoms detected.`;
      } else {
        speechText = `Disease detected! Crop: ${result.crop}. Disease: ${result.disease_name}. Severity: ${result.severity}. Symptoms: ${result.symptoms.join(', ')}. Recommended treatments: ${treatmentText}`;
      }
    }

    const utterance = new SpeechSynthesisUtterance(speechText);
    const langCodes: Record<string, string> = {
      kn: 'kn-IN',
      hi: 'hi-IN',
      te: 'te-IN',
      en: 'en-IN',
    };
    utterance.lang = langCodes[language] || 'en-IN';
    utterance.rate = 0.92;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
  };

  const analyzeImage = async () => {
    if (!image) return;
    if (isSpeaking && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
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

      const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v1';
      const token = localStorage.getItem(TOKEN_STORAGE_KEY);
      const headers: Record<string, string> = {
        'X-App-Client-Key': APP_CLIENT_KEY,
      };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      const res = await fetch(`${API_BASE}/disease?language=${language}`, {
        method: 'POST',
        headers,
        body: formData,
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => null);
        throw new Error(errJson?.detail || 'Disease analysis request failed.');
      }

      const data: DiseaseDetectionResponse = await res.json();
      setResult(data);
    } catch (err: any) {
      setError(err?.message || 'Failed to analyze crop leaf. Please try again.');
    } finally {
      setAnalyzing(false);
    }
  };

  const resetScanner = () => {
    if (isSpeaking && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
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
          justifyContent: 'space-between'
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
            <p style={{ margin: '2px 0 0', fontSize: '0.85rem', color: '#fde68a' }}>
              {t.diseaseCheckDesc}
            </p>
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
            gap: '8px'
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
              transition: 'var(--transition-normal)'
            }}
          >
            <div 
              className="brand-icon-box" 
              style={{ 
                margin: '0 auto 16px', 
                width: '64px', 
                height: '64px', 
                background: 'linear-gradient(135deg, #d97706, #b45309)',
                boxShadow: '0 8px 16px rgba(217, 119, 6, 0.25)'
              }}
            >
              <Camera size={32} />
            </div>

            <h3 style={{ fontSize: '1.2rem', marginBottom: '8px', color: 'var(--primary-950)' }}>
              {t.uploadHint}
            </h3>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', maxWidth: '420px', margin: '0 auto 20px' }}>
              Take a close-up photo of the affected leaf in good lighting for high-accuracy diagnostic identification.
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
                background: '#000'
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
                    padding: '20px'
                  }}
                >
                  {/* Scanning line animation */}
                  <div style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    right: 0,
                    height: '3px',
                    background: 'linear-gradient(90deg, transparent, #fbbf24, transparent)',
                    animation: 'scanLine 2s ease-in-out infinite',
                  }} />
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
                  <div className="spinner" style={{ width: '40px', height: '40px', borderWidth: '3px', borderColor: '#fbbf24', borderTopColor: 'transparent' }} />
                  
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
                        <div key={idx} style={{
                          width: '8px',
                          height: '8px',
                          borderRadius: '50%',
                          background: idx <= progressStep ? '#fbbf24' : 'rgba(255,255,255,0.3)',
                          transition: 'background 0.3s ease',
                          boxShadow: idx <= progressStep ? '0 0 6px rgba(251,191,36,0.6)' : 'none',
                        }} />
                      ))}
                    </div>
                    
                    {/* Progress bar */}
                    <div style={{
                      width: '180px',
                      height: '4px',
                      borderRadius: '2px',
                      background: 'rgba(255,255,255,0.15)',
                      marginTop: '8px',
                      overflow: 'hidden',
                    }}>
                      <div style={{
                        width: `${((progressStep + 1) / currentSteps.length) * 100}%`,
                        height: '100%',
                        borderRadius: '2px',
                        background: 'linear-gradient(90deg, #fbbf24, #f59e0b)',
                        transition: 'width 0.6s ease',
                      }} />
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Action Buttons */}
            <div style={{ marginTop: '18px', display: 'flex', justifyContent: 'center', gap: '12px', flexWrap: 'wrap' }}>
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
          <div style={{ marginTop: '28px', textAlign: 'left', borderTop: '1px solid var(--border-color)', paddingTop: '24px' }}>
            {/* Health Status Callout */}
            <div 
              style={{
                padding: '20px',
                borderRadius: '16px',
                background: result.is_healthy ? 'linear-gradient(135deg, #ecfdf5, #d1fae5)' : 'linear-gradient(135deg, #fef2f2, #fee2e2)',
                border: `1.5px solid ${result.is_healthy ? '#34d399' : '#f87171'}`,
                marginBottom: '20px'
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px', flexWrap: 'wrap', gap: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  {result.is_healthy ? (
                    <CheckCircle size={28} color="#059669" />
                  ) : (
                    <AlertTriangle size={28} color="#dc2626" />
                  )}
                  <div>
                    <span style={{ fontSize: '0.8rem', fontWeight: 700, textTransform: 'uppercase', color: result.is_healthy ? '#065f46' : '#991b1b' }}>
                      {result.is_healthy ? t.healthyPlant : t.diseaseDetected}
                    </span>
                    <h3 style={{ margin: 0, fontSize: '1.35rem', fontWeight: 800, color: 'var(--text-main)' }}>
                      {result.crop} — {result.disease_name}
                    </h3>
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
                  <button 
                    type="button"
                    onClick={toggleReadAloud}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      padding: '8px 16px',
                      borderRadius: '20px',
                      border: 'none',
                      background: isSpeaking ? '#dc2626' : (result.is_healthy ? '#059669' : '#b45309'),
                      color: 'white',
                      cursor: 'pointer',
                      fontWeight: 700,
                      fontSize: '0.88rem',
                      boxShadow: '0 2px 8px rgba(0,0,0,0.18)',
                      transition: 'all 0.2s ease',
                    }}
                    title="Listen to diagnosis and treatment in native speech"
                  >
                    {isSpeaking ? <VolumeX size={17} /> : <Volume2 size={17} />}
                    <span>
                      {isSpeaking 
                        ? (language === 'kn' ? 'ನಿಲ್ಲಿಸಿ' : language === 'hi' ? 'रोकें' : language === 'te' ? 'ఆపండి' : 'Stop Audio') 
                        : (language === 'kn' ? 'ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ 🔊' : language === 'hi' ? 'आवाज़ में सुनें 🔊' : language === 'te' ? 'వినండి 🔊' : 'Listen 🔊')}
                    </span>
                  </button>

                  <div style={{ textAlign: 'right' }}>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)' }}>
                      {t.confidence}
                    </span>
                    <div style={{ fontSize: '1.25rem', fontWeight: 800, color: result.is_healthy ? '#059669' : '#dc2626' }}>
                      {Math.round(result.confidence * 100)}%
                    </div>
                  </div>
                </div>
              </div>

              {/* Confidence Meter */}
              <div style={{ height: '8px', width: '100%', background: 'rgba(0,0,0,0.08)', borderRadius: '4px', overflow: 'hidden' }}>
                <div 
                  style={{ 
                    height: '100%', 
                    width: `${Math.round(result.confidence * 100)}%`, 
                    background: result.is_healthy ? '#10b981' : '#ef4444',
                    borderRadius: '4px' 
                  }} 
                />
              </div>
            </div>

            {/* Observed Symptoms */}
            {result.symptoms && result.symptoms.length > 0 && (
              <div style={{ marginBottom: '24px' }}>
                <h4 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '10px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Activity size={18} color="var(--primary-700)" />
                  <span>{t.symptoms}</span>
                </h4>
                <ul style={{ margin: 0, paddingLeft: '20px', lineHeight: 1.6, color: 'var(--text-main)', fontSize: '0.95rem' }}>
                  {result.symptoms.map((sym, sIdx) => (
                    <li key={sIdx} style={{ marginBottom: '6px' }}>{sym}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Treatment Protocol Steps */}
            <div style={{ marginBottom: '24px' }}>
              <h4 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <ShieldCheck size={18} color="var(--primary-700)" />
                <span>{t.treatmentProtocol}</span>
              </h4>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {result.treatments.map((step) => {
                  const isOrganic = step.category === 'organic';
                  const isChemical = step.category === 'chemical';

                  return (
                    <div 
                      key={step.step_number}
                      style={{
                        padding: '16px',
                        borderRadius: '12px',
                        background: 'white',
                        border: '1px solid var(--border-color)',
                        boxShadow: 'var(--shadow-sm)'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span 
                            style={{ 
                              width: '24px', 
                              height: '24px', 
                              borderRadius: '50%', 
                              background: 'var(--primary-100)', 
                              color: 'var(--primary-800)',
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              fontSize: '0.8rem',
                              fontWeight: 700
                            }}
                          >
                            {step.step_number}
                          </span>
                          <h5 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700 }}>
                            {step.title}
                          </h5>
                        </div>

                        <span 
                          style={{ 
                            fontSize: '0.72rem', 
                            fontWeight: 700, 
                            padding: '3px 8px', 
                            borderRadius: '6px',
                            background: isOrganic ? '#ecfdf5' : isChemical ? '#fef3c7' : '#f1f5f9',
                            color: isOrganic ? '#065f46' : isChemical ? '#92400e' : '#334155'
                          }}
                        >
                          {isOrganic ? t.organicRemedy : isChemical ? t.chemicalSpray : t.culturalPractices}
                        </span>
                      </div>

                      <p style={{ margin: '6px 0 0 32px', fontSize: '0.9rem', lineHeight: 1.55, color: 'var(--text-muted)' }}>
                        {step.description}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Direct Commercial & Bio Products with Online Store Links */}
            {result.recommended_products && result.recommended_products.length > 0 && (
              <div style={{ marginBottom: '24px' }}>
                <h4 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px', color: '#1e293b' }}>
                  <ShoppingCart size={18} color="var(--primary-700)" />
                  <span>
                    {language === 'kn' ? 'ಶಿಫಾರಸು ಮಾಡಿದ ಔಷಧಿಗಳು ಮತ್ತು ನೇರ ಖರೀದಿ ಲಿಂಕ್‌ಗಳು' :
                     language === 'hi' ? 'अनुशंसित कृषि दवाएं और ऑनलाइन खरीद लिंक' :
                     language === 'te' ? 'సిఫార్సు చేయబడిన మందులు మరియు కొనుగోలు లింకులు' :
                     'Verified Agricultural Inputs & Online Purchase Stores'}
                  </span>
                </h4>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  {result.recommended_products.map((prod: any, pIdx: number) => (
                    <div
                      key={pIdx}
                      style={{
                        padding: '16px',
                        borderRadius: '12px',
                        background: '#ffffff',
                        border: '1.5px solid #e2e8f0',
                        boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
                        position: 'relative'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
                        <div>
                          <span style={{ fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', padding: '3px 8px', borderRadius: '4px', background: prod.category?.includes('organic') ? '#ecfdf5' : '#eff6ff', color: prod.category?.includes('organic') ? '#047857' : '#1d4ed8', marginRight: '8px' }}>
                            {prod.category?.includes('organic') ? '🌱 Bio / Organic' : '🔬 Certified Formulation'}
                          </span>
                          <h5 style={{ margin: '6px 0 2px 0', fontSize: '1.02rem', fontWeight: 700, color: '#0f172a' }}>
                            {prod.name}
                          </h5>
                        </div>
                        {prod.approx_price && (
                          <span style={{ fontSize: '0.9rem', fontWeight: 700, color: '#16a34a', background: '#f0fdf4', padding: '4px 10px', borderRadius: '8px', border: '1px solid #bbf7d0' }}>
                            {prod.approx_price}
                          </span>
                        )}
                      </div>

                      {prod.dosage && (
                        <div style={{ fontSize: '0.86rem', color: '#475569', marginBottom: '8px', background: '#f8fafc', padding: '6px 10px', borderRadius: '6px' }}>
                          <strong style={{ color: '#334155' }}>
                            {language === 'kn' ? 'ಬಳಕೆಯ ಪ್ರಮಾಣ: ' : language === 'hi' ? 'मात्रा व छिड़काव: ' : language === 'te' ? 'మోతాదు: ' : 'Dosage: '}
                          </strong>
                          {prod.dosage}
                        </div>
                      )}

                      {prod.description && (
                        <p style={{ margin: '0 0 12px 0', fontSize: '0.85rem', color: '#64748b', lineHeight: 1.5 }}>
                          {prod.description}
                        </p>
                      )}

                      {/* Store Links */}
                      {prod.store_links && prod.store_links.length > 0 && (
                        <div>
                          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#64748b', marginBottom: '6px', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                            {language === 'kn' ? 'ಆನ್‌ಲೈನ್ ಹಾಗೂ ಸರ್ಕಾರಿ ಕೇಂದ್ರಗಳು:' : language === 'hi' ? 'ऑनलाइन व सरकारी केंद्र:' : language === 'te' ? 'ఆన్‌లైన్ మరియు ప్రభుత్వ కేంద్రాలు:' : 'Available via Stores & Govt Portals:'}
                          </div>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                            {prod.store_links.map((link: any, lIdx: number) => (
                              <a
                                key={lIdx}
                                href={link.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                style={{
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '5px',
                                  padding: '5px 11px',
                                  borderRadius: '6px',
                                  fontSize: '0.78rem',
                                  fontWeight: 600,
                                  textDecoration: 'none',
                                  background: link.is_official_govt ? '#fef3c7' : '#f1f5f9',
                                  color: link.is_official_govt ? '#92400e' : '#334155',
                                  border: link.is_official_govt ? '1px solid #fde68a' : '1px solid #cbd5e1',
                                  transition: 'all 0.2s ease'
                                }}
                              >
                                <span>{link.badge_label || link.store_name}</span>
                                <ExternalLink size={12} />
                              </a>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Collapsible Verified Book Citations */}
            {result.citations && result.citations.length > 0 && (
              <div 
                style={{ 
                  borderRadius: '12px', 
                  border: '1.5px solid var(--primary-200)', 
                  background: 'var(--primary-50)',
                  overflow: 'hidden' 
                }}
              >
                <button
                  type="button"
                  onClick={() => setShowCitations(!showCitations)}
                  style={{
                    width: '100%',
                    padding: '12px 16px',
                    background: 'transparent',
                    border: 'none',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    fontWeight: 700,
                    color: 'var(--primary-900)'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <BookOpen size={18} color="var(--primary-700)" />
                    <span>{t.sourcesTitle} ({result.citations.length})</span>
                  </div>
                  {showCitations ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                </button>

                {showCitations && (
                  <div style={{ padding: '0 16px 16px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    {result.citations.map((cite, cIdx) => (
                      <div 
                        key={cIdx} 
                        style={{ 
                          padding: '12px', 
                          background: 'white', 
                          borderRadius: '8px', 
                          border: '1px solid var(--primary-100)',
                          fontSize: '0.85rem'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                          <span style={{ fontWeight: 700, color: 'var(--primary-800)' }}>
                            📖 {cite.book}
                          </span>
                          <span style={{ background: 'var(--secondary-100)', color: 'var(--secondary-900)', padding: '2px 8px', borderRadius: 'var(--radius-full)', fontSize: '0.75rem', fontWeight: 600 }}>
                            {t.page} {cite.page}
                          </span>
                        </div>
                        <p style={{ margin: 0, color: 'var(--text-muted)', fontStyle: 'italic', lineHeight: 1.5 }}>
                          "{cite.excerpt}"
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div style={{ marginTop: '24px', textAlign: 'center' }}>
              <button 
                type="button" 
                className="btn btn-secondary" 
                onClick={resetScanner}
                style={{ minHeight: '44px' }}
              >
                Scan Another Leaf
              </button>
            </div>

            {setCurrentTab && (
              <div 
                style={{ 
                  marginTop: '16px', 
                  padding: '12px 16px', 
                  borderRadius: '12px', 
                  background: 'linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%)', 
                  border: '1px solid #86efac',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '12px'
                }}
              >
                <div>
                  <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#166534' }}>
                    {language === 'kn' ? 'ಖಾಲಿ ಜಮೀನು ಹೊಂದಿದ್ದೀರಾ?' : language === 'hi' ? 'क्या आपके पास खाली जमीन है?' : language === 'te' ? 'ఖాళీ భూమి ఉందా?' : 'Have Barren or Empty Land?'}
                  </div>
                  <div style={{ fontSize: '0.8rem', color: '#15803d' }}>
                    {language === 'kn' ? 'ಸ್ಮಾರ್ಟ್ ಲ್ಯಾಂಡ್ ಪ್ಲಾನರ್ ಮೂಲಕ ಬೆಳೆ ಮತ್ತು ಲಾಭವನ್ನು ಸಿಮ್ಯುಲೇಟ್ ಮಾಡಿ' : language === 'hi' ? 'स्मार्ट लैंड प्लानर से फसल व मुनाफा सिमुलेट करें' : language === 'te' ? 'స్మార్ట్ ల్యాండ్ ప్లానర్ ద్వారా పంటలను అనుకరించండి' : 'Simulate thriving crops & sowing blueprints in 1 click'}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setCurrentTab('land')}
                  className="btn btn-primary"
                  style={{ fontSize: '0.82rem', padding: '6px 14px', whiteSpace: 'nowrap' }}
                >
                  {language === 'kn' ? 'ಭೂಮಿ ಪ್ಲಾನರ್' : language === 'hi' ? 'लैंड प्लानर' : language === 'te' ? 'ల్యాండ్ ప్లానర్' : 'Land Planner'} →
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
