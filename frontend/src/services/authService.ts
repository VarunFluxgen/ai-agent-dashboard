import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface AuthUser {
  username: string;
  userId: string;
  email?: string;
  role?: string;
  permissions?: string[];
}

export interface AuthIndustry {
  industryId?: string;
  industryName?: string;
  sector?: string;
  industryType?: string;
  timezone?: string;
  logo?: string;
  startDate?: string;
}

export interface AuthComputed {
  totalUnits: number;
  dataScale?: string;
  enabledServices: string[];
  hasQuality: boolean;
  hasEnergy: boolean;
  hasWater: boolean;
}

export interface AuthResponse {
  status: string;
  session_id: string;
  user: AuthUser;
  industry: AuthIndustry;
  computed: AuthComputed;
  units: unknown[];
  services: unknown[];
  tokens: {
    expiresAt?: string;
  };
  raw: Record<string, unknown>; // Full Aquagen login response
}

class AuthService {
  private sessionId: string | null = null;
  private fullResponse: AuthResponse | null = null;

  constructor() {
    // Restore session from localStorage on page reload
    this.sessionId = localStorage.getItem('session_id');
    const stored = localStorage.getItem('auth_response');
    if (stored) {
      try {
        this.fullResponse = JSON.parse(stored);
      } catch {
        this.fullResponse = null;
      }
    }
  }

  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    try {
      const response = await axios.post<AuthResponse>(
        `${API_BASE_URL}/api/auth/login`,
        {
          username: credentials.username,
          password: credentials.password,
        },
        {
          headers: { 'Content-Type': 'application/json' },
        }
      );

      this.sessionId = response.data.session_id;
      this.fullResponse = response.data;

      // Persist to localStorage
      localStorage.setItem('session_id', this.sessionId);
      localStorage.setItem('auth_response', JSON.stringify(response.data));
      // Backward compat keys
      localStorage.setItem('user', JSON.stringify(response.data.user));

      return response.data;
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        throw new Error(error.response?.data?.error || 'Login failed');
      }
      throw error;
    }
  }

  async logout(): Promise<void> {
    try {
      if (this.sessionId) {
        await axios.post(
          `${API_BASE_URL}/api/auth/logout`,
          { session_id: this.sessionId },
          { headers: { 'Content-Type': 'application/json' } }
        );
      }
    } catch {
      // Ignore errors — clear local state regardless
    } finally {
      this.sessionId = null;
      this.fullResponse = null;
      localStorage.removeItem('session_id');
      localStorage.removeItem('auth_response');
      localStorage.removeItem('user');
    }
  }

  getSessionId(): string | null {
    return this.sessionId;
  }

  /** Backward compat — returns session_id */
  getToken(): string | null {
    return this.sessionId;
  }

  /** Full login response including raw Aquagen data */
  getFullResponse(): AuthResponse | null {
    return this.fullResponse;
  }

  /** Quick access to user context */
  getUser(): AuthUser | null {
    return this.fullResponse?.user ?? null;
  }

  /** Quick access to industry context */
  getIndustry(): AuthIndustry | null {
    return this.fullResponse?.industry ?? null;
  }

  /** Quick access to computed context (units, services, etc.) */
  getComputed(): AuthComputed | null {
    return this.fullResponse?.computed ?? null;
  }

  /** Raw Aquagen login response */
  getRawResponse(): Record<string, unknown> | null {
    return this.fullResponse?.raw ?? null;
  }

  isAuthenticated(): boolean {
    return this.sessionId !== null;
  }

  /** Returns the X-Session-ID header for authenticated requests */
  getAuthHeader(): Record<string, string> {
    if (!this.sessionId) return {};
    return { 'X-Session-ID': this.sessionId };
  }
}

export const authService = new AuthService();