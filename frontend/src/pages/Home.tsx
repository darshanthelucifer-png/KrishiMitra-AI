import React from 'react';
import { MessageSquare, ScanLine, CloudSun, BookOpen, ArrowRight, ShieldCheck, Sparkles } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';

interface HomeProps {
  setCurrentTab: (tab: string) => void;
}

export const Home: React.FC<HomeProps> = ({ setCurrentTab }) => {
  const { language, user, isAuthenticated } = useAuth();
  const t = translations[language];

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
          {isAuthenticated ? `${t.welcomeBack}, ${user?.phone}! ${t.appSubtitle}` : t.appSubtitle}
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

      {/* Quick Services Grid */}
      <div style={{ padding: '0 20px 14px' }}>
        <h2 style={{ fontSize: '1.25rem', margin: 0, color: 'var(--primary-900)' }}>{t.quickActions}</h2>
      </div>

      <div className="grid-2" style={{ padding: '0 20px' }}>
        {/* Card 1: AI Chat Advisory */}
        <div className="card card-hover" onClick={() => setCurrentTab('chat')} style={{ cursor: 'pointer' }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              justifyContent: 'space-between',
              marginBottom: '14px',
            }}
          >
            <div className="brand-icon-box">
              <MessageSquare size={22} />
            </div>
            <ArrowRight size={18} color="var(--primary-600)" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.askAiTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.askAiDesc}</p>
        </div>

        {/* Card 2: Crop Disease Scanner */}
        <div
          className="card card-hover"
          onClick={() => setCurrentTab('disease')}
          style={{ cursor: 'pointer' }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              justifyContent: 'space-between',
              marginBottom: '14px',
            }}
          >
            <div
              className="brand-icon-box"
              style={{ background: 'linear-gradient(135deg, #d97706 0%, #b45309 100%)' }}
            >
              <ScanLine size={22} />
            </div>
            <ArrowRight size={18} color="var(--accent-gold-dark)" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.diseaseCheckTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.diseaseCheckDesc}</p>
        </div>

        {/* Card 3: Weather Forecast */}
        <div
          className="card card-hover"
          onClick={() => setCurrentTab('weather')}
          style={{ cursor: 'pointer' }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              justifyContent: 'space-between',
              marginBottom: '14px',
            }}
          >
            <div
              className="brand-icon-box"
              style={{ background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)' }}
            >
              <CloudSun size={22} />
            </div>
            <ArrowRight size={18} color="#0284c7" />
          </div>
          <h3 style={{ fontSize: '1.15rem', marginBottom: '6px' }}>{t.weatherTitle}</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.weatherDesc}</p>
        </div>

        {/* Card 4: Kannada Agriculture Books RAG */}
        <div className="card card-hover" onClick={() => setCurrentTab('chat')} style={{ cursor: 'pointer' }}>
          <div
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              justifyContent: 'space-between',
              marginBottom: '14px',
            }}
          >
            <div
              className="brand-icon-box"
              style={{ background: 'linear-gradient(135deg, #7c3aed 0%, #6d28d9 100%)' }}
            >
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
