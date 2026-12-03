import React, { createContext, useContext, useState, useEffect, type ReactNode } from 'react';
import { authService } from '../services/authService';
import { api, SESSION_EXPIRED_EVENT } from '../services/api';
import type { User, Language, AuthContextType } from '../types';

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const LANGUAGE_STORAGE_KEY = 'agri_saarthi_language';

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(authService.getStoredToken());
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [language, setLanguageState] = useState<Language>(() => {
    return (localStorage.getItem(LANGUAGE_STORAGE_KEY) as Language) || 'kn';
  });

  const rememberLanguage = (lang: Language) => {
    setLanguageState(lang);
    localStorage.setItem(LANGUAGE_STORAGE_KEY, lang);
  };

  /** Changes the app language and saves it to the user's account (best effort when offline). */
  const setLanguage = (lang: Language) => {
    rememberLanguage(lang);
    if (authService.getStoredToken()) {
      api.put('auth/me/language', { language: lang }).catch(() => undefined);
    }
  };

  /** After login, the account's saved language wins over this device's last choice. */
  const applyProfile = (profile: User) => {
    setUser(profile);
    if (profile.language) rememberLanguage(profile.language);
  };

  useEffect(() => {
    async function loadUser() {
      const storedToken = authService.getStoredToken();
      if (!storedToken) {
        setIsLoading(false);
        return;
      }
      try {
        applyProfile(await authService.getMe());
      } catch (err) {
        console.warn('Invalid or expired token, logging out:', err);
        authService.logout();
        setUser(null);
        setToken(null);
      } finally {
        setIsLoading(false);
      }
    }
    loadUser();
    // api.ts fires this when the refresh token is also rejected.
    const onExpired = () => {
      setUser(null);
      setToken(null);
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, []);

  const login = async (phone: string, pass: string) => {
    setIsLoading(true);
    try {
      const data = await authService.login(phone, pass);
      setToken(data.access_token);
      applyProfile(await authService.getMe());
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (phone: string, pass: string) => {
    setIsLoading(true);
    try {
      const data = await authService.register(phone, pass);
      setToken(data.access_token);
      // New account: save the language the farmer already picked on the login screen.
      await api.put('auth/me/language', { language }).catch(() => undefined);
      setUser(await authService.getMe());
    } finally {
      setIsLoading(false);
    }
  };

  const logout = () => {
    authService.logout();
    setUser(null);
    setToken(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!user,
        isLoading,
        language,
        setLanguage,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
