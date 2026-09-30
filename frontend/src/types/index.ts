export type Language = 'kn' | 'hi' | 'te' | 'en';

export interface User {
  id: number;
  phone: string;
  created_at: string;
}

export interface Farmer {
  id: number;
  owner_id?: number | null;
  name: string;
  phone: string;
  language: string;
  latitude?: number | null;
  longitude?: number | null;
}

export interface FarmerCreate {
  name: string;
  phone: string;
  language: string;
  latitude?: number | null;
  longitude?: number | null;
  owner_id?: number | null;
}

export interface FarmerUpdate {
  name?: string;
  phone?: string;
  language?: string;
  latitude?: number | null;
  longitude?: number | null;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
}

export interface AuthContextType {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  language: Language;
  setLanguage: (lang: Language) => void;
  login: (phone: string, pass: string) => Promise<void>;
  register: (phone: string, pass: string) => Promise<void>;
  logout: () => void;
}
