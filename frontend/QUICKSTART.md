# Quick Start Guide - AI Agent Dashboard Frontend

## Prerequisites
- Node.js 18+ installed
- Backend API running at http://localhost:8000

## Installation & Setup (2 minutes)

### Step 1: Install Dependencies
```bash
cd /Users/varunmchakravarthy/Downloads/code/ai_agent_dashboard/frontend
npm install
```

### Step 2: Start Development Server
```bash
npm run dev
```

The app will open at: **http://localhost:3000**

## First Login

1. The login modal will appear automatically
2. Enter credentials:
   - **Username**: `admin`
   - **Password**: `admin123`
3. Click "Sign In"

## Using the Dashboard

### Select a Skill
1. You'll see 8 skill cards on the dashboard
2. Click any **enabled** skill card (e.g., Dashboard, Water Flow)
3. Cards with "Coming Soon" badge are not yet available

### Chat with an Agent
1. After selecting a skill, you'll enter the chat interface
2. Type your question in the input field at the bottom
3. Press Enter or click the send button
4. Watch the agent think and respond in real-time
5. Agent thoughts are displayed in colored cards below responses

### Features to Try
- **Ask questions**: "Show me water flow trends"
- **See agent thoughts**: Watch reasoning, tool calls, and analysis
- **View timestamps**: All messages show when they were sent
- **Navigate back**: Click the back arrow to return to dashboard
- **Logout**: Click logout in the top-right corner

## Project Scripts

```bash
# Development server (with hot reload)
npm run dev

# Production build
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

## Troubleshooting

### Port 3000 Already in Use
```bash
# Kill process on port 3000
lsof -ti:3000 | xargs kill -9

# Or change port in vite.config.ts
```

### Cannot Connect to Backend
- Ensure backend is running: `http://localhost:8000`
- Check `.env` file: `VITE_API_BASE_URL=http://localhost:8000`
- Restart dev server after changing `.env`

### Login Fails
- Verify backend auth endpoint is working
- Check browser console for errors
- Ensure credentials are correct (admin/admin123)

### SSE Connection Issues
- Check browser console for EventSource errors
- Verify backend SSE endpoint is configured
- Test with: `curl http://localhost:8000/api/chat/dashboard/stream?token=YOUR_TOKEN`

## File Locations

### Key Configuration
- Environment: `.env`
- API settings: `src/services/authService.ts`
- Theme: `src/theme/theme.ts`
- Routing: `src/App.tsx`

### Components
- Skills: `src/components/SkillSelector.tsx`
- Chat: `src/components/ChatWindow.tsx`
- Login: `src/components/LoginModal.tsx`

### Pages
- Dashboard: `src/pages/Dashboard.tsx`
- Chat: `src/pages/AgentChat.tsx`

## Architecture Overview

```
User → LoginModal → Dashboard → SkillSelector → SkillCard
                                                     ↓
                                             AgentChat → ChatWindow
                                                           ↓
                                                   MessageList + MessageInput
                                                           ↓
                                                    ThoughtCard (for agent reasoning)
```

## Next Steps

1. **Customize Skills**: Edit `src/types/skill.ts` to add/modify skills
2. **Adjust Theme**: Update `src/theme/theme.ts` for brand colors
3. **Add Features**: Extend components in `src/components/`
4. **Connect Backend**: Update API endpoints in `src/services/`

## Development Tips

### Hot Reload
- Changes auto-refresh in browser
- No need to restart dev server
- Check console for errors

### TypeScript
- Hover over variables to see types
- Use Cmd+Click (Mac) or Ctrl+Click (Windows) to jump to definitions
- IDE will show type errors in real-time

### Debugging
- Open browser DevTools (F12)
- Check Console for errors
- Use React DevTools extension
- Network tab shows API calls

## Production Deployment

```bash
# 1. Build for production
npm run build

# 2. Output is in dist/ folder
ls dist/

# 3. Test production build locally
npm run preview

# 4. Deploy dist/ folder to:
#    - Netlify
#    - Vercel
#    - AWS S3 + CloudFront
#    - Nginx/Apache server
```

### Environment Variables for Production
Create `.env.production`:
```
VITE_API_BASE_URL=https://api.yourcompany.com
VITE_API_TIMEOUT=30000
```

## Support

For issues or questions:
1. Check browser console for errors
2. Review `README.md` for detailed docs
3. Check `PROJECT_SUMMARY.md` for architecture
4. Verify backend is running and accessible

---

**Time to first render**: ~30 seconds after `npm install`
**Tech stack**: React 18 + TypeScript + Vite + Material-UI
**Status**: Production-ready
