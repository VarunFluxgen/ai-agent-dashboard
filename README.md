# AI Agent Dashboard for AquaGen

**Skill-based AI agent system for AquaGen water management platform**

> Select a skill domain (Dashboard, Water Flow, Energy, Alerts, etc.) and chat with specialized AI agents that provide insights, analysis, and recommendations.

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/Python-3.11-green)
![React](https://img.shields.io/badge/React-18.3-61dafb)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-blue)

---

## 🎯 Overview

This is a **skill-selector AI agent system** where users choose a specific domain (skill) and interact with a specialized AI agent for that domain. Each agent is an expert in its field with domain-specific tools and knowledge.

### Architecture

```
┌─────────────────────────────────────────┐
│     User Selects Skill Domain           │
│  (Dashboard, Water Flow, Alerts, etc.)  │
└─────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│     Specialized Agent for that Skill     │
│  • Domain-specific tools                │
│  • Aquagen API integration              │
│  • Data analysis capabilities           │
│  • LangGraph ReAct loop                 │
└─────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────┐
│      Real-time Insights & Analysis      │
│  • SSE Streaming responses              │
│  • Agent thought visualization          │
│  • Actionable recommendations           │
└─────────────────────────────────────────┘
```

---

## ✨ Features

### 🎨 **Beautiful Skill Selection UI**
- Grid layout with 8 specialized skills
- Each skill has unique icon, color, and description
- Hover effects and smooth animations
- One-click navigation to chat with that agent

### 🤖 **8 Specialized AI Agents**

| Skill | Icon | Focus Areas |
|-------|------|------------|
| **Dashboard** | 📊 | System overview, KPIs, executive summary |
| **Water Flow** | 💧 | Flow monitoring, leak detection, consumption |
| **Water Quality** | 🧪 | Quality parameters, compliance, anomalies |
| **Energy** | ⚡ | Energy consumption, costs, efficiency |
| **Alerts** | 🚨 | Alert management, patterns, prioritization |
| **Water Balance** | ⚖️ | Balance calculations, loss analysis |
| **Groundwater** | 🌊 | Groundwater levels, depletion trends |
| **Stock** | 📦 | Tank levels, inventory, refill schedules |

### 💬 **Real-time Chat Interface**
- Server-Sent Events (SSE) streaming
- Message history with timestamps
- Agent thought visualization (reasoning, tool calls, analysis)
- Responsive design (mobile, tablet, desktop)

### 🔧 **Agent Capabilities**
- **Data Fetching**: Direct integration with Aquagen REST APIs
- **Analysis**: Statistical analysis, anomaly detection, trend calculation
- **Code Execution**: Secure Python execution in Modal sandboxes
- **Web Search**: Real-time information via DuckDuckGo
- **Smart Reasoning**: LangGraph ReAct (Reasoning + Acting) loops

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### 1. Clone Repository
```bash
git clone <repository-url>
cd ai_agent_dashboard
```

### 2. Configure Environment
```bash
# Copy environment file
cp backend/.env.example backend/.env

# Edit backend/.env and add your credentials:
# - FIREWORKS_API_KEY (required)
# - COSMOS_DB_* (optional, for conversation persistence)
# - MODAL_TOKEN_* (optional, for code execution)
```

### 3. Start Services
```bash
docker-compose up --build
```

### 4. Access Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Health Check**: http://localhost:8000/api/health

### 5. Login
- Use your Aquagen credentials
- Or use test credentials (if configured)

---

## 📁 Project Structure

```
ai_agent_dashboard/
├── backend/                    # Flask + LangGraph backend
│   ├── app/
│   │   ├── api/               # REST endpoints
│   │   ├── agents/            # 8 specialized agents
│   │   ├── tools/             # API client, analytics, code executor
│   │   ├── prompts/           # Agent system prompts
│   │   ├── skills/            # Skill documentation
│   │   ├── config/            # LLM, agent registry
│   │   └── db/                # Cosmos DB client
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
│
├── frontend/                   # React + TypeScript frontend
│   ├── src/
│   │   ├── components/        # UI components
│   │   ├── pages/             # Dashboard, Chat pages
│   │   ├── services/          # API services
│   │   ├── context/           # Auth context
│   │   ├── types/             # TypeScript types
│   │   └── theme/             # MUI theme
│   ├── package.json
│   ├── Dockerfile
│   └── nginx.conf
│
└── docker-compose.yml          # Docker orchestration
```

---

## 🛠️ Technology Stack

### Backend
- **Framework**: Flask 3.1.0
- **Agent System**: LangGraph 0.2.60, LangChain 0.3.20
- **LLM**: Fireworks AI (Qwen3-480B)
- **Code Execution**: Modal.com (secure sandboxes)
- **Database**: Azure Cosmos DB
- **Tracing**: LangSmith

### Frontend
- **Framework**: React 18.3, TypeScript 5.8
- **UI Library**: Material-UI 7.2
- **Routing**: React Router 7.6
- **Build Tool**: Vite 6.0
- **HTTP**: Axios 1.10, EventSource (SSE)

---

## 📖 Usage Examples

### Example 1: Dashboard Overview
```
User selects: 📊 Dashboard
User asks: "Show me system status for last 7 days"

Agent response:
📊 System Overview (Last 7 Days)

Summary: Processed 1.2M liters with 94% device availability

Key Metrics:
• Total Flow: 1,234,567 L
• Online Devices: 27/29 (93%)
• Active Alerts: 15 (3 critical)

Critical Issues:
• FM-03: Offline for 48 hours
• TK-01: Low level (15%)

Recommendations:
• Inspect offline units
• Review tank levels
```

### Example 2: Water Flow Analysis
```
User selects: 💧 Water Flow
User asks: "Which flow meters are offline?"

Agent response:
💧 Flow Meter Status

Offline Units (2):
1. FM-03: Offline since Apr 19, 2025 (48 hours)
2. FM-07: Offline since Apr 20, 2025 (24 hours)

Recommendations:
• Check power and connectivity for FM-03
• Inspect FM-07 (frequent alerts detected)
```

### Example 3: Alert Analysis
```
User selects: 🚨 Alerts
User asks: "What are the critical alerts?"

Agent response:
🚨 Critical Alerts (5)

1. FM-03: Device offline - 48 hours
2. TK-01: Low tank level - 15% capacity
3. WQ-05: pH out of range - 9.2
4. EM-02: Energy spike - 150% increase
5. GW-01: Groundwater depletion - Critical level

Immediate Actions Required:
• Restore FM-03 connectivity
• Refill TK-01 tank
• Test water quality at WQ-05
```

---

## 🔌 API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `GET /api/auth/session` - Validate session

### Skills
- `GET /api/skills` - List all available skills
- `GET /api/skills/{skill_id}` - Get skill details

### Chat
- `POST /api/chat/stream` - Send message and stream response (SSE)
- `GET /api/chat/history/{skill_id}` - Get chat history

### Health
- `GET /api/health` - Health check
- `GET /api/health/ready` - Readiness probe

---

## 🔧 Development

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m app
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### Run Tests
```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

---

## 🌍 Environment Variables

### Backend (.env)
```bash
# Required
FIREWORKS_API_KEY=fw_your_key_here

# Optional
COSMOS_DB_ENDPOINT=https://your-db.documents.azure.com:443/
COSMOS_DB_KEY=your_key_here
COSMOS_DB_DATABASE_NAME=ai-agent-dashboard

MODAL_TOKEN_ID=ak_your_id
MODAL_TOKEN_SECRET=as_your_secret

LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=lsv2_pt_your_key
```

### Frontend (.env)
```bash
VITE_API_URL=http://localhost:8000
```

---

## 📊 Agent Architecture

Each specialized agent has:

1. **System Prompt** (`.md` file)
   - Defines agent's role and expertise
   - Lists available tools
   - Provides example workflows

2. **Domain Tools** (Python functions)
   - Data fetching from Aquagen APIs
   - Analysis functions
   - Code execution capability

3. **LangGraph ReAct Agent**
   - Autonomous reasoning loop
   - Tool selection and execution
   - Self-correction on errors
   - Up to 30 iterations

---

## 🎯 Roadmap

- [ ] Voice input support
- [ ] Export conversations as PDF
- [ ] Dark mode toggle
- [ ] Chart/graph visualizations
- [ ] File upload for data analysis
- [ ] Scheduled reports
- [ ] Multi-language support
- [ ] Mobile app (React Native)

---

## 📝 License

MIT License - See LICENSE file for details

---

## 🤝 Contributing

Contributions welcome! Please read CONTRIBUTING.md first.

---

## 📧 Support

For issues and questions:
- GitHub Issues: [repository-url]/issues
- Email: support@aquagen.com
- Documentation: [docs-url]

---

**Built with ❤️ for AquaGen Water Management Platform**
