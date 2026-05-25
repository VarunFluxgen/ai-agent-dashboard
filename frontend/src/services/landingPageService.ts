import axios from 'axios';

const AQUAGEN_BASE_URL = 'https://prod-aquagen.azurewebsites.net';
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export interface BreakdownItem {
  label: string;
  value: number;
  pct: number;
}

export interface GroundwaterUnit {
  name: string;
  level: number;
  previousLevel: number;
  change: number;
  status: string;
}

export interface AlertItem {
  id: string;
  title: string;
  body: string;
  type: string;
  importanceLevel: string;
  date: string;
  time: string;
  description?: {
    heading: string;
    status: string;
    details: string[];
  };
}

export interface LandingInsight {
  type: 'critical' | 'warning' | 'success' | 'info';
  title: string;
  message: string;
  icon: string;
}

export interface LandingPageData {
  date: string;
  unit: string;
  consumption: {
    total: number;
    limit: number | null;
    limitLabel: string;
    proratedThreshold: number | null;
    elapsedHours: number | null;
    isCurrentDay: boolean;
    breakdown: BreakdownItem[];
  };
  intake: {
    total: number;
    limit: number | null;
    limitLabel: string;
    proratedThreshold: number | null;
    elapsedHours: number | null;
    isCurrentDay: boolean;
    breakdown: BreakdownItem[];
  };
  deviceHealth: {
    uptimePercentage: number;
  };
  groundwater: {
    avgLevel: number | null;
    units: GroundwaterUnit[];
  };
  rainfall: {
    total: number;
  };
  alerts: {
    total: number;
    critical: number;        // offline devices
    warnings: number;        // general alerts (unread)
    highImportance: number;  // high-importance general alerts
    recent: AlertItem[];
    offlineCount: number;
  };
  aiSummary: string;         // raw AI text from Aquagen (if any)
  insights: LandingInsight[]; // locally generated insights from data
}

/* ─── Token helpers ─────────────────────────────────────────────── */

function getAquagenToken(): string | null {
  try {
    const stored = localStorage.getItem('auth_response');
    if (!stored) return null;
    const parsed = JSON.parse(stored);
    const token =
      parsed?.raw?.token ||
      parsed?.raw?.accessToken ||
      parsed?.tokens?.accessToken ||
      null;
    return token ? token.replace(/^Bearer\s+/i, '') : null;
  } catch {
    return null;
  }
}

function getSessionId(): string | null {
  return localStorage.getItem('session_id');
}

function todayDDMMYYYY(): string {
  const now = new Date();
  const dd = String(now.getDate()).padStart(2, '0');
  const mm = String(now.getMonth() + 1).padStart(2, '0');
  const yyyy = now.getFullYear();
  return `${dd}/${mm}/${yyyy}`;
}

/* ─── Parse alerts dict → flat list ────────────────────────────── */

function parseAlerts(alertsRaw: unknown): {
  total: number;
  critical: number;
  warnings: number;
  offlineCount: number;
  highImportance: number;
  recent: AlertItem[];
} {
  if (!alertsRaw || typeof alertsRaw !== 'object' || Array.isArray(alertsRaw)) {
    return { total: 0, critical: 0, warnings: 0, offlineCount: 0, highImportance: 0, recent: [] };
  }

  const alertsObj = alertsRaw as Record<string, unknown>;
  const general = (alertsObj['generalAlerts'] ?? {}) as Record<string, unknown>;
  const offline = (alertsObj['offlineAlerts'] ?? {}) as Record<string, unknown>;

  const generalMeta = (general['meta'] ?? {}) as Record<string, number>;
  const offlineMeta = (offline['meta'] ?? {}) as Record<string, number>;

  const totalGeneral = generalMeta['total'] ?? 0;
  const totalOffline = offlineMeta['total'] ?? 0;

  // Flatten today's + yesterday's general alerts for the recent list
  const generalAlertBuckets = (general['alerts'] ?? {}) as Record<string, unknown[]>;
  const allAlerts: AlertItem[] = [
    ...((generalAlertBuckets['today'] ?? []) as AlertItem[]),
    ...((generalAlertBuckets['yesterday'] ?? []) as AlertItem[]),
  ].slice(0, 8);

  const highImportance = allAlerts.filter((a) => a.importanceLevel === 'high').length;

  return {
    total: totalGeneral + totalOffline,
    critical: totalOffline,       // offline = critical
    warnings: totalGeneral,
    offlineCount: totalOffline,
    highImportance,
    recent: allAlerts.slice(0, 5),
  };
}

/* ─── Generate local insights from structured data ──────────────── */

function generateInsights(data: Omit<LandingPageData, 'insights'>): LandingInsight[] {
  const insights: LandingInsight[] = [];

  // 1. Consumption vs prorated threshold
  const cons = data.consumption;
  if (cons.proratedThreshold && cons.total > cons.proratedThreshold * 1.1) {
    insights.push({
      type: 'warning',
      icon: '💧',
      title: 'Consumption Above Pace',
      message: `Today's consumption (${cons.total.toFixed(1)} ${data.unit}) is ${((cons.total / cons.proratedThreshold - 1) * 100).toFixed(0)}% above the prorated threshold of ${cons.proratedThreshold.toFixed(1)} ${data.unit} for ${cons.elapsedHours}h elapsed. On track to exceed daily limit.`,
    });
  } else if (cons.limit && cons.total < cons.proratedThreshold! * 0.8) {
    insights.push({
      type: 'success',
      icon: '✅',
      title: 'Consumption On Track',
      message: `Consumption is ${cons.total.toFixed(1)} ${data.unit} — well within the ${cons.elapsedHours}h prorated threshold of ${cons.proratedThreshold!.toFixed(1)} ${data.unit}.`,
    });
  }

  // 2. Offline devices
  if (data.alerts.offlineCount > 0) {
    insights.push({
      type: 'critical',
      icon: '🔴',
      title: `${data.alerts.offlineCount} Device${data.alerts.offlineCount > 1 ? 's' : ''} Offline`,
      message: `${data.alerts.offlineCount} device${data.alerts.offlineCount > 1 ? 's are' : ' is'} currently offline. Check connectivity and power status immediately.`,
    });
  } else if (data.deviceHealth.uptimePercentage >= 99.5) {
    insights.push({
      type: 'success',
      icon: '📡',
      title: 'All Devices Online',
      message: `Device uptime is ${data.deviceHealth.uptimePercentage}% — all monitoring units are reporting normally.`,
    });
  }

  // 3. High-importance alerts
  if (data.alerts.highImportance > 0) {
    const sample = data.alerts.recent.filter((a) => a.importanceLevel === 'high').slice(0, 2);
    const sampleText = sample.map((a) => a.body).join('; ');
    insights.push({
      type: 'warning',
      icon: '⚠️',
      title: `${data.alerts.highImportance} High-Priority Alert${data.alerts.highImportance > 1 ? 's' : ''}`,
      message: sampleText || `${data.alerts.highImportance} high-priority alerts require attention today.`,
    });
  }

  // 4. Quality threshold breaches
  const qualityAlerts = data.alerts.recent.filter((a) => a.type?.includes('quality'));
  if (qualityAlerts.length > 0) {
    insights.push({
      type: 'warning',
      icon: '🧪',
      title: 'Water Quality Threshold Breaches',
      message: qualityAlerts[0].description?.details?.join(' · ') ||
        `${qualityAlerts.length} water quality parameter${qualityAlerts.length > 1 ? 's have' : ' has'} exceeded safe thresholds today.`,
    });
  }

  // 5. Groundwater
  const gw = data.groundwater;
  if (gw.units.length > 0) {
    const gwUnit = gw.units[0];
    if (gwUnit.status === 'Low Risk') {
      insights.push({
        type: 'info',
        icon: '🌊',
        title: 'Groundwater Level Stable',
        message: `Piezometer Well at ${gwUnit.level}m — same as previous reading. Status: ${gwUnit.status}.`,
      });
    } else {
      insights.push({
        type: 'warning',
        icon: '🌊',
        title: `Groundwater ${gwUnit.status}`,
        message: `Piezometer Well at ${gwUnit.level}m (was ${gwUnit.previousLevel}m). Change: ${gwUnit.change > 0 ? '+' : ''}${gwUnit.change}m.`,
      });
    }
  }

  // 6. Intake vs limit
  const intake = data.intake;
  if (intake.limit && intake.proratedThreshold && intake.total > intake.proratedThreshold * 1.1) {
    insights.push({
      type: 'warning',
      icon: '🚰',
      title: 'Intake Above Pace',
      message: `Total intake (${intake.total.toFixed(1)} ${data.unit}) exceeds the prorated threshold of ${intake.proratedThreshold.toFixed(1)} ${data.unit}. Sources: ${intake.breakdown.map((b) => `${b.label} ${b.pct}%`).join(', ')}.`,
    });
  }

  // 7. Rainfall
  if (data.rainfall.total > 0) {
    insights.push({
      type: 'info',
      icon: '🌧️',
      title: 'Rainfall Recorded',
      message: `${data.rainfall.total.toFixed(2)} mm of rainfall recorded today. Factor this into groundwater recharge estimates.`,
    });
  }

  return insights;
}

/* ─── Structure raw API response ───────────────────────────────── */

function structureData(raw: Record<string, unknown>, date: string): LandingPageData {
  const data = (raw['data'] ?? {}) as Record<string, unknown>;
  const summary = (data['summaryData'] ?? {}) as Record<string, unknown>;
  const siUnit = (data['siUnit'] ?? {}) as Record<string, string>;
  const unitLabel = siUnit['SOURCE_CATEGORY'] ?? 'm³';

  const consumption = (summary['consumption'] ?? {}) as Record<string, unknown>;
  const consPie = (consumption['pieChart'] ?? { items: [] }) as {
    items: Array<{ title: string; value: number; percentage: number }>;
  };

  const intake = (summary['intake'] ?? {}) as Record<string, unknown>;
  const intakePie = (intake['pieChart'] ?? { items: [] }) as {
    items: Array<{ title: string; value: number; percentage: number }>;
  };

  const deviceHealth = (summary['deviceHealth'] ?? {}) as Record<string, number>;
  const groundwater = (summary['groundwater'] ?? {}) as Record<string, unknown>;
  const gwUnits = (groundwater['units'] ?? []) as Array<Record<string, unknown>>;
  const rain = (summary['rainWater'] ?? {}) as Record<string, unknown>;

  const alertsParsed = parseAlerts(data['alerts']);
  const aiSummary = (data['aiSummary'] as string) || (data['ai_summary'] as string) || '';

  const structured: Omit<LandingPageData, 'insights'> = {
    date,
    unit: unitLabel,
    consumption: {
      total: (consumption['total'] as number) ?? 0,
      limit: (consumption['limit'] as number) ?? null,
      limitLabel: (consumption['limitDisplayValue'] as string) ?? '',
      proratedThreshold: (consumption['proratedThreshold'] as number) ?? null,
      elapsedHours: (consumption['elapsedHours'] as number) ?? null,
      isCurrentDay: (consumption['isCurrentDay'] as boolean) ?? false,
      breakdown: consPie.items.map((it) => ({
        label: it.title,
        value: it.value,
        pct: it.percentage,
      })),
    },
    intake: {
      total: (intake['total'] as number) ?? 0,
      limit: (intake['limit'] as number) ?? null,
      limitLabel: (intake['limitDisplayValue'] as string) ?? '',
      proratedThreshold: (intake['partialDayThreshold'] as number) ?? null,
      elapsedHours: (intake['elapsedHours'] as number) ?? null,
      isCurrentDay: (intake['isCurrentDay'] as boolean) ?? false,
      breakdown: intakePie.items.map((it) => ({
        label: it.title,
        value: it.value,
        pct: it.percentage,
      })),
    },
    deviceHealth: {
      uptimePercentage: (deviceHealth['uptimePercentage'] as number) ?? 0,
    },
    groundwater: {
      avgLevel: (groundwater['avgLevel'] as number) ?? null,
      units: gwUnits.map((u) => ({
        name: u['unitName'] as string,
        level: u['level'] as number,
        previousLevel: u['previousLevel'] as number,
        change: (u['changeInLevel'] as number) ?? 0,
        status: u['status'] as string,
      })),
    },
    rainfall: {
      total: (rain['total'] as number) ?? 0,
    },
    alerts: alertsParsed,
    aiSummary,
  };

  return {
    ...structured,
    insights: generateInsights(structured),
  };
}

/* ─── Service class ─────────────────────────────────────────────── */

class LandingPageService {
  async getData(date?: string, type = 'DATE'): Promise<LandingPageData> {
    const sessionId = getSessionId();
    if (!sessionId) throw new Error('No session — please log in again');

    const resolvedDate = date ?? todayDDMMYYYY();

    // Call our backend proxy — avoids CORS hitting Aquagen directly from the browser
    const response = await axios.get(`${API_BASE_URL}/api/landing-page`, {
      params: { date: resolvedDate, type },
      headers: { 'X-Session-ID': sessionId },
    });

    return structureData(response.data as Record<string, unknown>, resolvedDate);
  }

  /** Ask the backend AI agent for a deeper analysis of the landing data */
  async getAIAnalysis(landingData: LandingPageData): Promise<string> {
    const sessionId = getSessionId();
    if (!sessionId) throw new Error('No session — please log in again');

    const summary = `
Date: ${landingData.date}
Unit: ${landingData.unit}
Consumption: ${landingData.consumption.total} / ${landingData.consumption.limit} ${landingData.unit} (${landingData.consumption.elapsedHours}h elapsed, prorated threshold: ${landingData.consumption.proratedThreshold})
Intake: ${landingData.intake.total} / ${landingData.intake.limit} ${landingData.unit}
Intake sources: ${landingData.intake.breakdown.map((b) => `${b.label}: ${b.value} (${b.pct}%)`).join(', ')}
Consumption breakdown: ${landingData.consumption.breakdown.map((b) => `${b.label}: ${b.value} (${b.pct}%)`).join(', ')}
Device uptime: ${landingData.deviceHealth.uptimePercentage}%
Offline devices: ${landingData.alerts.offlineCount}
Total alerts today: ${landingData.alerts.total} (${landingData.alerts.highImportance} high-priority)
Groundwater: ${landingData.groundwater.avgLevel}m avg (${landingData.groundwater.units[0]?.status ?? 'N/A'})
Rainfall: ${landingData.rainfall.total} mm
Recent alerts: ${landingData.alerts.recent.map((a) => a.body).join('; ')}
    `.trim();

    const response = await axios.post(
      `${API_BASE_URL}/api/insights/ai-analysis`,
      {
        query: `Analyze this water system data and provide actionable insights:\n\n${summary}`,
      },
      {
        headers: {
          'Content-Type': 'application/json',
          'X-Session-ID': sessionId,
        },
      }
    );

    return response.data.analysis ?? '';
  }
}

export const landingPageService = new LandingPageService();
