const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// App-Identity Signature Header:
// Note: This header is a client-side obfuscation measure to slow down automated scripts
// from hitting the public backend API directly. It is NOT real authentication; a determined
// reverse-engineer can extract this value from the APK. Real security resides in JWT authentication,
// backend input validation, rate limiting, and zero secrets in the client.
export const APP_CLIENT_KEY = import.meta.env.VITE_APP_CLIENT_KEY || 'agrisaarthi-app-v1-client';
export const TOKEN_STORAGE_KEY = 'agri_saarthi_jwt_token';

export class ApiError extends Error {
  status: number;
  data: any;

  constructor(status: number, message: string, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

export async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = typeof localStorage !== 'undefined' ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
  
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    'X-App-Client-Key': APP_CLIENT_KEY,
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  // Ensure clean URL joining without double slashes
  const url = `${API_BASE_URL.replace(/\/+$/, '')}/${endpoint.replace(/^\/+/, '')}`;

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return {} as T;
  }

  const responseData = await response.json().catch(() => null);

  if (!response.ok) {
    const errorMsg =
      responseData?.detail ||
      (Array.isArray(responseData?.detail) ? responseData.detail[0]?.msg : null) ||
      `Request failed with status ${response.status}`;
    throw new ApiError(response.status, errorMsg, responseData);
  }

  return responseData as T;
}

export const api = {
  get: <T>(endpoint: string) => request<T>(endpoint, { method: 'GET' }),
  post: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
  put: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, { method: 'PUT', body: body ? JSON.stringify(body) : undefined }),
  delete: <T>(endpoint: string) => request<T>(endpoint, { method: 'DELETE' }),
};
