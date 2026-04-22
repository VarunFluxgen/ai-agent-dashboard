export interface Skill {
  id: string;
  name: string;
  description: string;
  icon: string;
  color: string;
  category: string;
  enabled: boolean;
  systemPrompt?: string;
  capabilities?: string[];
}

export interface SkillMetadata {
  totalSkills: number;
  enabledSkills: number;
  categories: string[];
}

export const SKILL_ICONS: Record<string, string> = {
  dashboard: '📊',
  water_flow: '💧',
  water_quality: '🧪',
  energy: '⚡',
  alerts: '🚨',
  water_balance: '⚖️',
  groundwater: '🌊',
  stock: '📦',
};

export const SKILL_COLORS: Record<string, string> = {
  dashboard: '#4CAF50',      // green
  water_flow: '#2196F3',     // blue
  water_quality: '#9C27B0',  // purple
  energy: '#FF9800',         // orange
  alerts: '#F44336',         // red
  water_balance: '#00BCD4',  // cyan
  groundwater: '#3F51B5',    // indigo
  stock: '#795548',          // brown
};
