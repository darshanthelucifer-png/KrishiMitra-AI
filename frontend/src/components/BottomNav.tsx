import React from 'react';
import { Home, MessageSquare, ScanLine, CloudSun, Layers, User } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';

interface BottomNavProps {
  currentTab: string;
  setCurrentTab: (tab: string) => void;
}

export const BottomNav: React.FC<BottomNavProps> = ({ currentTab, setCurrentTab }) => {
  const { language } = useAuth();
  const t = translations[language];

  return (
    <nav className="bottom-nav" aria-label="Mobile Navigation">
      <button
        className={`nav-item ${currentTab === 'home' ? 'active' : ''}`}
        onClick={() => setCurrentTab('home')}
      >
        <Home size={22} />
        <span>{t.navHome}</span>
      </button>

      <button
        className={`nav-item ${currentTab === 'chat' ? 'active' : ''}`}
        onClick={() => setCurrentTab('chat')}
      >
        <MessageSquare size={22} />
        <span>{t.navChat}</span>
      </button>

      <button
        className={`nav-item ${currentTab === 'disease' ? 'active' : ''}`}
        onClick={() => setCurrentTab('disease')}
      >
        <ScanLine size={22} />
        <span>{t.navDisease}</span>
      </button>

      <button
        className={`nav-item ${currentTab === 'weather' ? 'active' : ''}`}
        onClick={() => setCurrentTab('weather')}
      >
        <CloudSun size={22} />
        <span>{t.navWeather}</span>
      </button>

      <button
        className={`nav-item ${currentTab === 'land' ? 'active' : ''}`}
        onClick={() => setCurrentTab('land')}
      >
        <Layers size={22} />
        <span>{t.navLand}</span>
      </button>

      <button
        className={`nav-item ${currentTab === 'profile' ? 'active' : ''}`}
        onClick={() => setCurrentTab('profile')}
      >
        <User size={22} />
        <span>{t.navProfile}</span>
      </button>
    </nav>
  );
};
