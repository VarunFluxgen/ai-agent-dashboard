import React, { useState, useEffect } from 'react';
import { Box, Paper } from '@mui/material';
import { chatService } from '../services/chatService';
import { Message, AgentThought } from '../types/agent';
import MessageList from './MessageList';
import MessageInput from './MessageInput';

interface ChatWindowProps {
  skillId: string;
  sessionId?: string;
}

const ChatWindow: React.FC<ChatWindowProps> = ({ skillId, sessionId }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isThinking, setIsThinking] = useState(false);
  const [currentThoughts, setCurrentThoughts] = useState<AgentThought[]>([]);

  useEffect(() => {
    loadChatHistory();
  }, [skillId, sessionId]);

  const loadChatHistory = async () => {
    try {
      const history = await chatService.getChatHistory(skillId, sessionId);
      setMessages(history);
    } catch (error) {
      console.error('Failed to load chat history:', error);
    }
  };

  const handleSendMessage = async (content: string) => {
    // Add user message
    const userMessage: Message = {
      id: `user-${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsThinking(true);
    setCurrentThoughts([]);

    try {
      let assistantContent = '';
      const assistantThoughts: AgentThought[] = [];

      await chatService.sendMessage({
        skillId,
        message: content,
        sessionId,
        onThought: (thought) => {
          assistantThoughts.push(thought);
          setCurrentThoughts([...assistantThoughts]);
        },
        onContent: (chunk) => {
          assistantContent += chunk;
        },
        onDone: () => {
          const assistantMessage: Message = {
            id: `assistant-${Date.now()}`,
            role: 'assistant',
            content: assistantContent,
            timestamp: new Date(),
            thoughts: assistantThoughts,
          };
          setMessages((prev) => [...prev, assistantMessage]);
          setIsThinking(false);
          setCurrentThoughts([]);
        },
        onError: (error) => {
          console.error('Chat error:', error);
          const errorMessage: Message = {
            id: `error-${Date.now()}`,
            role: 'assistant',
            content: `Error: ${error.message}`,
            timestamp: new Date(),
          };
          setMessages((prev) => [...prev, errorMessage]);
          setIsThinking(false);
          setCurrentThoughts([]);
        },
      });
    } catch (error) {
      console.error('Failed to send message:', error);
      setIsThinking(false);
      setCurrentThoughts([]);
    }
  };

  return (
    <Paper
      sx={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        borderRadius: 2,
        overflow: 'hidden',
      }}
    >
      <MessageList
        messages={messages}
        isThinking={isThinking}
        thinkingMessage={
          currentThoughts.length > 0
            ? currentThoughts[currentThoughts.length - 1].content
            : 'Thinking...'
        }
      />
      <MessageInput onSendMessage={handleSendMessage} disabled={isThinking} />
    </Paper>
  );
};

export default ChatWindow;
