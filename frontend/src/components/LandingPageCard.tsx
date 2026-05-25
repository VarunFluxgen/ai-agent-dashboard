import React, { useEffect, useState } from 'react';
import {
  Card,
  CardContent,
  CardActionArea,
  Typography,
  Box,
  Chip,
  CircularProgress,
  LinearProgress,
  Collapse,
  Divider,
} from '@mui/material';
import {
  WaterDrop as WaterIcon,
  Warning as WarningIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  ExpandMore as ExpandMoreIcon,
  ExpandLess as ExpandLessIcon,
  Dashboard as DashboardIcon,
} from '@mui/icons-material';
import { landingPageService, LandingPageData, LandingInsight } from '../services/landingPageService';

const insightColor = (type: LandingInsight['type']) => {
  switch (type) {
    case 'critical': return '#F44336';
    case 'warning':  return '#FF9800';
    case 'success':  return '#4CAF50';
    default:         return '#2196F3';
  }
};

const LandingPageCard: React.FC = () => {
  const [data, setData]       = useState<LandingPageData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    landingPageService.getData()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : 'Failed to load'))
      .finally(() => setLoading(false));
  }, []);

  const alertsCrit = data?.alerts.critical ?? 0;
  const alertsHigh = data?.alerts.highImportance ?? 0;
  const uptime     = data?.deviceHealth.uptimePercentage ?? 0;

  const statusColor = alertsCrit > 0 ? '#F44336' : alertsHigh > 0 ? '#FF9800' : '#4CAF50';
  const statusLabel = alertsCrit > 0
    ? `${alertsCrit} Offline`
    : alertsHigh > 0
    ? `${alertsHigh} Alerts`
    : 'All Clear';

  return (
    <Card
      elevation={2}
      sx={{
        height: '100%',
        borderTop: 4,
        borderColor: statusColor,
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* ── Header (always visible, clickable to expand) ── */}
      <CardActionArea onClick={() => setExpanded((p) => !p)} sx={{ flexGrow: 0 }}>
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box sx={{
                width: 40, height: 40, borderRadius: '50%',
                bgcolor: `${statusColor}22`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
              }}>
                <DashboardIcon sx={{ color: statusColor, fontSize: 22 }} />
              </Box>
              <Box>
                <Typography variant="subtitle1" fontWeight={700} lineHeight={1.2}>
                  Live Summary
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {data?.date ?? 'Today'}
                </Typography>
              </Box>
            </Box>
            {expanded ? <ExpandLessIcon fontSize="small" /> : <ExpandMoreIcon fontSize="small" />}
          </Box>

          {/* Status chip */}
          {loading ? (
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <CircularProgress size={14} />
              <Typography variant="caption" color="text.secondary">Loading…</Typography>
            </Box>
          ) : error ? (
            <Chip label="Error loading data" size="small" color="error" variant="outlined" />
          ) : (
            <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
              <Chip
                size="small"
                icon={alertsCrit > 0 ? <ErrorIcon /> : alertsHigh > 0 ? <WarningIcon /> : <CheckCircleIcon />}
                label={statusLabel}
                sx={{ bgcolor: `${statusColor}18`, color: statusColor, fontWeight: 600, fontSize: 11 }}
              />
              {data && (
                <Chip
                  size="small"
                  icon={<WaterIcon />}
                  label={`${data.consumption.total.toFixed(1)} ${data.unit}`}
                  variant="outlined"
                  sx={{ fontSize: 11 }}
                />
              )}
            </Box>
          )}
        </CardContent>
      </CardActionArea>

      {/* ── Expanded detail ── */}
      <Collapse in={expanded && !!data && !loading}>
        {data && (
          <CardContent sx={{ pt: 0 }}>
            <Divider sx={{ mb: 1.5 }} />

            {/* Quick stats row */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1.5 }}>
              {[
                { label: 'Consumption', value: `${data.consumption.total.toFixed(1)} ${data.unit}`, color: '#1565C0' },
                { label: 'Intake', value: `${data.intake.total.toFixed(1)} ${data.unit}`, color: '#00695C' },
                { label: 'Uptime', value: `${uptime.toFixed(0)}%`, color: uptime >= 99 ? '#2E7D32' : '#E65100' },
              ].map((s) => (
                <Box key={s.label} sx={{ textAlign: 'center' }}>
                  <Typography variant="body2" fontWeight={700} sx={{ color: s.color }}>{s.value}</Typography>
                  <Typography variant="caption" color="text.secondary">{s.label}</Typography>
                </Box>
              ))}
            </Box>

            {/* Consumption bar */}
            {data.consumption.limit && (
              <Box sx={{ mb: 1.5 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="caption" color="text.secondary">Daily limit</Typography>
                  <Typography variant="caption" fontWeight={600}>
                    {((data.consumption.total / data.consumption.limit) * 100).toFixed(0)}%
                  </Typography>
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={Math.min((data.consumption.total / data.consumption.limit) * 100, 100)}
                  sx={{
                    height: 5, borderRadius: 3, bgcolor: 'grey.200',
                    '& .MuiLinearProgress-bar': {
                      bgcolor: ((data.consumption.total / data.consumption.limit) * 100) >= 90
                        ? '#F44336' : ((data.consumption.total / data.consumption.limit) * 100) >= 70
                        ? '#FF9800' : '#4CAF50',
                    },
                  }}
                />
              </Box>
            )}

            {/* Insights */}
            {data.insights.length > 0 && (
              <>
                <Typography variant="caption" fontWeight={600} color="text.secondary">
                  KEY INSIGHTS
                </Typography>
                <Box sx={{ mt: 0.5 }}>
                  {data.insights.slice(0, 3).map((insight, i) => (
                    <Box
                      key={i}
                      sx={{
                        display: 'flex', alignItems: 'flex-start', gap: 0.5, mb: 0.75,
                        pl: 1, borderLeft: 2, borderColor: insightColor(insight.type),
                      }}
                    >
                      <Typography sx={{ fontSize: 13, lineHeight: 1.2 }}>{insight.icon}</Typography>
                      <Box>
                        <Typography variant="caption" fontWeight={700}>{insight.title}</Typography>
                        <Typography variant="caption" color="text.secondary" display="block" sx={{ fontSize: 10.5 }}>
                          {insight.message.length > 80 ? insight.message.slice(0, 80) + '…' : insight.message}
                        </Typography>
                      </Box>
                    </Box>
                  ))}
                </Box>
              </>
            )}
          </CardContent>
        )}
      </Collapse>
    </Card>
  );
};

export default LandingPageCard;