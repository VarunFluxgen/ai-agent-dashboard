import React, { useEffect, useState } from 'react';
import { Grid, Typography, Box, CircularProgress, Alert, Container } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { skillsService } from '../services/skillsService';
import { Skill } from '../types/skill';
import SkillCard from './SkillCard';
import LandingPageCard from './LandingPageCard';

const SkillSelector: React.FC = () => {
  const navigate = useNavigate();
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadSkills();
  }, []);

  const loadSkills = async () => {
    try {
      setLoading(true);
      const data = await skillsService.getSkills();
      setSkills(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load skills');
    } finally {
      setLoading(false);
    }
  };

  const handleSkillClick = (skill: Skill) => {
    if (skill.enabled) {
      navigate(`/chat/${skill.id}`);
    }
  };

  if (loading) {
    return (
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '60vh',
        }}
      >
        <CircularProgress size={60} />
      </Box>
    );
  }

  if (error) {
    return (
      <Container maxWidth="md" sx={{ mt: 4 }}>
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box sx={{ mb: 6, textAlign: 'center' }}>
        <Typography variant="h3" component="h1" gutterBottom fontWeight="700">
          AI Agent Dashboard
        </Typography>
        <Typography variant="h6" color="text.secondary" sx={{ mt: 2 }}>
          Select an AI agent to start analyzing your Aquagen data
        </Typography>
      </Box>

      <Grid container spacing={3}>
        {/* Live Summary card — always first */}
        <Grid item xs={12} sm={6} md={4} lg={3}>
          <LandingPageCard />
        </Grid>

        {skills.map((skill) => (
          <Grid item xs={12} sm={6} md={4} lg={3} key={skill.id}>
            <SkillCard skill={skill} onClick={handleSkillClick} />
          </Grid>
        ))}
      </Grid>

      {skills.length === 0 && (
        <Box sx={{ textAlign: 'center', py: 8 }}>
          <Typography variant="h6" color="text.secondary">
            No skills available
          </Typography>
        </Box>
      )}
    </Container>
  );
};

export default SkillSelector;
