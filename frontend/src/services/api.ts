// Dev builds fall back to the local backend; production builds must set VITE_API_URL.
export const API_BASE_URL: string =
  import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '');

// App-identity header: a speed bump against naive scripts, NOT authentication. It ships in the
// APK and can be extracted. Real protection is the backend: JWT, rate limits, validation.
export const APP_CLIENT_KEY = import.meta.env.VITE_APP_CLIENT_KEY || 'agrisaarthi-app-v1-client';
export const TOKEN_STORAGE_KEY = 'agri_saarthi_jwt_token';
export const REFRESH_STORAGE_KEY = 'agri_saarthi_refresh_token';
/** Fired when the session can no longer be refreshed; useAuth listens and logs out. */
export const SESSION_EXPIRED_EVENT = 'agrisaarthi:session-expired';

/** Error kinds the UI maps to friendly, translated messages. */
export type ApiErrorKind = 'offline' | 'rate_limited' | 'busy' | 'auth' | 'too_large' | 'client' | 'server';

export class ApiError extends Error {
  status: number;
  kind: ApiErrorKind;
  data: any;

  constructor(status: number, message: string, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
    this.kind = kindFor(status);
  }
}

function kindFor(status: number): ApiErrorKind {
  if (status === 0) return 'offline';
  if (status === 401 || status === 403) return 'auth';
  if (status === 413) return 'too_large';
  if (status === 429) return 'rate_limited';
  if (status === 502 || status === 503 || status === 504) return 'busy';
  return status >= 500 ? 'server' : 'client';
}

const url = (endpoint: string) => `${API_BASE_URL.replace(/\/+$/, '')}/${endpoint.replace(/^\/+/, '')}`;

export function storeTokens(access: string, refresh?: string | null) {
  localStorage.setItem(TOKEN_STORAGE_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_STORAGE_KEY, refresh);
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(REFRESH_STORAGE_KEY);
}

let refreshInFlight: Promise<boolean> | null = null;

/** Exchanges the refresh token for new tokens once; concurrent 401s share one refresh call. */
async function tryRefresh(): Promise<boolean> {
  const refresh = localStorage.getItem(REFRESH_STORAGE_KEY);
  if (!refresh) return false;
  refreshInFlight ??= (async () => {
    try {
      const res = await fetch(url('auth/refresh'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-App-Client-Key': APP_CLIENT_KEY },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      storeTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

export async function request<T>(endpoint: string, options: RequestInit = {}, retried = false): Promise<T> {
  const token = typeof localStorage !== 'undefined' ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
  const isForm = options.body instanceof FormData;
  const headers: Record<string, string> = {
    ...(isForm ? {} : { 'Content-Type': 'application/json' }),
    'X-App-Client-Key': APP_CLIENT_KEY,
    ...(options.headers as Record<string, string>),
  };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(url(endpoint), { ...options, headers });
  } catch {
    throw new ApiError(0, 'Network unavailable');
  }

  if (response.status === 401 && !retried && !endpoint.replace(/^\/+/, '').startsWith('auth/')) {
    if (await tryRefresh()) return request<T>(endpoint, options, true);
    clearTokens();
    window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
  }

  if (response.status === 204) return {} as T;

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = Array.isArray(data?.detail) ? data.detail[0]?.msg : data?.detail;
    throw new ApiError(response.status, detail || `Request failed with status ${response.status}`, data);
  }
  return data as T;
}

export const api = {
  get: <T>(endpoint: string) => request<T>(endpoint, { method: 'GET' }),
  post: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
  put: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, { method: 'PUT', body: body ? JSON.stringify(body) : undefined }),
  delete: <T>(endpoint: string) => request<T>(endpoint, { method: 'DELETE' }),
  /** multipart/form-data upload (images, audio). */
  upload: <T>(endpoint: string, form: FormData) => request<T>(endpoint, { method: 'POST', body: form }),
};
