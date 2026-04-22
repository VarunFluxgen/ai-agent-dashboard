export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  thoughts?: AgentThought[];
}

export interface AgentThought {
  type: 'reasoning' | 'tool_call' | 'analysis' | 'observation';
  content: string;
  timestamp: Date;
  metadata?: Record<string, any>;
}

export interface StreamChunk {
  type: 'thought' | 'content' | 'done' | 'error';
  data: any;
}

export interface ChatSession {
  id: string;
  skillId: string;
  messages: Message[];
  createdAt: Date;
  updatedAt: Date;
}

export interface AgentStatus {
  isThinking: boolean;
  currentAction?: string;
}
