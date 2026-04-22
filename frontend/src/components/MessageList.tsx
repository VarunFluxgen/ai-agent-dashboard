import React, { useEffect, useRef } from 'react';
import { Box, Paper, Typography, Avatar, CircularProgress } from '@mui/material';
import {
  Person as UserIcon,
  SmartToy as BotIcon,
} from '@mui/icons-material';
import { Message } from '../types/agent';
import ThoughtCard from './ThoughtCard';

interface MessageListProps {
  messages: Message[];
  isThinking?: boolean;
  thinkingMessage?: string;
}

const MessageList: React.FC<MessageListProps> = ({
  messages,
  isThinking = false,
  thinkingMessage = 'Thinking...',
}) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isThinking]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <Box
      sx={{
        flexGrow: 1,
        overflow: 'auto',
        p: 3,
        display: 'flex',
        flexDirection: 'column',
        gap: 2,
      }}
    >
      {messages.length === 0 && !isThinking && (
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            height: '100%',
            textAlign: 'center',
          }}
        >
          <Box>
            <BotIcon sx={{ fontSize: 80, color: 'text.disabled', mb: 2 }} />
            <Typography variant="h6" color="text.secondary">
              Start a conversation with the AI agent
            </Typography>
            <Typography variant="body2" color="text.disabled" sx={{ mt: 1 }}>
              Ask questions about your data and get intelligent insights
            </Typography>
          </Box>
        </Box>
      )}

      {messages.map((message) => (
        <Box key={message.id}>
          <Box
            sx={{
              display: 'flex',
              justifyContent: message.role === 'user' ? 'flex-end' : 'flex-start',
              mb: 1,
            }}
          >
            <Box
              sx={{
                display: 'flex',
                gap: 1,
                maxWidth: '80%',
                flexDirection: message.role === 'user' ? 'row-reverse' : 'row',
              }}
            >
              <Avatar
                sx={{
                  bgcolor: message.role === 'user' ? 'primary.main' : 'secondary.main',
                  width: 36,
                  height: 36,
                }}
              >
                {message.role === 'user' ? (
                  <UserIcon sx={{ fontSize: 20 }} />
                ) : (
                  <BotIcon sx={{ fontSize: 20 }} />
                )}
              </Avatar>
              <Paper
                sx={{
                  p: 2,
                  bgcolor:
                    message.role === 'user' ? 'primary.main' : 'background.paper',
                  color: message.role === 'user' ? 'white' : 'text.primary',
                  borderRadius: 2,
                  boxShadow: 1,
                }}
              >
                <Typography
                  variant="body1"
                  sx={{
                    whiteSpace: 'pre-wrap',
                    wordBreak: 'break-word',
                  }}
                >
                  {message.content}
                </Typography>
                <Typography
                  variant="caption"
                  sx={{
                    display: 'block',
                    mt: 1,
                    opacity: 0.7,
                  }}
                >
                  {new Date(message.timestamp).toLocaleTimeString()}
                </Typography>
              </Paper>
            </Box>
          </Box>

          {message.role === 'assistant' &&
            message.thoughts &&
            message.thoughts.length > 0 && (
              <Box sx={{ ml: 6, mt: 1 }}>
                {message.thoughts.map((thought, index) => (
                  <ThoughtCard key={index} thought={thought} />
                ))}
              </Box>
            )}
        </Box>
      ))}

      {isThinking && (
        <Box
          sx={{
            display: 'flex',
            gap: 1,
            maxWidth: '80%',
          }}
        >
          <Avatar
            sx={{
              bgcolor: 'secondary.main',
              width: 36,
              height: 36,
            }}
          >
            <BotIcon sx={{ fontSize: 20 }} />
          </Avatar>
          <Paper
            sx={{
              p: 2,
              bgcolor: 'background.paper',
              borderRadius: 2,
              boxShadow: 1,
              display: 'flex',
              alignItems: 'center',
              gap: 2,
            }}
          >
            <CircularProgress size={20} />
            <Typography variant="body1">{thinkingMessage}</Typography>
          </Paper>
        </Box>
      )}

      <div ref={messagesEndRef} />
    </Box>
  );
};

export default MessageList;
