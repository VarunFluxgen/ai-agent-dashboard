import axios from 'axios';
import { authService } from './authService';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export interface InsightData {
  timestamp: string;
  period: {
    start: string;
    end: string;
    days: number;
  };
  dashboard: {
    total_devices: number;
    active_devices: number;
    offline_devices: number;
    total_consumption: number;
    device_status: Record<string, number>;
  } | null;
  alerts: {
    total: number;
    critical: number;
    warnings: number;
    recent: Array<{
      id: string;
      severity: string;
      message: string;
      timestamp: string;
    }>;
  };
  water_balance: {
    inflow: number;
    outflow: number;
    balance: number;
    efficiency: number;
  } | null;
  device_summary: {
    flow_rate: number;
    pressure: number;
    quality_score: number;
    energy_consumption: number;
  } | null;
  health_score: {
    score: number;
    status: string;
    color: string;
    factors: Array<{
      name: string;
      score: number;
      weight: number;
      impact: number;
    }>;
    timestamp: string;
  };
  key_insights: Array<{
    type: string;
    category: string;
    title: string;
    message: string;
    priority: string;
    icon: string;
  }>;
}

interface InsightsResponse {
  success: boolean;
  data: InsightData;
}

interface AIAnalysisRequest {
  query: string;
  context?: Record<string, unknown>;
}

interface AIAnalysisResponse {
  success: boolean;
  analysis: string;
  thoughts: Array<unknown>;
}

class InsightsService {
  async getInsights(): Promise<InsightData> {
    try {
      const response = await axios.get<InsightsResponse>(
        `${API_BASE_URL}/api/insights`,
        {
          headers: authService.getAuthHeader(),
          withCredentials: true,
        }
      );
      return response.data.data;
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        throw new Error(error.response?.data?.error || 'Failed to fetch insights');
      }
      throw error;
    }
  }

  async getAIAnalysis(query: string, context?: Record<string, unknown>): Promise<string> {
    try {
      const response = await axios.post<AIAnalysisResponse>(
        `${API_BASE_URL}/api/insights/ai-analysis`,
        { query, context } as AIAnalysisRequest,
        {
          headers: {
            ...authService.getAuthHeader(),
            'Content-Type': 'application/json',
          },
          withCredentials: true,
        }
      );
      return response.data.analysis;
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        throw new Error(error.response?.data?.error || 'Failed to get AI analysis');
      }
      throw error;
    }
  }
}

export const insightsService = new InsightsService();
