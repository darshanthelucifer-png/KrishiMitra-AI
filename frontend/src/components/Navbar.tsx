import React from 'react';
import { Sprout, LogOut, User as UserIcon } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import type { Language } from '../types';

interface NavbarProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ currentTab, setCurrentTab }) => {
  const { user, isAuthenticated, logout, language, setLanguage } = useAuth();
  const t = translations[language];

  return (
    <header className="navbar">
      <div className="brand-wrapper" onClick={() => setCurrentTab('home')}>
        <div className="brand-icon-box">
          <Sprout size={24} />
        </div>
        <div>
          <div className="brand-title">{t.appName}</div>
          <div className="brand-subtitle">{t.appSubtitle}</div>
        </div>
      </div>

      {/* Desktop Navigation Links */}
      <nav className="desktop-nav">
        <button
          className={`desktop-nav-link ${currentTab === 'home' ? 'active' : ''}`}
          onClick={() => setCurrentTab('home')}
        >
          {t.navHome}
        </button>
        <button
          className={`desktop-nav-link ${currentTab === 'chat' ? 'active' : ''}`}
          onClick={() => setCurrentTab('chat')}
        >
          {t.navChat}
        </button>
        <button
          className={`desktop-nav-link ${currentTab === 'disease' ? 'active' : ''}`}
          onClick={() => setCurrentTab('disease')}
        >
          {t.navDisease}
        </button>
        <button
          className={`desktop-nav-link ${currentTab === 'weather' ? 'active' : ''}`}
          onClick={() => setCurrentTab('weather')}
        >
          {t.navWeather}
        </button>
        <button
          className={`desktop-nav-link ${currentTab === 'land' ? 'active' : ''}`}
          onClick={() => setCurrentTab('land')}
        >
          {t.navLand}
        </button>
        <button
          className={`desktop-nav-link ${currentTab === 'profile' ? 'active' : ''}`}
          onClick={() => setCurrentTab('profile')}
        >
          {t.navProfile}
        </button>
      </nav>

      {/* Actions: Language switcher & User Auth state */}
      <div className="nav-actions">
        <select
          className="lang-select"
          value={language}
          onChange={(e) => setLanguage(e.target.value as Language)}
          aria-label="Select Language"
        >
          <option value="kn">ಕನ್ನಡ (KN)</option>
          <option value="hi">हिंदी (HI)</option>
          <option value="te">తెలుగు (TE)</option>
          <option value="en">English (EN)</option>
        </select>

        {isAuthenticated ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              className="btn btn-secondary"
              style={{ minHeight: '44px', padding: '0 12px' }}
              onClick={() => setCurrentTab('profile')}
              title={`Logged in as ${user?.phone}`}
            >
              <UserIcon size={18} />
              <span className="nav-phone" style={{ fontSize: '0.85rem' }}>
                {user?.phone}
              </span>
            </button>
            <button
              className="btn btn-danger"
              style={{ minHeight: '44px', padding: '0 12px' }}
              onClick={logout}
              title={t.logout}
            >
              <LogOut size={18} />
            </button>
          </div>
        ) : (
          <button
            className="btn btn-primary"
            style={{ minHeight: '44px', padding: '0 16px' }}
            onClick={() => setCurrentTab('login')}
          >
            {t.login}
          </button>
        )}
      </div>
    </header>
  );
};
