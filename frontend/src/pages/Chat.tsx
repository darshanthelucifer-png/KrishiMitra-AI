import React, { useState, useRef, useEffect } from 'react';
import { 
  Send, 
  BookOpen, 
  Volume2, 
  VolumeX, 
  Copy, 
  Check, 
  Sparkles, 
  ChevronDown, 
  ChevronUp, 
  HelpCircle,
  ShieldCheck,
  Mic,
  MicOff,
  Camera,
  ShoppingCart,
  ExternalLink,
  Globe,
  Layers,
  X,
  RefreshCw,
  Store,
  TrendingUp,
  TrendingDown
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import { api, TOKEN_STORAGE_KEY, APP_CLIENT_KEY } from '../services/api';
import { voiceService } from '../services/voiceService';
import { capturePhoto } from '../capacitor/camera';

interface Citation {
  book: string;
  page: number;
  excerpt: string;
  score?: number;
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  imageUrl?: string;
  citations?: Citation[];
  recommendedProducts?: any[];
  webSources?: any[];
  mandiData?: any;
  modelUsed?: string;
  sourcesFound?: boolean;
  timestamp: Date;
}

interface ChatResponse {
  answer: string;
  citations: Citation[];
  language: string;
  sources_found: boolean;
  model_used: string;
  recommended_products?: any[];
  web_sources?: any[];
  mandi_data?: any;
}

interface ChatProps {
  setCurrentTab?: (tab: string) => void;
}

export const Chat: React.FC<ChatProps> = ({ setCurrentTab }) => {
  const { language } = useAuth();
  const t = translations[language];

  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: t.groundedDisclaimer + ' 🌾 ' + t.askAiDesc + '.',
      sourcesFound: true,
      timestamp: new Date(),
    }
  ]);

  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [speakingId, setSpeakingId] = useState<string | null>(null);
  const [expandedCitations, setExpandedCitations] = useState<Record<string, boolean>>({});
  const [isRecording, setIsRecording] = useState(false);
  const [audioProcessing, setAudioProcessing] = useState(false);

  // Siri / ChatGPT Voice Assistant Mode State
  const [isVoiceMode, setIsVoiceMode] = useState<boolean>(false);
  const [voiceStatus, setVoiceStatus] = useState<'idle' | 'listening' | 'thinking' | 'speaking'>('idle');
  const [liveTranscript, setLiveTranscript] = useState<string>('');

  const recognitionRef = useRef<any>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioPlayerRef = useRef<HTMLAudioElement | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Auto-scroll on new message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading, audioProcessing]);

  // Clean up speech synthesis & audio player when unmounting
  useEffect(() => {
    return () => {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
      if (audioPlayerRef.current) {
        audioPlayerRef.current.pause();
      }
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // ignore
        }
      }
    };
  }, []);

  const toggleCitation = (msgId: string) => {
    setExpandedCitations(prev => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  const handleCopy = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  // Speak text aloud using SpeechSynthesis with Indic localization
  const speakTextAloud = (rawText: string) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();

    // Remove markdown symbols (asterisks, hashtags, bullets, URLs) for silky smooth voice output
    const cleanText = rawText
      .replace(/[*#_`]/g, '')
      .replace(/https?:\/\/\S+/g, '')
      .replace(/•/g, ', ')
      .slice(0, 480);

    const utterance = new SpeechSynthesisUtterance(cleanText);
    const langCodes: Record<string, string> = {
      kn: 'kn-IN',
      hi: 'hi-IN',
      te: 'te-IN',
      en: 'en-IN'
    };
    utterance.lang = langCodes[language] || 'en-IN';
    utterance.rate = 0.93;
    utterance.pitch = 1.02;

    utterance.onstart = () => {
      setVoiceStatus('speaking');
    };
    utterance.onend = () => {
      setVoiceStatus('idle');
      setSpeakingId(null);
    };
    utterance.onerror = () => {
      setVoiceStatus('idle');
      setSpeakingId(null);
    };

    window.speechSynthesis.speak(utterance);
  };

  const handleSpeak = async (id: string, text: string) => {
    if (speakingId === id) {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
      if (audioPlayerRef.current) {
        audioPlayerRef.current.pause();
      }
      setSpeakingId(null);
      setVoiceStatus('idle');
      return;
    }

    setSpeakingId(id);
    speakTextAloud(text);
  };

  // Real-time Web Speech Recognition (Google / Chrome / Android / Safari native speech)
  const startSpeechRecognition = (openModal = false) => {
    if (openModal) {
      setIsVoiceMode(true);
    }
    setVoiceStatus('listening');
    setLiveTranscript('');

    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (SpeechRec) {
      try {
        if (recognitionRef.current) {
          try { recognitionRef.current.abort(); } catch {}
        }

        const recognition = new SpeechRec();
        recognitionRef.current = recognition;

        const langCodes: Record<string, string> = {
          kn: 'kn-IN',
          hi: 'hi-IN',
          te: 'te-IN',
          en: 'en-IN'
        };
        recognition.lang = langCodes[language] || 'en-IN';
        recognition.continuous = false;
        recognition.interimResults = true;

        recognition.onstart = () => {
          setIsRecording(true);
          setVoiceStatus('listening');
        };

        recognition.onresult = (event: any) => {
          let current = '';
          for (let i = 0; i < event.results.length; i++) {
            current += event.results[i][0].transcript;
          }
          if (current) {
            setQuery(current);
            setLiveTranscript(current);
          }
        };

        recognition.onerror = (event: any) => {
          console.warn('SpeechRecognition notice:', event.error);
          setIsRecording(false);
          if (event.error !== 'no-speech') {
            setVoiceStatus('idle');
          }
        };

        recognition.onend = () => {
          setIsRecording(false);
          const finalCandidate = liveTranscript.trim() || query.trim();
          if (finalCandidate) {
            submitQuery(finalCandidate, true);
          } else {
            setVoiceStatus('idle');
          }
        };

        recognition.start();
        return;
      } catch (err) {
        console.warn('SpeechRecognition failed, falling back to MediaRecorder:', err);
      }
    }

    // Fallback: MediaRecorder stream
    startMediaRecorderFallback();
  };

  const stopSpeechRecognition = () => {
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch {}
    }
    if (mediaRecorderRef.current && isRecording) {
      try { mediaRecorderRef.current.stop(); } catch {}
    }
    setIsRecording(false);
  };

  const startMediaRecorderFallback = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        stream.getTracks().forEach(track => track.stop());
        await processVoiceBlob(audioBlob);
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch {
      alert('Microphone access denied or not available. Please allow microphone permissions.');
      setVoiceStatus('idle');
    }
  };

  const processVoiceBlob = async (audioBlob: Blob) => {
    setAudioProcessing(true);
    setLoading(true);
    setVoiceStatus('thinking');
    try {
      const resp = await voiceService.voiceQuery(audioBlob, language);
      
      const userMsg: Message = {
        id: Date.now().toString(),
        role: 'user',
        content: resp.transcription || '🎙️ ' + t.voiceInput,
        timestamp: new Date(),
      };

      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: resp.answer,
        citations: resp.citations,
        recommendedProducts: (resp as any).recommended_products,
        webSources: (resp as any).web_sources,
        mandiData: (resp as any).mandi_data,
        sourcesFound: resp.sources_found,
        modelUsed: `${resp.model_stt} + ${resp.model_tts}`,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, userMsg, assistantMsg]);
      if (resp.citations && resp.citations.length > 0) {
        setExpandedCitations(prev => ({ ...prev, [assistantMsg.id]: true }));
      }

      speakTextAloud(resp.answer);
    } catch (err: any) {
      alert(err.message || 'Voice recognition error');
      setVoiceStatus('idle');
    } finally {
      setAudioProcessing(false);
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  };

  const submitQuery = async (queryText: string, autoSpeak = false) => {
    const text = queryText.trim();
    if (!text || loading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: text,
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setQuery('');
    setLoading(true);
    if (autoSpeak || isVoiceMode) {
      setVoiceStatus('thinking');
    }

    try {
      const resp = await api.post<ChatResponse>('chat', {
        query: text,
        language,
        n_results: 3
      });

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: resp.answer,
        citations: resp.citations,
        recommendedProducts: resp.recommended_products,
        webSources: resp.web_sources,
        mandiData: resp.mandi_data,
        sourcesFound: resp.sources_found,
        modelUsed: resp.model_used,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);

      // Auto-expand citations if sources found
      if (resp.citations && resp.citations.length > 0) {
        setExpandedCitations(prev => ({ ...prev, [assistantMessage.id]: true }));
      }

      // If user invoked speech or in Siri voice mode, speak answer automatically!
      if (autoSpeak || isVoiceMode) {
        speakTextAloud(resp.answer);
      }
    } catch (err: any) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: err?.message || 'Error communicating with KrishiMitra AI. Please check your network.',
        sourcesFound: false,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
      setVoiceStatus('idle');
    } finally {
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  };

  const handleAttachPhoto = async () => {
    try {
      const captured = await capturePhoto();
      if (!captured?.dataUrl) return;

      const userMsgId = 'user-' + Date.now();
      const userText = language === 'kn' 
        ? 'ನನ್ನ ಬೆಳೆಯ ಎಲೆಯ ಫೋಟೋವನ್ನು ವಿಶ್ಲೇಷಿಸಿ ರೋಗ ಪತ್ತೆಹಚ್ಚಿ' 
        : language === 'hi' 
        ? 'मेरी फसल की पत्ती की जांच करके बीमारी बताएं' 
        : language === 'te' 
        ? 'నా పంట ఆకును విశ్లేషించి తెగులును గుర్తించండి' 
        : 'Please analyze this crop leaf for diseases and suggest treatments';

      setMessages(prev => [
        ...prev,
        {
          id: userMsgId,
          role: 'user',
          content: userText,
          imageUrl: captured.dataUrl,
          timestamp: new Date(),
        }
      ]);

      setLoading(true);

      const formData = new FormData();
      const uploadName = captured.fileName || 'leaf.jpg';
      if (captured.blob) {
        formData.append('file', captured.blob, uploadName);
      } else {
        const fetchRes = await fetch(captured.dataUrl);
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
        throw new Error('Disease analysis failed.');
      }

      const data = await res.json();
      const isHealthy = data.is_healthy;

      let answerText = '';
      if (language === 'kn') {
        answerText = isHealthy
          ? `✅ **ಪರಿಶೀಲನೆ ಪೂರ್ಣಗೊಂಡಿದೆ - ಆರೋಗ್ಯಕರ ಬೆಳೆ!**\n\n🌾 ಬೆಳೆ: **${data.crop}**\n🔍 ಸ್ಥಿತಿ: **${data.disease_name}**\n📊 ನಿಖರತೆ: **${Math.round(data.confidence * 100)}%**\n\nಎಲೆಯು ನೈಸರ್ಗಿಕ ಹಸಿರು ಬಣ್ಣವನ್ನು ಹೊಂದಿದ್ದು, ಯಾವುದೇ ಶಿಲೀಂಧ್ರ ಅಥವಾ ಕೀಟ ರೋಗದ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ.`
          : `⚠️ **ರೋಗ ಪತ್ತೆಯಾಗಿದೆ!**\n\n🌾 ಬೆಳೆ: **${data.crop}**\n🔬 ರೋಗದ ಹೆಸರು: **${data.disease_name}**\n🚨 ತೀವ್ರತೆ: **${data.severity.toUpperCase()}**\n📊 ನಿಖರತೆ: **${Math.round(data.confidence * 100)}%**\n\n**ಪ್ರಮುಖ ಲಕ್ಷಣಗಳು:**\n${data.symptoms.map((s: string) => '• ' + s).join('\n')}\n\n**ವಿಶ್ವವಿದ್ಯಾಲಯ ಶಿಫಾರಸು ಮಾಡಿದ ಚಿಕಿತ್ಸೆಗಳು:**\n${data.treatments.map((t: any, i: number) => `${i + 1}. **${t.title}** (${t.category}): ${t.description}`).join('\n')}`;
      } else if (language === 'hi') {
        answerText = isHealthy
          ? `✅ **जांच पूरी हुई - स्वस्थ फसल!**\n\n🌾 फसल: **${data.crop}**\n🔍 स्थिति: **${data.disease_name}**\n📊 सटीकता: **${Math.round(data.confidence * 100)}%**\n\nपत्तियां पूरी तरह स्वस्थ हैं, कोई फफूंद या बीमारी नहीं पाई गई।`
          : `⚠️ **बीमारी की पहचान हुई!**\n\n🌾 फसल: **${data.crop}**\n🔬 रोग: **${data.disease_name}**\n🚨 गंभीरता: **${data.severity.toUpperCase()}**\n📊 सटीकता: **${Math.round(data.confidence * 100)}%**\n\n**प्रमुख लक्षण:**\n${data.symptoms.map((s: string) => '• ' + s).join('\n')}\n\n**अनुशंसित उपचार:**\n${data.treatments.map((t: any, i: number) => `${i + 1}. **${t.title}** (${t.category}): ${t.description}`).join('\n')}`;
      } else if (language === 'te') {
        answerText = isHealthy
          ? `✅ **పరీక్ష పూర్తయింది - ఆరోగ్యకరమైన పంట!**\n\n🌾 పంట: **${data.crop}**\n🔍 స్థితి: **${data.disease_name}**\n📊 ఖచ్చితత్వం: **${Math.round(data.confidence * 100)}%**\n\nఎటువంటి తెగులు లేదా వ్యాధి లక్షణాలు లేవు.`
          : `⚠️ **తెగులు గుర్తించబడింది!**\n\n🌾 పంట: **${data.crop}**\n🔬 తెగులు పేరు: **${data.disease_name}**\n🚨 తీవ్రత: **${data.severity.toUpperCase()}**\n📊 ఖచ్చితత్వం: **${Math.round(data.confidence * 100)}%**\n\n**ప్రధాన లక్షణాలు:**\n${data.symptoms.map((s: string) => '• ' + s).join('\n')}\n\n**నివారణ చర్యలు:**\n${data.treatments.map((t: any, i: number) => `${i + 1}. **${t.title}** (${t.category}): ${t.description}`).join('\n')}`;
      } else {
        answerText = isHealthy
          ? `✅ **Crop Leaf Analysis Complete - Healthy Plant!**\n\n🌾 Crop: **${data.crop}**\n🔍 Status: **${data.disease_name}**\n📊 Confidence: **${Math.round(data.confidence * 100)}%**\n\nThe leaf exhibits normal chlorophyll density and healthy vegetative tissue. No fungal lesions or insect pathologies were detected.`
          : `⚠️ **Plant Disease Detected!**\n\n🌾 Crop: **${data.crop}**\n🔬 Pathology: **${data.disease_name}**\n🚨 Severity: **${data.severity.toUpperCase()}**\n📊 Confidence: **${Math.round(data.confidence * 100)}%**\n\n**Observed Symptoms:**\n${data.symptoms.map((s: string) => '• ' + s).join('\n')}\n\n**University-Recommended Treatments:**\n${data.treatments.map((t: any, i: number) => `${i + 1}. **${t.title}** (${t.category}): ${t.description}`).join('\n')}`;
      }

      const assistantMsgId = 'assistant-' + Date.now();
      const assistantMsg: Message = {
        id: assistantMsgId,
        role: 'assistant',
        content: answerText,
        citations: data.citations || [],
        recommendedProducts: data.recommended_products,
        modelUsed: 'vision-leaf-diagnostics',
        sourcesFound: true,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMsg]);
      if (data.citations && data.citations.length > 0) {
        setExpandedCitations(prev => ({ ...prev, [assistantMsgId]: true }));
      }
    } catch (err: any) {
      setMessages(prev => [
        ...prev,
        {
          id: 'error-' + Date.now(),
          role: 'assistant',
          content: language === 'kn' ? 'ಕ್ಷಮಿಸಿ, ಎಲೆಯ ಫೋಟೋವನ್ನು ವಿಶ್ಲೇಷಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾದ ಫೋಟೋವನ್ನು ಮತ್ತೆ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.' : 'Sorry, could not analyze the leaf image. Please try uploading a clearer photo.',
          sourcesFound: false,
          timestamp: new Date(),
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    submitQuery(query);
  };

  const sampleQuestions = [
    language === 'kn' ? 'ದಾವಣಗೆರೆ ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ರಾಗಿ ಬೆಲೆ ಎಷ್ಟು?' : language === 'hi' ? 'कोलार मंडी में टमाटर का भाव क्या है?' : language === 'te' ? 'గుంటూరు మార్కెట్లో మిరప ధర ఎంత?' : 'What is the APMC price of cotton in Raichur?',
    language === 'kn' ? 'ಟೊಮೆಟೊ ಎಲೆ ಮುದುರು ರೋಗಕ್ಕೆ ಏನು ಔಷಧ?' : language === 'hi' ? 'टमाटर के मरोड़िया रोग की दवा क्या है?' : language === 'te' ? 'టమోటా ఆకు ముడత నివారణ ఏమిటి?' : 'What is the remedy for tomato leaf curl?',
    language === 'kn' ? 'ಮೆಣಸಿನಕಾಯಿ ಮುರಡ ರೋಗ ನಿವಾರಣೆ ಹೇಗೆ?' : language === 'hi' ? 'मिर्च में थ्रिप्स और मरोड़िया का उपाय' : language === 'te' ? 'మిరపలో తామర పురుగుల నివారణ చర్యలు' : 'How to control chilli thrips & murda?',
    language === 'kn' ? 'ಹತ್ತಿಯ ಕಾಯಿಕೊರಕ ಹುಳು ನಿಯಂತ್ರಣ ಹೇಗೆ?' : language === 'hi' ? 'कपास की गुलाबी सुंडी का नियंत्रण' : language === 'te' ? 'పత్తిలో గులాబీ రంగు పురుగు నివారణ' : 'Pink bollworm control in cotton',
    t.sampleQuestion2
  ];

  return (
    <div style={{ maxWidth: '850px', margin: '0 auto', display: 'flex', flexDirection: 'column', height: 'calc(100vh - 120px)', position: 'relative' }}>
      
      {/* Siri / ChatGPT Voice Assistant Modal */}
      {isVoiceMode && (
        <div 
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            zIndex: 999,
            background: 'linear-gradient(180deg, rgba(5, 46, 22, 0.96) 0%, rgba(15, 23, 42, 0.98) 100%)',
            backdropFilter: 'blur(24px)',
            borderRadius: '16px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '24px 20px',
            color: 'white',
            boxShadow: '0 20px 50px rgba(0,0,0,0.5)',
            border: '1.5px solid rgba(52, 211, 153, 0.3)'
          }}
        >
          {/* Modal Header */}
          <div style={{ width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span className="badge badge-gold" style={{ background: 'rgba(245, 158, 11, 0.25)', color: '#fef3c7' }}>
                🎙️ SIRI / CHATGPT VOICE
              </span>
              <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                {language.toUpperCase()}
              </span>
            </div>

            <button
              type="button"
              onClick={() => {
                setIsVoiceMode(false);
                if ('speechSynthesis' in window) window.speechSynthesis.cancel();
                stopSpeechRecognition();
                setVoiceStatus('idle');
              }}
              style={{
                background: 'rgba(255,255,255,0.1)',
                border: 'none',
                color: 'white',
                borderRadius: '50%',
                width: '36px',
                height: '36px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer'
              }}
            >
              <X size={20} />
            </button>
          </div>

          {/* Center 3D Voice Orb */}
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', margin: 'auto 0' }}>
            <div 
              style={{ position: 'relative', cursor: 'pointer' }}
              onClick={() => {
                if (voiceStatus === 'listening') {
                  stopSpeechRecognition();
                } else if (voiceStatus === 'speaking') {
                  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
                  setVoiceStatus('idle');
                } else {
                  startSpeechRecognition(false);
                }
              }}
            >
              {voiceStatus === 'listening' && (
                <>
                  <div className="siri-pulse-ring" />
                  <div className="siri-pulse-ring-2" />
                </>
              )}
              {voiceStatus === 'speaking' && (
                <div className="siri-pulse-ring" style={{ borderColor: 'rgba(74, 222, 128, 0.6)' }} />
              )}

              <div className={`siri-orb-sphere ${voiceStatus}`}>
                {voiceStatus === 'listening' ? (
                  <Mic size={48} color="white" />
                ) : voiceStatus === 'thinking' ? (
                  <RefreshCw size={44} color="white" style={{ animation: 'siriRotate 1.5s linear infinite' }} />
                ) : voiceStatus === 'speaking' ? (
                  <Volume2 size={48} color="white" />
                ) : (
                  <Sparkles size={46} color="#dcfce7" />
                )}
              </div>
            </div>

            {/* Status Heading */}
            <div style={{ marginTop: '28px', textAlign: 'center' }}>
              <h3 style={{ fontSize: '1.35rem', fontWeight: 700, margin: '0 0 6px 0', color: voiceStatus === 'listening' ? '#60a5fa' : voiceStatus === 'thinking' ? '#fbbf24' : voiceStatus === 'speaking' ? '#4ade80' : '#f1f5f9' }}>
                {voiceStatus === 'listening'
                  ? (language === 'kn' ? 'ಕೇಳಿಸಿಕೊಳ್ಳುತ್ತಿದೆ... ಮಾತನಾಡಿ' : language === 'hi' ? 'सुन रहे हैं... बोलिए' : language === 'te' ? 'వింటున్నాము... మాట్లాడండి' : 'Listening... Speak now')
                  : voiceStatus === 'thinking'
                  ? (language === 'kn' ? 'ಕೃಷಿ ತಜ್ಞರ ವಿಶ್ಲೇಷಣೆ...' : language === 'hi' ? 'कृषि विशेषज्ञ विश्लेषण...' : language === 'te' ? 'విశ్లేషిస్తోంది...' : 'Agronomist Analyzing...')
                  : voiceStatus === 'speaking'
                  ? (language === 'kn' ? 'ಉತ್ತರಿಸುತ್ತಿದೆ...' : language === 'hi' ? 'उत्तर दे रहे हैं...' : language === 'te' ? 'సమాధానం ఇస్తోంది...' : 'Speaking Answer...')
                  : (language === 'kn' ? 'ಮುಟ್ಟಿ ಮಾತನಾಡಿ (Tap Orb to Speak)' : language === 'hi' ? 'बोलने के लिए टैप करें' : language === 'te' ? 'మాట్లాడటానికి తాకండి' : 'Tap Orb to Speak')}
              </h3>

              <p style={{ margin: 0, fontSize: '0.85rem', color: '#94a3b8' }}>
                {language === 'kn' ? 'ಯಾವುದೇ ಬೆಳೆ, ರೋಗ ಅಥವಾ ಗೊಬ್ಬರದ ಬಗ್ಗೆ ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿ' :
                 language === 'hi' ? 'किसी भी फसल, रोग या खाद के बारे में पूछें' :
                 language === 'te' ? 'ఏదైనా పంట, తెగులు లేదా ఎరువుల గురించి అడగండి' :
                 'Ask any crop protection, fertilizer or farming question'}
              </p>
            </div>

            {/* Live Subtitle Transcript */}
            {(liveTranscript || query) && (
              <div 
                style={{
                  marginTop: '20px',
                  padding: '12px 20px',
                  borderRadius: '14px',
                  background: 'rgba(255, 255, 255, 0.1)',
                  backdropFilter: 'blur(8px)',
                  maxWidth: '90%',
                  textAlign: 'center',
                  fontSize: '1.05rem',
                  color: '#fef3c7',
                  fontWeight: 600,
                  border: '1px solid rgba(255, 255, 255, 0.15)'
                }}
              >
                "{liveTranscript || query}"
              </div>
            )}
          </div>

          {/* Bottom Quick Chips */}
          <div style={{ width: '100%' }}>
            <div style={{ fontSize: '0.78rem', color: '#94a3b8', textAlign: 'center', marginBottom: '8px' }}>
              {language === 'kn' ? '💡 ಮಾದರಿ ಪ್ರಶ್ನೆಗಳು (ಟ್ಯಾಪ್ ಮಾಡಿ ಕೇಳಿ):' : language === 'hi' ? '💡 उदाहरण प्रश्न (टैप करें):' : language === 'te' ? '💡 ఉదాహరణ ప్రశ్నలు:' : '💡 Sample Prompts (Tap to ask):'}
            </div>
            <div style={{ display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '6px', justifyContent: 'center' }}>
              {sampleQuestions.slice(0, 3).map((sq, sIdx) => (
                <button
                  key={sIdx}
                  type="button"
                  onClick={() => submitQuery(sq, true)}
                  style={{
                    padding: '8px 14px',
                    borderRadius: '20px',
                    background: 'rgba(255,255,255,0.12)',
                    border: '1px solid rgba(255,255,255,0.2)',
                    color: 'white',
                    fontSize: '0.78rem',
                    cursor: 'pointer',
                    whiteSpace: 'nowrap'
                  }}
                >
                  {sq}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Header Info Banner */}
      <div 
        className="card" 
        style={{ 
          margin: '0 0 16px 0', 
          padding: '14px 20px', 
          display: 'flex', 
          alignItems: 'center', 
          justifyContent: 'space-between',
          background: 'linear-gradient(135deg, var(--primary-900), var(--primary-800))',
          color: 'white'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ background: 'rgba(255,255,255,0.2)', padding: '8px', borderRadius: '10px' }}>
            <BookOpen size={22} color="#fbbf24" />
          </div>
          <div>
            <h2 style={{ fontSize: '1.1rem', margin: 0, fontWeight: 700, color: '#fef3c7' }}>
              {t.askAiTitle}
            </h2>
            <div style={{ fontSize: '0.8rem', color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <ShieldCheck size={14} color="#34d399" />
              <span>{t.groundedDisclaimer}</span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {/* Siri / ChatGPT Voice Assistant Trigger Button */}
          <button
            type="button"
            onClick={() => startSpeechRecognition(true)}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 14px',
              borderRadius: 'var(--radius-full)',
              background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
              color: 'white',
              border: '1px solid #34d399',
              boxShadow: '0 2px 8px rgba(16, 185, 129, 0.4)',
              cursor: 'pointer',
              fontWeight: 700,
              fontSize: '0.8rem'
            }}
          >
            <Mic size={15} />
            <span>SIRI VOICE</span>
          </button>

          <div style={{ fontSize: '0.75rem', background: 'rgba(255,255,255,0.15)', padding: '4px 10px', borderRadius: 'var(--radius-full)' }}>
            {language.toUpperCase()}
          </div>
        </div>
      </div>

      {/* Messages Thread Container */}
      <div 
        style={{ 
          flex: 1, 
          overflowY: 'auto', 
          padding: '8px 4px', 
          display: 'flex', 
          flexDirection: 'column', 
          gap: '16px' 
        }}
      >
        {messages.map((msg) => {
          const isUser = msg.role === 'user';
          const isExpanded = expandedCitations[msg.id];
          const isSpeaking = speakingId === msg.id;

          return (
            <div 
              key={msg.id}
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: isUser ? 'flex-end' : 'flex-start',
                maxWidth: '100%'
              }}
            >
              <div 
                style={{
                  maxWidth: isUser ? '85%' : '92%',
                  padding: '16px 20px',
                  borderRadius: isUser ? '20px 20px 4px 20px' : '20px 20px 20px 4px',
                  background: isUser ? 'var(--primary-700)' : 'white',
                  color: isUser ? 'white' : 'var(--text-main)',
                  boxShadow: 'var(--shadow-sm)',
                  border: isUser ? 'none' : '1px solid var(--border-color)',
                  lineHeight: 1.6,
                  wordBreak: 'break-word',
                }}
              >
                {/* Uploaded Leaf Preview if attached */}
                {msg.imageUrl && (
                  <div style={{ marginBottom: '12px', borderRadius: '12px', overflow: 'hidden', border: '1px solid rgba(255,255,255,0.2)' }}>
                    <img 
                      src={msg.imageUrl} 
                      alt="Uploaded Crop Leaf" 
                      style={{ width: '100%', maxHeight: '200px', objectFit: 'cover', display: 'block' }} 
                    />
                  </div>
                )}

                <div style={{ whiteSpace: 'pre-line', fontSize: '0.98rem' }}>
                  {msg.content}
                </div>

                {/* APMC Mandi Market Telemetry Card */}
                {!isUser && msg.mandiData && msg.mandiData.records && msg.mandiData.records.length > 0 && (
                  <div
                    style={{
                      marginTop: '14px',
                      background: 'linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%)',
                      borderRadius: '12px',
                      border: '1.5px solid #a7f3d0',
                      padding: '14px',
                      boxShadow: '0 2px 8px rgba(16, 185, 129, 0.08)'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Store size={16} color="#059669" />
                        <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#065f46' }}>
                          {msg.mandiData.records[0].market_local || msg.mandiData.records[0].market}
                        </span>
                      </div>
                      <span
                        style={{
                          background: '#d1fae5',
                          color: '#065f46',
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          padding: '2px 8px',
                          borderRadius: '999px',
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px'
                        }}
                      >
                        {msg.mandiData.records[0].daily_trend === 'up' ? (
                          <><TrendingUp size={12} color="#059669" /> +{msg.mandiData.records[0].daily_change_pct}%</>
                        ) : msg.mandiData.records[0].daily_trend === 'down' ? (
                          <><TrendingDown size={12} color="#dc2626" /> {msg.mandiData.records[0].daily_change_pct}%</>
                        ) : (
                          '• STABLE'
                        )}
                      </span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '6px' }}>
                      <span style={{ fontSize: '1.4rem', fontWeight: 800, color: '#047857' }}>
                        ₹{msg.mandiData.records[0].modal_price.toLocaleString()}
                      </span>
                      <span style={{ fontSize: '0.8rem', color: '#475569', fontWeight: 600 }}>
                        / {msg.mandiData.records[0].price_unit || 'Quintal'}
                      </span>
                    </div>

                    <div style={{ fontSize: '0.78rem', color: '#334155', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                      <span><strong>Min-Max:</strong> ₹{msg.mandiData.records[0].min_price.toLocaleString()} - ₹{msg.mandiData.records[0].max_price.toLocaleString()}</span>
                      <span><strong>Arrivals:</strong> {msg.mandiData.records[0].arrivals_tonnes} MT</span>
                      <span><strong>Variety:</strong> {msg.mandiData.records[0].variety}</span>
                    </div>

                    <div style={{ marginTop: '8px', fontSize: '0.72rem', color: '#059669', fontWeight: 600 }}>
                      ✓ {msg.mandiData.attribution || 'Agmarknet / Karnataka APMC'}
                    </div>
                  </div>
                )}

                {/* Sources & Verified Citations */}
                {!isUser && msg.citations && msg.citations.length > 0 && (
                  <div 
                    style={{ 
                      marginTop: '14px', 
                      background: 'var(--primary-50)', 
                      borderRadius: '12px', 
                      border: '1px solid var(--primary-200)',
                      overflow: 'hidden'
                    }}
                  >
                    <button
                      type="button"
                      onClick={() => toggleCitation(msg.id)}
                      style={{
                        width: '100%',
                        padding: '8px 12px',
                        background: 'transparent',
                        border: 'none',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        fontSize: '0.82rem',
                        fontWeight: 600,
                        color: 'var(--primary-900)'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <BookOpen size={15} color="var(--primary-700)" />
                        <span>{t.sourcesTitle} ({msg.citations.length})</span>
                      </div>
                      {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                    </button>

                    {isExpanded && (
                      <div style={{ padding: '4px 12px 12px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {msg.citations.map((cite, cIdx) => (
                          <div 
                            key={cIdx} 
                            style={{ 
                              background: 'white', 
                              padding: '10px 12px', 
                              borderRadius: '8px', 
                              border: '1px solid var(--primary-100)',
                              fontSize: '0.85rem'
                            }}
                          >
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                              <span style={{ fontWeight: 700, color: 'var(--primary-800)' }}>
                                📖 {cite.book}
                              </span>
                              <span style={{ background: 'var(--secondary-100)', color: 'var(--secondary-900)', padding: '2px 8px', borderRadius: 'var(--radius-full)', fontSize: '0.75rem', fontWeight: 600 }}>
                                {t.page} {cite.page}
                              </span>
                            </div>
                            <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '0.8rem', lineHeight: 1.5, fontStyle: 'italic' }}>
                              "{cite.excerpt}"
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Live Web Agronomy Citations Fallback */}
                {!isUser && msg.webSources && msg.webSources.length > 0 && (
                  <div style={{ marginTop: '12px', padding: '10px 12px', background: '#eff6ff', borderRadius: '10px', border: '1px solid #bfdbfe' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.78rem', fontWeight: 700, color: '#1e40af', marginBottom: '6px' }}>
                      <Globe size={14} />
                      <span>
                        {language === 'kn' ? 'ಜಾಗತಿಕ ಕೃಷಿ ಸಂಶೋಧನಾ ಮಾಹಿತಿ (DuckDuckGo & Extension Agronomy)' :
                         language === 'hi' ? 'वैश्विक कृषि वेब अनुसंधान (DuckDuckGo & Extension Agronomy)' :
                         language === 'te' ? 'గ్లోబల్ అగ్రికల్చర్ వెబ్ సమాచారం (DuckDuckGo & Extension Agronomy)' :
                         'Live Global Agronomy Web Citations'}
                      </span>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                      {msg.webSources.map((ws: any, wsIdx: number) => (
                        <a
                          key={wsIdx}
                          href={ws.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          style={{
                            fontSize: '0.76rem',
                            color: '#2563eb',
                            textDecoration: 'none',
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                        >
                          <span>• {ws.title || ws.url}</span>
                          <ExternalLink size={10} />
                        </a>
                      ))}
                    </div>
                  </div>
                )}

                {/* Verified Agro Products & Purchase Links */}
                {!isUser && msg.recommendedProducts && msg.recommendedProducts.length > 0 && (
                  <div style={{ marginTop: '14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.82rem', fontWeight: 700, color: 'var(--primary-900)' }}>
                      <ShoppingCart size={15} color="var(--primary-700)" />
                      <span>
                        {language === 'kn' ? 'ಶಿಫಾರಸು ಮಾಡಿದ ಔಷಧಿಗಳು & ಆನ್‌ಲೈನ್ ಲಿಂಕ್‌ಗಳು' :
                         language === 'hi' ? 'अनुशंसित उत्पाद व ऑनलाइन स्टोर लिंक' :
                         language === 'te' ? 'సిఫార్సు చేయబడిన మందులు మరియు కొనుగోలు లింకులు' :
                         'Verified Agro Inputs & Direct Online Stores'}
                      </span>
                    </div>

                    {msg.recommendedProducts.map((prod: any, prIdx: number) => (
                      <div
                        key={prIdx}
                        style={{
                          background: 'white',
                          borderRadius: '10px',
                          padding: '12px',
                          border: '1px solid #e2e8f0',
                          boxShadow: '0 1px 4px rgba(0,0,0,0.04)'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                          <span style={{ fontSize: '0.92rem', fontWeight: 700, color: '#0f172a' }}>
                            {prod.name}
                          </span>
                          {prod.approx_price && (
                            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#16a34a', background: '#f0fdf4', padding: '2px 8px', borderRadius: '6px' }}>
                              {prod.approx_price}
                            </span>
                          )}
                        </div>

                        {prod.dosage && (
                          <div style={{ fontSize: '0.8rem', color: '#475569', marginTop: '4px' }}>
                            <strong>{language === 'kn' ? 'ಪ್ರಮಾಣ: ' : language === 'hi' ? 'मात्रा: ' : language === 'te' ? 'మోతాదు: ' : 'Dosage: '}</strong>
                            {prod.dosage}
                          </div>
                        )}

                        {prod.store_links && prod.store_links.length > 0 && (
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '8px' }}>
                            {prod.store_links.map((link: any, lIdx: number) => (
                              <a
                                key={lIdx}
                                href={link.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                style={{
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '4px',
                                  padding: '4px 8px',
                                  borderRadius: '5px',
                                  fontSize: '0.74rem',
                                  fontWeight: 600,
                                  textDecoration: 'none',
                                  background: link.is_official_govt ? '#fef3c7' : '#f1f5f9',
                                  color: link.is_official_govt ? '#92400e' : '#334155',
                                  border: link.is_official_govt ? '1px solid #fde68a' : '1px solid #cbd5e1'
                                }}
                              >
                                <span>{link.badge_label || link.store_name}</span>
                                <ExternalLink size={10} />
                              </a>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Assistant Footer Actions (TTS + Copy) */}
                {!isUser && (
                  <div style={{ marginTop: '12px', paddingTop: '8px', borderTop: '1px solid rgba(0,0,0,0.05)', display: 'flex', gap: '8px' }}>
                    <button
                      type="button"
                      onClick={() => handleSpeak(msg.id, msg.content)}
                      style={{
                        padding: '6px 12px',
                        borderRadius: 'var(--radius-full)',
                        border: '1px solid var(--border-color)',
                        background: isSpeaking ? 'var(--primary-100)' : 'white',
                        color: isSpeaking ? 'var(--primary-800)' : 'var(--text-muted)',
                        cursor: 'pointer',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '6px',
                        fontSize: '0.8rem',
                        fontWeight: 500,
                        minHeight: '36px'
                      }}
                      title={isSpeaking ? t.stopListening : t.listen}
                    >
                      {isSpeaking ? <VolumeX size={15} /> : <Volume2 size={15} />}
                      <span>{isSpeaking ? t.stopListening : t.listen}</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => handleCopy(msg.id, msg.content)}
                      style={{
                        padding: '6px 12px',
                        borderRadius: 'var(--radius-full)',
                        border: '1px solid var(--border-color)',
                        background: copiedId === msg.id ? '#ecfdf5' : 'white',
                        color: copiedId === msg.id ? '#059669' : 'var(--text-muted)',
                        cursor: 'pointer',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '6px',
                        fontSize: '0.8rem',
                        fontWeight: 500,
                        minHeight: '36px'
                      }}
                    >
                      {copiedId === msg.id ? <Check size={15} /> : <Copy size={15} />}
                      <span>{copiedId === msg.id ? t.copied : t.copy}</span>
                    </button>
                  </div>
                )}
              </div>

              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: '4px', padding: '0 4px' }}>
                {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
          );
        })}

        {/* Loading Bubble */}
        {loading && (
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', maxWidth: '88%' }}>
            <div 
              style={{ 
                padding: '16px 20px', 
                borderRadius: '20px 20px 20px 4px', 
                background: 'white', 
                boxShadow: 'var(--shadow-sm)',
                border: '1px solid var(--border-color)',
                display: 'flex',
                alignItems: 'center',
                gap: '12px'
              }}
            >
              <div className="spinner" style={{ width: '20px', height: '20px', borderWidth: '2px' }} />
              <div style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>
                <span>{t.loading}</span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Suggested Quick Questions & Quick Actions */}
      {messages.length < 5 && (
        <div style={{ margin: '8px 0', display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '4px' }}>
          {setCurrentTab && (
            <button
              type="button"
              onClick={() => setCurrentTab('land')}
              style={{
                whiteSpace: 'nowrap',
                padding: '8px 14px',
                borderRadius: 'var(--radius-full)',
                background: 'linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%)',
                border: '1px solid #86efac',
                color: '#166534',
                fontSize: '0.82rem',
                fontWeight: 600,
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: 'var(--shadow-sm)',
                transition: 'var(--transition-fast)'
              }}
            >
              <Layers size={14} color="#16a34a" />
              <span>
                {language === 'kn' ? '🏜️ ಖಾಲಿ ಜಮೀನು ಪ್ಲಾನರ್' : language === 'hi' ? '🏜️ खाली जमीन प्लानर' : language === 'te' ? '🏜️ ఖాళీ భూమి ప్లానర్' : '🏜️ Smart Land Visualizer'}
              </span>
            </button>
          )}

          {sampleQuestions.map((q, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => submitQuery(q)}
              disabled={loading}
              style={{
                whiteSpace: 'nowrap',
                padding: '8px 14px',
                borderRadius: 'var(--radius-full)',
                background: 'white',
                border: '1px solid var(--primary-200)',
                color: 'var(--primary-800)',
                fontSize: '0.82rem',
                cursor: 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                boxShadow: 'var(--shadow-sm)',
                transition: 'var(--transition-fast)'
              }}
            >
              <HelpCircle size={14} />
              <span>{q}</span>
            </button>
          ))}
        </div>
      )}

      {/* Bottom Input Form */}
      <form 
        onSubmit={handleFormSubmit}
        style={{ 
          display: 'flex', 
          gap: '10px', 
          marginTop: '10px', 
          padding: '8px', 
          background: 'white', 
          borderRadius: '16px',
          boxShadow: 'var(--shadow-md)',
          border: '1px solid var(--border-color)'
        }}
      >
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={isRecording ? (language === 'kn' ? '🎙️ ಕೇಳಿಸಿಕೊಳ್ಳುತ್ತಿದೆ... ಮಾತನಾಡಿ...' : '🎙️ Listening... Speak now...') : t.chatPlaceholder}
          disabled={loading}
          style={{
            flex: 1,
            border: 'none',
            outline: 'none',
            padding: '12px 16px',
            fontSize: '1rem',
            background: isRecording ? '#ecfdf5' : 'transparent',
            borderRadius: '10px',
            transition: 'all 0.2s ease'
          }}
        />

        {/* Leaf Photo Upload Button */}
        <button
          type="button"
          onClick={handleAttachPhoto}
          disabled={loading || isRecording || audioProcessing}
          id="chat-attach-photo-btn"
          title={language === 'kn' ? 'ಎಲೆಯ ಫೋಟೋ ಕಳುಹಿಸಿ' : language === 'hi' ? 'पत्ती की तस्वीर भेजें' : language === 'te' ? 'ఆకు ఫోటో పంపండి' : 'Upload leaf photo to diagnose disease'}
          style={{
            background: 'var(--primary-50)',
            color: 'var(--primary-700)',
            border: '1px solid var(--primary-200)',
            borderRadius: '12px',
            padding: '10px 14px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px',
            cursor: loading || isRecording || audioProcessing ? 'not-allowed' : 'pointer',
            transition: 'var(--transition-fast)'
          }}
        >
          <Camera size={20} />
          <span style={{ fontSize: '13px', fontWeight: 600 }}>
            {language === 'kn' ? 'ಫೋಟೋ' : language === 'hi' ? 'फोटो' : language === 'te' ? 'ఫోటో' : 'Photo'}
          </span>
        </button>

        {/* Real-time Voice Assistant Mic Button */}
        <button
          type="button"
          onClick={() => {
            if (isRecording) {
              stopSpeechRecognition();
            } else {
              startSpeechRecognition(false);
            }
          }}
          disabled={loading || audioProcessing}
          title={isRecording ? t.stopListening : (language === 'kn' ? 'ಸಿರಿ ಧ್ವನಿ ಸಹಾಯಕ (ಮಾತನಾಡಿ)' : 'Voice Assistant (Speak)')}
          style={{
            background: isRecording ? '#dc2626' : 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
            color: 'white',
            border: isRecording ? '2px solid #b91c1c' : '1px solid #059669',
            borderRadius: '12px',
            padding: '10px 14px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            cursor: loading || audioProcessing ? 'not-allowed' : 'pointer',
            boxShadow: isRecording ? '0 0 12px rgba(220, 38, 38, 0.6)' : '0 2px 8px rgba(16, 185, 129, 0.3)',
            transition: 'all 0.2s ease'
          }}
        >
          {isRecording ? <MicOff size={20} /> : <Mic size={20} />}
        </button>

        <button
          type="submit"
          disabled={!query.trim() || loading || isRecording || audioProcessing}
          className="btn btn-primary"
          style={{
            minWidth: '95px',
            padding: '12px 18px',
            borderRadius: '12px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px'
          }}
        >
          {loading || audioProcessing ? (
            <div className="spinner" style={{ width: '18px', height: '18px', borderWidth: '2px', borderColor: 'white', borderTopColor: 'transparent' }} />
          ) : (
            <>
              <Send size={18} />
              <span>{t.chatSend}</span>
            </>
          )}
        </button>
      </form>
    </div>
  );
};
