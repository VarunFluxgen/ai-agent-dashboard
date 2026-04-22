import { authService } from './authService';
import { Message, AgentThought, StreamChunk } from '../types/agent';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export interface SendMessageOptions {
  skillId: string;
  message: string;
  sessionId?: string;
  onThought?: (thought: AgentThought) => void;
  onContent?: (content: string) => void;
  onDone?: () => void;
  onError?: (error: Error) => void;
}

class ChatService {
  async sendMessage(options: SendMessageOptions): Promise<void> {
    const {
      skillId,
      message,
      sessionId,
      onThought,
      onContent,
      onDone,
      onError,
    } = options;

    try {
      const token = authService.getToken();
      if (!token) {
        throw new Error('Not authenticated');
      }

      // Construct URL with query parameters
      const url = new URL(`${API_BASE_URL}/api/chat/${skillId}/stream`);
      if (sessionId) {
        url.searchParams.append('session_id', sessionId);
      }

      // Create EventSource with authorization header
      // Note: EventSource doesn't support custom headers directly, so we pass token as query param
      url.searchParams.append('token', token);

      const eventSource = new EventSource(url.toString());

      eventSource.onopen = () => {
        console.log('SSE connection opened');
        // Send the message via POST after connection is established
        this.postMessage(skillId, message, sessionId);
      };

      eventSource.onmessage = (event) => {
        try {
          const chunk: StreamChunk = JSON.parse(event.data);

          switch (chunk.type) {
            case 'thought':
              if (onThought) {
                const thought: AgentThought = {
                  type: chunk.data.type || 'reasoning',
                  content: chunk.data.content,
                  timestamp: new Date(chunk.data.timestamp || Date.now()),
                  metadata: chunk.data.metadata,
                };
                onThought(thought);
              }
              break;

            case 'content':
              if (onContent) {
                onContent(chunk.data.content);
              }
              break;

            case 'done':
              eventSource.close();
              if (onDone) {
                onDone();
              }
              break;

            case 'error':
              eventSource.close();
              if (onError) {
                onError(new Error(chunk.data.message || 'Stream error'));
              }
              break;
          }
        } catch (error) {
          console.error('Error parsing SSE message:', error);
          if (onError) {
            onError(error as Error);
          }
        }
      };

      eventSource.onerror = (error) => {
        console.error('SSE error:', error);
        eventSource.close();
        if (onError) {
          onError(new Error('Connection error'));
        }
      };
    } catch (error) {
      if (onError) {
        onError(error as Error);
      }
      throw error;
    }
  }

  private async postMessage(
    skillId: string,
    message: string,
    sessionId?: string
  ): Promise<void> {
    try {
      const token = authService.getToken();
      if (!token) {
        throw new Error('Not authenticated');
      }

      const url = `${API_BASE_URL}/api/chat/${skillId}/message`;
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          message,
          session_id: sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to send message');
      }
    } catch (error) {
      console.error('Error posting message:', error);
      throw error;
    }
  }

  async getChatHistory(skillId: string, sessionId?: string): Promise<Message[]> {
    try {
      const token = authService.getToken();
      if (!token) {
        throw new Error('Not authenticated');
      }

      const url = new URL(`${API_BASE_URL}/api/chat/${skillId}/history`);
      if (sessionId) {
        url.searchParams.append('session_id', sessionId);
      }

      const response = await fetch(url.toString(), {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        throw new Error('Failed to fetch chat history');
      }

      const data = await response.json();
      return data.messages || [];
    } catch (error) {
      console.error('Error fetching chat history:', error);
      return [];
    }
  }
}

export const chatService = new ChatService();
