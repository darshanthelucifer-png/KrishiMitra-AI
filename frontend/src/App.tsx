import React, { useState } from 'react';
import { AuthProvider } from './hooks/useAuth';
import { Navbar } from './components/Navbar';
import { BottomNav } from './components/BottomNav';
import { Home } from './pages/Home';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Profile } from './pages/Profile';
import { Chat } from './pages/Chat';
import { DiseaseCheck } from './pages/DiseaseCheck';
import { WeatherView } from './pages/WeatherView';
import { LandVisualizer } from './pages/LandVisualizer';

const MainLayout: React.FC = () => {
  const [currentTab, setCurrentTab] = useState<string>('home');

  const renderContent = () => {
    switch (currentTab) {
      case 'home':
        return <Home setCurrentTab={setCurrentTab} />;
      case 'login':
        return <Login setCurrentTab={setCurrentTab} />;
      case 'register':
        return <Register setCurrentTab={setCurrentTab} />;
      case 'profile':
        return <Profile />;
      case 'chat':
        return <Chat setCurrentTab={setCurrentTab} />;
      case 'disease':
        return <DiseaseCheck setCurrentTab={setCurrentTab} />;
      case 'weather':
        return <WeatherView />;
      case 'land':
        return <LandVisualizer setCurrentTab={setCurrentTab} />;
      default:
        return <Home setCurrentTab={setCurrentTab} />;
    }
  };

  return (
    <div className="app-container">
      <Navbar currentTab={currentTab} setCurrentTab={setCurrentTab} />
      <main style={{ flex: 1, paddingTop: '12px' }}>
        {renderContent()}
      </main>
      <BottomNav currentTab={currentTab} setCurrentTab={setCurrentTab} />
    </div>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <MainLayout />
    </AuthProvider>
  );
}
