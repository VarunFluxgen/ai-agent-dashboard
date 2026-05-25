import React from 'react';
import { Box, AppBar, Toolbar, Typography, Button } from '@mui/material';
import { Logout as LogoutIcon, Insights as InsightsIcon } from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import SkillSelector from '../components/SkillSelector';

const Dashboard: React.FC = () => {
  const { logout } = useAuth();
  const navigate = useNavigate();

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
      <AppBar position="static" elevation={1}>
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1, fontWeight: 600 }}>
            Aquagen AI Dashboard
          </Typography>
          <Button color="inherit" startIcon={<InsightsIcon />} onClick={() => navigate('/insights')} sx={{ mr: 1 }}>
            Insights
          </Button>
          <Button color="inherit" startIcon={<LogoutIcon />} onClick={logout}>
            Logout
          </Button>
        </Toolbar>
      </AppBar>
      <SkillSelector />
    </Box>
  );
};

export default Dashboard;