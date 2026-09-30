import React, { useState } from 'react';
import { 
  MessageSquare, 
  ScanLine, 
  CloudSun, 
  BookOpen, 
  ArrowRight, 
  ShieldCheck, 
  Sparkles, 
  Cpu, 
  AlertTriangle, 
  CheckCircle, 
  Clock, 
  Droplets
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import { api } from '../services/api';

interface HomeProps {
  setCurrentTab: (tab: string) => void;
}

interface ActionItem {
  category: string;
  priority: 'urgent' | 'high' | 'normal';
  title: string;
  instruction: string;
  timing: string;
  source_book?: string;
  source_page?: number;
}

interface RecommendationResponse {
  summary: string;
  actions: ActionItem[];
  weather_summary: Record<string, any>;
  adverse_warnings: any[];
  citations: any[];
  language: string;
  agent_steps: string[];
}

export const Home: React.FC<HomeProps> = ({ setCurrentTab }) => {
  const { language, user, isAuthenticated } = useAuth();
  const t = translations[language];

  // Agent interactive state
  const [crop, setCrop] = useState('ragi');
  const [soilType, setSoilType] = useState('red_soil');
  const [loadingRecs, setLoadingRecs] = useState(false);
  const [recommendations, setRecommendations] = useState<RecommendationResponse | null>(null);

  const fetchRecommendations = async () => {
    setLoadingRecs(true);
    try {
      // Default to Karnataka farm coordinates or profile coords
      const payload = {
        latitude: 12.9716,
        longitude: 77.5946,
        crop,
        soil_type: soilType,
        language
      };
      const res = await api.post<RecommendationResponse>('recommendations', payload);
      setRecommendations(res);
    } catch (err) {
      console.error('Failed to load recommendations:', err);
    } finally {
      setLoadingRecs(false);
    }
  };

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto', paddingBottom: '32px' }}>
      {/* Hero Banner with agricultural styling */}
      <section className="hero-banner">
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', marginBottom: '12px' }}>
          <span className="badge badge-gold">
            <Sparkles size={14} /> AI Powered
          </span>
          <span className="badge badge-green">
            <ShieldCheck size={14} /> 100% Free & Secure
          </span>
        </div>

        <h1 className="hero-title">{t.appName}</h1>
        <p className="hero-subtitle">
          {isAuthenticated
            ? `${t.welcomeBack}, ${user?.phone}! ${t.appSubtitle}`
            : t.appSubtitle}
        </p>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '12px' }}>
          <button className="btn btn-primary" onClick={() => setCurrentTab('chat')}>
            <MessageSquare size={18} />
            {t.askAiTitle}
          </button>
          <button className="btn btn-secondary" onClick={() => setCurrentTab('disease')}>
            <ScanLine size={18} />
            {t.diseaseCheckTitle}
          </button>
        </div>
      </section>

      {/* Autonomous LangGraph Recommendations Panel */}
      <div style={{ padding: '0 20px', marginBottom: '28px' }}>
        <div 
          className="card" 
          style={{ 
            background: 'linear-gradient(145deg, #ffffff, var(--primary-50))', 
            border: '1.5px solid var(--primary-200)',
            padding: '24px'
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px', flexWrap: 'wrap', gap: '10px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div className="brand-icon-box" style={{ background: 'var(--primary-700)', color: 'white', width: '42px', height: '42px' }}>
                <Cpu size={22} />
              </div>
              <div>
                <h2 style={{ fontSize: '1.25rem', margin: 0, fontWeight: 700, color: 'var(--primary-950)' }}>
                  {t.recommendationsTitle}
                </h2>
                <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                  {t.recommendationsSubtitle}
                </p>
              </div>
            </div>

            <span className="badge badge-gold" style={{ fontSize: '0.75rem' }}>
              Phase 8 Multi-Tool Agent
            </span>
          </div>

          {/* Form Controls */}
          <div style={{ display: 'flex', gap: '12px', marginTop: '16px', flexWrap: 'wrap', alignItems: 'center' }}>
            <div style={{ flex: '1 1 180px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px', color: 'var(--text-muted)' }}>
                {t.selectCrop}
              </label>
              <select 
                value={crop} 
                onChange={(e) => setCrop(e.target.value)}
                style={{ 
                  width: '100%', 
                  padding: '10px 14px', 
                  borderRadius: '10px', 
                  border: '1px solid var(--border-color)', 
                  background: 'white', 
                  fontSize: '0.95rem' 
                }}
              >
                <option value="ragi">Finger Millet (ರಾಗಿ)</option>
                <option value="paddy">Paddy / Rice (ಭತ್ತ)</option>
                <option value="arecanut">Arecanut (ಅಡಿಕೆ)</option>
                <option value="coconut">Coconut (ತೆಂಗು)</option>
              </select>
            </div>

            <div style={{ flex: '1 1 180px' }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: '4px', color: 'var(--text-muted)' }}>
                {t.selectSoil}
              </label>
              <select 
                value={soilType} 
                onChange={(e) => setSoilType(e.target.value)}
                style={{ 
                  width: '100%', 
                  padding: '10px 14px', 
                  borderRadius: '10px', 
                  border: '1px solid var(--border-color)', 
                  background: 'white', 
                  fontSize: '0.95rem' 
                }}
              >
                <option value="red_soil">Red Sandy Loam (ಕೆಂಪು ಮಣ್ಣು)</option>
                <option value="black_clay">Black Cotton Soil (ಕಪ್ಪು ಮಣ್ಣು)</option>
                <option value="alluvial">Alluvial Loam (ಗೋಡು ಮಣ್ಣು)</option>
              </select>
            </div>

            <div style={{ alignSelf: 'flex-end', marginTop: '4px' }}>
              <button 
                type="button" 
                onClick={fetchRecommendations} 
                disabled={loadingRecs}
                className="btn btn-primary"
                style={{ minHeight: '44px', display: 'flex', alignItems: 'center', gap: '8px' }}
              >
                {loadingRecs ? (
                  <>
                    <div className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px', borderColor: 'white', borderTopColor: 'transparent' }} />
                    <span>Analyzing...</span>
                  </>
                ) : (
                  <>
                    <Sparkles size={16} />
                    <span>{t.generateRecommendations}</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Generated Recommendations Output */}
          {recommendations && (
            <div style={{ marginTop: '24px', borderTop: '1px solid var(--primary-200)', paddingTop: '20px' }}>
              {/* Summary Callout */}
              <div 
                style={{ 
                  padding: '14px 18px', 
                  background: 'white', 
                  borderRadius: '12px', 
                  border: '1px solid var(--primary-300)',
                  marginBottom: '16px',
                  boxShadow: 'var(--shadow-sm)'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px', color: 'var(--primary-800)', fontWeight: 700 }}>
                  <Cpu size={18} />
                  <span>Agent Synthesis Summary</span>
                  <span style={{ fontSize: '0.75rem', background: 'var(--primary-100)', padding: '2px 8px', borderRadius: 'var(--radius-full)', marginLeft: 'auto' }}>
                    {recommendations.agent_steps.length} Nodes Executed
                  </span>
                </div>
                <p style={{ margin: 0, fontSize: '0.95rem', lineHeight: 1.6, color: 'var(--text-main)' }}>
                  {recommendations.summary}
                </p>
              </div>

              {/* Action Items List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {recommendations.actions.map((act, aIdx) => {
                  const isUrgent = act.priority === 'urgent';
                  const isHigh = act.priority === 'high';

                  let borderColor = 'var(--border-color)';
                  let badgeBg = 'var(--primary-100)';
                  let badgeColor = 'var(--primary-800)';

                  if (isUrgent) {
                    borderColor = '#ef4444';
                    badgeBg = '#fee2e2';
                    badgeColor = '#991b1b';
                  } else if (isHigh) {
                    borderColor = '#f59e0b';
                    badgeBg = '#fef3c7';
                    badgeColor = '#92400e';
                  }

                  return (
                    <div 
                      key={aIdx}
                      style={{
                        background: 'white',
                        padding: '16px',
                        borderRadius: '12px',
                        border: `1.5px solid ${borderColor}`,
                        boxShadow: 'var(--shadow-sm)'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px', flexWrap: 'wrap', gap: '6px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          {isUrgent ? (
                            <AlertTriangle size={18} color="#dc2626" />
                          ) : isHigh ? (
                            <Droplets size={18} color="#d97706" />
                          ) : (
                            <CheckCircle size={18} color="#059669" />
                          )}
                          <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 700 }}>
                            {act.title}
                          </h4>
                        </div>

                        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.75rem', fontWeight: 700, padding: '3px 8px', borderRadius: '6px', background: badgeBg, color: badgeColor }}>
                            {isUrgent ? t.urgentAlert : isHigh ? t.highPriority : t.routineAction}
                          </span>
                          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'inline-flex', alignItems: 'center', gap: '4px', background: 'var(--primary-50)', padding: '3px 8px', borderRadius: '6px' }}>
                            <Clock size={13} /> {act.timing}
                          </span>
                        </div>
                      </div>

                      <p style={{ margin: '0 0 10px 0', fontSize: '0.92rem', lineHeight: 1.55, color: 'var(--text-main)' }}>
                        {act.instruction}
                      </p>

                      {act.source_book && (
                        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', fontSize: '0.8rem', color: 'var(--primary-800)', background: 'var(--primary-50)', padding: '4px 10px', borderRadius: 'var(--radius-full)', fontWeight: 600 }}>
                          <BookOpen size={14} />
                          <span>{t.sourceLiterature}: {act.source_book} (p. {act.source_page})</span>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Quick Services Grid */}
      <div style={{ padding: '0 20px 14px' }}>
        <h2 style={{ fontSize: '1.25rem', margin: 0, color: 'var(--primary-900)' }}>
          {t.quickActions}
        </h2>
      </div>

      <div className="grid-2" style={{ padding: '0 20px' }}>
        {/* Card 1: AI Chat Advisory */}
        <div className="card card-hover" onClick={() => setCurrentTab('chat')} style={{ cursor: 'pointer' }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '14px' }}>
            <div className="brand-icon-box">
              <MessageSquare size={22} />
            </div>
            <ArrowRight size={18} color="var(--primary-600)" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.askAiTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.askAiDesc}</p>
        </div>

        {/* Card 2: Crop Disease Scanner */}
        <div className="card card-hover" onClick={() => setCurrentTab('disease')} style={{ cursor: 'pointer' }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '14px' }}>
            <div className="brand-icon-box" style={{ background: 'linear-gradient(135deg, #d97706 0%, #b45309 100%)' }}>
              <ScanLine size={22} />
            </div>
            <ArrowRight size={18} color="var(--accent-gold-dark)" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.diseaseCheckTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.diseaseCheckDesc}</p>
        </div>

        {/* Card 3: Weather Forecast */}
        <div className="card card-hover" onClick={() => setCurrentTab('weather')} style={{ cursor: 'pointer' }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '14px' }}>
            <div className="brand-icon-box" style={{ background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)' }}>
              <CloudSun size={22} />
            </div>
            <ArrowRight size={18} color="#0284c7" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.weatherTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.weatherDesc}</p>
        </div>

        {/* Card 4: Kannada Agriculture Books RAG */}
        <div className="card card-hover" onClick={() => setCurrentTab('chat')} style={{ cursor: 'pointer' }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '14px' }}>
            <div className="brand-icon-box" style={{ background: 'linear-gradient(135deg, #7c3aed 0%, #6d28d9 100%)' }}>
              <BookOpen size={22} />
            </div>
            <ArrowRight size={18} color="#7c3aed" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.kannadaBooksTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.kannadaBooksDesc}</p>
        </div>
      </div>
    </div>
  );
};
