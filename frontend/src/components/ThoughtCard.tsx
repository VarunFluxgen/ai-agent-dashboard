import React from 'react';
import { Card, CardContent, Typography, Box, Chip } from '@mui/material';
import {
  Psychology as ReasoningIcon,
  Build as ToolIcon,
  Analytics as AnalysisIcon,
  Visibility as ObservationIcon,
} from '@mui/icons-material';
import { AgentThought } from '../types/agent';

interface ThoughtCardProps {
  thought: AgentThought;
}

const ThoughtCard: React.FC<ThoughtCardProps> = ({ thought }) => {
  const getThoughtIcon = () => {
    switch (thought.type) {
      case 'reasoning':
        return <ReasoningIcon sx={{ fontSize: 20 }} />;
      case 'tool_call':
        return <ToolIcon sx={{ fontSize: 20 }} />;
      case 'analysis':
        return <AnalysisIcon sx={{ fontSize: 20 }} />;
      case 'observation':
        return <ObservationIcon sx={{ fontSize: 20 }} />;
      default:
        return <ReasoningIcon sx={{ fontSize: 20 }} />;
    }
  };

  const getThoughtColor = () => {
    switch (thought.type) {
      case 'reasoning':
        return '#9c27b0';
      case 'tool_call':
        return '#2196f3';
      case 'analysis':
        return '#ff9800';
      case 'observation':
        return '#4caf50';
      default:
        return '#757575';
    }
  };

  const getThoughtLabel = () => {
    switch (thought.type) {
      case 'reasoning':
        return 'Reasoning';
      case 'tool_call':
        return 'Tool Call';
      case 'analysis':
        return 'Analysis';
      case 'observation':
        return 'Observation';
      default:
        return 'Thought';
    }
  };

  const color = getThoughtColor();

  return (
    <Card
      sx={{
        mb: 2,
        borderLeft: `4px solid ${color}`,
        bgcolor: `${color}08`,
        boxShadow: 'none',
      }}
    >
      <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
          <Chip
            icon={getThoughtIcon()}
            label={getThoughtLabel()}
            size="small"
            sx={{
              bgcolor: color,
              color: 'white',
              fontWeight: 500,
              '& .MuiChip-icon': {
                color: 'white',
              },
            }}
          />
          <Typography variant="caption" color="text.secondary" sx={{ ml: 'auto' }}>
            {new Date(thought.timestamp).toLocaleTimeString()}
          </Typography>
        </Box>
        <Typography
          variant="body2"
          sx={{
            color: 'text.primary',
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-word',
          }}
        >
          {thought.content}
        </Typography>
        {thought.metadata && Object.keys(thought.metadata).length > 0 && (
          <Box
            sx={{
              mt: 1,
              p: 1,
              bgcolor: 'background.paper',
              borderRadius: 1,
              fontSize: '0.75rem',
            }}
          >
            <pre style={{ margin: 0, overflow: 'auto' }}>
              {JSON.stringify(thought.metadata, null, 2)}
            </pre>
          </Box>
        )}
      </CardContent>
    </Card>
  );
};

export default ThoughtCard;
