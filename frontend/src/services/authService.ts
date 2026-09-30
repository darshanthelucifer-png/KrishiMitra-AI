import { api, TOKEN_STORAGE_KEY } from './api';
import type { AuthTokens, User } from '../types';

export const authService = {
  async register(phone: string, password: string): Promise<AuthTokens> {
    const data = await api.post<AuthTokens>('/auth/register', { phone, password });
    if (data.access_token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    }
    return data;
  },

  async login(phone: string, password: string): Promise<AuthTokens> {
    const data = await api.post<AuthTokens>('/auth/login', { phone, password });
    if (data.access_token) {
      localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
    }
    return data;
  },

  async getMe(): Promise<User> {
    return api.get<User>('/auth/me');
  },

  logout(): void {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  },

  getStoredToken(): string | null {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  },
};
