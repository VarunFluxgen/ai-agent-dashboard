# Quick Start Guide

Get the AI Agent Dashboard running in **5 minutes**!

## ⚡ Fastest Way (Docker)

```bash
# 1. Navigate to project
cd /Users/varunmchakravarthy/Downloads/code/ai_agent_dashboard

# 2. Start everything
docker-compose up --build

# 3. Open browser
open http://localhost:3000

# Done! 🎉
```

The backend will be available at http://localhost:8000

---

## 🔑 Using Existing Credentials

The project already has your credentials from `/ai_agent/.env`:

```bash
✅ FIREWORKS_API_KEY - Already configured
✅ COSMOS_DB credentials - Already configured
✅ MODAL tokens - Already configured
✅ LANGCHAIN_API_KEY - Already configured
```

**You don't need to change anything!** Just run `docker-compose up --build`

---

## 🧪 Test the System

### 1. Check Backend Health
```bash
curl http://localhost:8000/api/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2025-04-21T16:30:00Z"
}
```

### 2. List Available Skills
```bash
curl http://localhost:8000/api/skills
```

Expected: List of 8 skills (dashboard, water_flow, alerts, etc.)

### 3. Test Chat (with authentication)
```bash
# First login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "your_aquagen_username", "password": "your_password"}'

# Then chat (save the token from login response)
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"skill_id": "dashboard", "message": "What is the system status?"}'
```

---

## 🎨 Using the UI

### Step 1: Open Frontend
Navigate to http://localhost:3000

### Step 2: Login
- Use your Aquagen credentials
- Or test credentials if configured

### Step 3: Select a Skill
Click on any skill card:
- 📊 **Dashboard** - System overview
- 💧 **Water Flow** - Flow monitoring
- 🚨 **Alerts** - Alert management
- ⚡ **Energy** - Energy analysis
- etc.

### Step 4: Start Chatting
Ask questions like:
- "Show me the system status"
- "Which devices are offline?"
- "What are the critical alerts?"
- "Analyze water flow for last 7 days"

---

## 🛠️ Development Mode

### Backend Only (without Docker)
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m app
```

Backend runs at http://localhost:8000

### Frontend Only (without Docker)
```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:3000

### Both (separate terminals)
```bash
# Terminal 1 - Backend
cd backend && python -m app

# Terminal 2 - Frontend
cd frontend && npm run dev
```

---

## 📊 View Agent Activity

The frontend shows **real-time agent thoughts**:

- 🧠 **Reasoning**: Agent's thinking process
- 🔧 **Tool Calls**: APIs and tools being used
- 📊 **Analysis**: Data analysis steps
- ✅ **Observations**: Results from tools

Watch the agent work in real-time!

---

## 🔍 Debug with LangSmith

Your LangSmith tracing is already configured. View agent traces at:

https://smith.langchain.com/

Project: `ai-agent-dashboard`

Every agent conversation is automatically traced for debugging.

---

## 🚨 Troubleshooting

### Backend won't start
```bash
# Check logs
docker-compose logs backend

# Rebuild
docker-compose down
docker-compose up --build
```

### Frontend shows "Cannot connect to backend"
```bash
# Check backend is running
curl http://localhost:8000/api/health

# Check CORS settings in backend/app/__init__.py
```

### Agent returns errors
```bash
# Check LangSmith traces
# Check backend logs: docker-compose logs -f backend
# Verify API keys in backend/.env
```

### Database connection issues
```bash
# Cosmos DB is optional - system works without it
# If you see Cosmos errors, they're non-fatal
# Conversations just won't persist between restarts
```

---

## 📦 What's Included

### Backend (8 files ready to run)
✅ 8 specialized AI agents
✅ Aquagen API integration
✅ LangGraph ReAct loops
✅ Modal code execution
✅ Authentication system
✅ SSE streaming

### Frontend (30 files ready to run)
✅ Beautiful skill selector UI
✅ Real-time chat interface
✅ Agent thought visualization
✅ Material-UI design
✅ TypeScript throughout
✅ Responsive layout

### Infrastructure
✅ Docker Compose setup
✅ Environment configuration
✅ Nginx for frontend
✅ Health checks
✅ CORS configured

---

## ✅ Next Steps

1. **Run the system**: `docker-compose up --build`
2. **Open UI**: http://localhost:3000
3. **Select a skill**: Click on any skill card
4. **Start chatting**: Ask questions!
5. **View traces**: Check LangSmith dashboard

---

## 🎯 Common Use Cases

### Use Case 1: System Overview
- Select: 📊 Dashboard
- Ask: "Show me system status for last 7 days"
- Get: KPIs, alerts, trends, recommendations

### Use Case 2: Troubleshooting
- Select: 🚨 Alerts
- Ask: "What are the critical alerts?"
- Get: Prioritized list with action items

### Use Case 3: Analysis
- Select: 💧 Water Flow
- Ask: "Analyze consumption patterns"
- Get: Trends, anomalies, insights

---

**That's it! You're ready to use the AI Agent Dashboard** 🚀

For more details, see [README.md](./README.md)
