import React, { createContext, useContext, useState, useEffect, type ReactNode } from 'react';
import { authService } from '../services/authService';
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

  const setLanguage = (lang: Language) => {
    setLanguageState(lang);
    localStorage.setItem(LANGUAGE_STORAGE_KEY, lang);
  };

  useEffect(() => {
    async function loadUser() {
      const storedToken = authService.getStoredToken();
      if (!storedToken) {
        setIsLoading(false);
        return;
      }
      try {
        const profile = await authService.getMe();
        setUser(profile);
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
  }, []);

  const login = async (phone: string, pass: string) => {
    setIsLoading(true);
    try {
      const data = await authService.login(phone, pass);
      setToken(data.access_token);
      const profile = await authService.getMe();
      setUser(profile);
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (phone: string, pass: string) => {
    setIsLoading(true);
    try {
      const data = await authService.register(phone, pass);
      setToken(data.access_token);
      const profile = await authService.getMe();
      setUser(profile);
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
