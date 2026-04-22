import React, { useEffect, useState } from 'react';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  Button,
  Container,
  Grid,
  Card,
  CardContent,
  CircularProgress,
  Alert,
  Chip,
  LinearProgress,
  IconButton,
  Paper,
  Divider,
  TextField,
} from '@mui/material';
import {
  Logout as LogoutIcon,
  ArrowBack as ArrowBackIcon,
  Refresh as RefreshIcon,
  AutoAwesome as AIIcon,
  TrendingUp,
  Warning,
  CheckCircle,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { insightsService, type InsightData } from '../services/insightsService';

const InsightsPage: React.FC = () => {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [insights, setInsights] = useState<InsightData | null>(null);
  const [aiQuery, setAiQuery] = useState('');
  const [aiAnalysis, setAiAnalysis] = useState<string | null>(null);
  const [aiLoading, setAiLoading] = useState(false);

  const loadInsights = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await insightsService.getInsights();
      setInsights(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load insights');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInsights();
  }, []);

  const handleLogout = () => {
    logout();
  };

  const handleBack = () => {
    navigate('/');
  };

  const handleRefresh = () => {
    loadInsights();
  };

  const handleAIAnalysis = async () => {
    if (!aiQuery.trim()) return;

    try {
      setAiLoading(true);
      const analysis = await insightsService.getAIAnalysis(aiQuery);
      setAiAnalysis(analysis);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to get AI analysis');
    } finally {
      setAiLoading(false);
    }
  };

  const getInsightIcon = (type: string) => {
    switch (type) {
      case 'success':
        return <CheckCircle sx={{ color: '#4CAF50' }} />;
      case 'warning':
        return <Warning sx={{ color: '#FF9800' }} />;
      case 'critical':
        return <ErrorIcon sx={{ color: '#F44336' }} />;
      default:
        return <TrendingUp sx={{ color: '#2196F3' }} />;
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'critical':
        return 'error';
      case 'high':
        return 'warning';
      case 'medium':
        return 'info';
      default:
        return 'default';
    }
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
      <AppBar position="static" elevation={1}>
        <Toolbar>
          <IconButton
            edge="start"
            color="inherit"
            onClick={handleBack}
            sx={{ mr: 2 }}
          >
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1, fontWeight: 600 }}>
            System Insights
          </Typography>
          <IconButton color="inherit" onClick={handleRefresh} sx={{ mr: 1 }}>
            <RefreshIcon />
          </IconButton>
          <Button
            color="inherit"
            startIcon={<LogoutIcon />}
            onClick={handleLogout}
          >
            Logout
          </Button>
        </Toolbar>
      </AppBar>

      <Container maxWidth="xl" sx={{ py: 4 }}>
        {loading && (
          <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '50vh' }}>
            <CircularProgress size={60} />
          </Box>
        )}

        {error && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error}
          </Alert>
        )}

        {!loading && insights && (
          <>
            {/* Health Score Section */}
            <Grid container spacing={3} sx={{ mb: 4 }}>
              <Grid item xs={12} md={4}>
                <Card elevation={3}>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      System Health Score
                    </Typography>
                    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', my: 3 }}>
                      <Box sx={{ position: 'relative', display: 'inline-flex' }}>
                        <CircularProgress
                          variant="determinate"
                          value={insights.health_score.score}
                          size={120}
                          thickness={4}
                          sx={{ color: insights.health_score.color }}
                        />
                        <Box
                          sx={{
                            top: 0,
                            left: 0,
                            bottom: 0,
                            right: 0,
                            position: 'absolute',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            flexDirection: 'column',
                          }}
                        >
                          <Typography variant="h4" component="div" fontWeight="bold">
                            {insights.health_score.score}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            / 100
                          </Typography>
                        </Box>
                      </Box>
                    </Box>
                    <Box sx={{ textAlign: 'center' }}>
                      <Chip
                        label={insights.health_score.status.toUpperCase()}
                        sx={{
                          bgcolor: insights.health_score.color,
                          color: 'white',
                          fontWeight: 'bold',
                        }}
                      />
                    </Box>
                  </CardContent>
                </Card>
              </Grid>

              <Grid item xs={12} md={8}>
                <Card elevation={3}>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      Health Factors
                    </Typography>
                    {insights.health_score.factors.map((factor, index) => (
                      <Box key={index} sx={{ mb: 2 }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                          <Typography variant="body2">{factor.name}</Typography>
                          <Typography variant="body2" fontWeight="bold">
                            {factor.score.toFixed(1)}%
                          </Typography>
                        </Box>
                        <LinearProgress
                          variant="determinate"
                          value={factor.score}
                          sx={{
                            height: 8,
                            borderRadius: 4,
                            bgcolor: 'grey.200',
                            '& .MuiLinearProgress-bar': {
                              bgcolor: factor.score >= 75 ? '#4CAF50' : factor.score >= 50 ? '#FF9800' : '#F44336',
                            },
                          }}
                        />
                        <Typography variant="caption" color="text.secondary">
                          Weight: {factor.weight}% | Impact: {factor.impact.toFixed(1)}
                        </Typography>
                      </Box>
                    ))}
                  </CardContent>
                </Card>
              </Grid>
            </Grid>

            {/* Dashboard Summary */}
            {insights.dashboard && (
              <Grid container spacing={3} sx={{ mb: 4 }}>
                <Grid item xs={12}>
                  <Typography variant="h5" gutterBottom fontWeight="600">
                    Device Overview
                  </Typography>
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                  <Card>
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Total Devices
                      </Typography>
                      <Typography variant="h3" fontWeight="bold">
                        {insights.dashboard.total_devices}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                  <Card sx={{ bgcolor: '#E8F5E9' }}>
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Active Devices
                      </Typography>
                      <Typography variant="h3" fontWeight="bold" color="#4CAF50">
                        {insights.dashboard.active_devices}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                  <Card sx={{ bgcolor: '#FFEBEE' }}>
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Offline Devices
                      </Typography>
                      <Typography variant="h3" fontWeight="bold" color="#F44336">
                        {insights.dashboard.offline_devices}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
                <Grid item xs={12} sm={6} md={3}>
                  <Card>
                    <CardContent>
                      <Typography color="text.secondary" gutterBottom>
                        Total Consumption
                      </Typography>
                      <Typography variant="h3" fontWeight="bold">
                        {insights.dashboard.total_consumption.toFixed(1)}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
              </Grid>
            )}

            {/* Alerts Summary */}
            <Grid container spacing={3} sx={{ mb: 4 }}>
              <Grid item xs={12}>
                <Typography variant="h5" gutterBottom fontWeight="600">
                  Alerts Summary (Last 7 Days)
                </Typography>
              </Grid>
              <Grid item xs={12} sm={4}>
                <Card>
                  <CardContent>
                    <Typography color="text.secondary" gutterBottom>
                      Total Alerts
                    </Typography>
                    <Typography variant="h3" fontWeight="bold">
                      {insights.alerts.total}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
              <Grid item xs={12} sm={4}>
                <Card sx={{ bgcolor: '#FFEBEE' }}>
                  <CardContent>
                    <Typography color="text.secondary" gutterBottom>
                      Critical
                    </Typography>
                    <Typography variant="h3" fontWeight="bold" color="#F44336">
                      {insights.alerts.critical}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
              <Grid item xs={12} sm={4}>
                <Card sx={{ bgcolor: '#FFF3E0' }}>
                  <CardContent>
                    <Typography color="text.secondary" gutterBottom>
                      Warnings
                    </Typography>
                    <Typography variant="h3" fontWeight="bold" color="#FF9800">
                      {insights.alerts.warnings}
                    </Typography>
                  </CardContent>
                </Card>
              </Grid>
            </Grid>

            {/* Key Insights */}
            <Grid container spacing={3} sx={{ mb: 4 }}>
              <Grid item xs={12}>
                <Typography variant="h5" gutterBottom fontWeight="600">
                  Key Insights
                </Typography>
              </Grid>
              {insights.key_insights.map((insight, index) => (
                <Grid item xs={12} md={6} key={index}>
                  <Card
                    elevation={2}
                    sx={{
                      borderLeft: 4,
                      borderColor:
                        insight.type === 'critical'
                          ? '#F44336'
                          : insight.type === 'warning'
                          ? '#FF9800'
                          : insight.type === 'success'
                          ? '#4CAF50'
                          : '#2196F3',
                    }}
                  >
                    <CardContent>
                      <Box sx={{ display: 'flex', alignItems: 'flex-start', mb: 1 }}>
                        <Box sx={{ mr: 2 }}>{getInsightIcon(insight.type)}</Box>
                        <Box sx={{ flexGrow: 1 }}>
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                            <Typography variant="h6" fontWeight="600">
                              {insight.title}
                            </Typography>
                            <Chip
                              label={insight.priority}
                              size="small"
                              color={getPriorityColor(insight.priority) as any}
                            />
                          </Box>
                          <Typography variant="body2" color="text.secondary">
                            {insight.message}
                          </Typography>
                          <Chip
                            label={insight.category}
                            size="small"
                            sx={{ mt: 1 }}
                            variant="outlined"
                          />
                        </Box>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>

            {/* AI Analysis Section */}
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <Typography variant="h5" gutterBottom fontWeight="600">
                  AI-Powered Analysis
                </Typography>
              </Grid>
              <Grid item xs={12}>
                <Paper elevation={2} sx={{ p: 3 }}>
                  <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
                    <TextField
                      fullWidth
                      placeholder="Ask AI about your system insights..."
                      value={aiQuery}
                      onChange={(e) => setAiQuery(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && handleAIAnalysis()}
                      disabled={aiLoading}
                    />
                    <Button
                      variant="contained"
                      startIcon={<AIIcon />}
                      onClick={handleAIAnalysis}
                      disabled={aiLoading || !aiQuery.trim()}
                      sx={{ minWidth: 150 }}
                    >
                      {aiLoading ? 'Analyzing...' : 'Analyze'}
                    </Button>
                  </Box>

                  {aiLoading && <LinearProgress sx={{ mb: 2 }} />}

                  {aiAnalysis && (
                    <>
                      <Divider sx={{ my: 2 }} />
                      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                        AI Analysis:
                      </Typography>
                      <Paper elevation={0} sx={{ p: 2, bgcolor: 'grey.50' }}>
                        <Typography variant="body1" whiteSpace="pre-wrap">
                          {aiAnalysis}
                        </Typography>
                      </Paper>
                    </>
                  )}
                </Paper>
              </Grid>
            </Grid>
          </>
        )}
      </Container>
    </Box>
  );
};

export default InsightsPage;
