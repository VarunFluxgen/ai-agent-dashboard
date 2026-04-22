import React from 'react';
import { Card, CardContent, Typography, Box, Chip } from '@mui/material';
import { Skill } from '../types/skill';

interface SkillCardProps {
  skill: Skill;
  onClick: (skill: Skill) => void;
}

const SkillCard: React.FC<SkillCardProps> = ({ skill, onClick }) => {
  return (
    <Card
      onClick={() => onClick(skill)}
      sx={{
        cursor: 'pointer',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        transition: 'all 0.3s ease',
        border: `2px solid transparent`,
        '&:hover': {
          transform: 'translateY(-4px)',
          boxShadow: '0px 8px 24px rgba(0, 0, 0, 0.12)',
          borderColor: skill.color,
        },
        opacity: skill.enabled ? 1 : 0.6,
      }}
    >
      <CardContent sx={{ flexGrow: 1, p: 3 }}>
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            mb: 2,
            justifyContent: 'space-between',
          }}
        >
          <Box
            sx={{
              fontSize: '3rem',
              width: 70,
              height: 70,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              borderRadius: 2,
              bgcolor: `${skill.color}15`,
            }}
          >
            {skill.icon}
          </Box>
          {!skill.enabled && (
            <Chip
              label="Coming Soon"
              size="small"
              sx={{
                bgcolor: 'grey.200',
                color: 'grey.700',
                fontWeight: 500,
              }}
            />
          )}
        </Box>
        <Typography
          variant="h6"
          component="h3"
          gutterBottom
          fontWeight="600"
          sx={{ color: skill.color }}
        >
          {skill.name}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          {skill.description}
        </Typography>
        {skill.capabilities && skill.capabilities.length > 0 && (
          <Box sx={{ mt: 2 }}>
            {skill.capabilities.slice(0, 3).map((capability, index) => (
              <Typography
                key={index}
                variant="caption"
                sx={{
                  display: 'block',
                  color: 'text.secondary',
                  mb: 0.5,
                  '&::before': {
                    content: '"• "',
                    color: skill.color,
                    fontWeight: 'bold',
                  },
                }}
              >
                {capability}
              </Typography>
            ))}
          </Box>
        )}
      </CardContent>
    </Card>
  );
};

export default SkillCard;
