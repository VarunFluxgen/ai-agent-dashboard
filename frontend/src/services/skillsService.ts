import axios from 'axios';
import { authService } from './authService';
import { Skill } from '../types/skill';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

interface SkillsResponse {
  skills: Skill[];
  count: number;
}

class SkillsService {
  async getSkills(): Promise<Skill[]> {
    try {
      const response = await axios.get<SkillsResponse>(
        `${API_BASE_URL}/api/skills`,
        {
          headers: authService.getAuthHeader(),
        }
      );
      return response.data.skills;
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        throw new Error(error.response?.data?.error || 'Failed to fetch skills');
      }
      throw error;
    }
  }

  async getSkillById(skillId: string): Promise<Skill> {
    try {
      const response = await axios.get<Skill>(
        `${API_BASE_URL}/api/skills/${skillId}`,
        {
          headers: authService.getAuthHeader(),
        }
      );
      return response.data;
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        throw new Error(error.response?.data?.error || 'Failed to fetch skill');
      }
      throw error;
    }
  }
}

export const skillsService = new SkillsService();
