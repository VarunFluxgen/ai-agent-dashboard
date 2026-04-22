# AI Agent Dashboard - Frontend

A modern, responsive React application for interacting with AI agents specialized in Aquagen data analysis.

## Features

- **Skill Selection Interface**: Beautiful grid layout showcasing 8 AI agent skills
- **Real-time Chat**: SSE-based streaming chat interface with AI agents
- **Agent Thoughts Visualization**: Display agent reasoning, tool calls, and analysis
- **Authentication**: Token-based authentication with Aquagen API
- **Responsive Design**: Mobile-friendly Material-UI components
- **TypeScript**: Full type safety across the application

## Tech Stack

- **React 18** - Modern React with hooks
- **TypeScript** - Type-safe development
- **React Router v7** - Client-side routing
- **Material-UI v7** - Component library
- **Axios** - HTTP client
- **Vite** - Fast build tool and dev server
- **Server-Sent Events (SSE)** - Real-time streaming

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

1. Install dependencies:
```bash
npm install
```

2. Create environment file:
```bash
cp .env.example .env
```

3. Configure environment variables in `.env`:
```
VITE_API_BASE_URL=http://localhost:8000
VITE_API_TIMEOUT=30000
```

### Development

Run the development server:
```bash
npm run dev
```

The application will be available at `http://localhost:3000`

### Build

Build for production:
```bash
npm run build
```

Preview production build:
```bash
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── components/       # React components
│   │   ├── ChatWindow.tsx
│   │   ├── LoginModal.tsx
│   │   ├── MessageInput.tsx
│   │   ├── MessageList.tsx
│   │   ├── SkillCard.tsx
│   │   ├── SkillSelector.tsx
│   │   └── ThoughtCard.tsx
│   ├── context/          # React context providers
│   │   └── AuthContext.tsx
│   ├── pages/            # Page components
│   │   ├── AgentChat.tsx
│   │   └── Dashboard.tsx
│   ├── services/         # API services
│   │   ├── authService.ts
│   │   ├── chatService.ts
│   │   └── skillsService.ts
│   ├── theme/            # MUI theme configuration
│   │   └── theme.ts
│   ├── types/            # TypeScript types
│   │   ├── agent.ts
│   │   └── skill.ts
│   ├── App.tsx           # Main app component
│   ├── main.tsx          # React entry point
│   └── vite-env.d.ts     # Vite type definitions
├── index.html            # HTML entry point
├── package.json          # Dependencies
├── tsconfig.json         # TypeScript config
├── vite.config.ts        # Vite config
└── README.md             # This file
```

## Available Skills

1. **Dashboard** (📊) - Overview and KPIs
2. **Water Flow** (💧) - Flow analysis
3. **Water Quality** (🧪) - Quality monitoring
4. **Energy** (⚡) - Energy consumption
5. **Alerts** (🚨) - Alert management
6. **Water Balance** (⚖️) - Balance analysis
7. **Groundwater** (🌊) - Groundwater monitoring
8. **Stock** (📦) - Inventory management

## Authentication

The application uses token-based authentication. Default credentials:
- Username: `admin`
- Password: `admin123`

Tokens are stored in localStorage and included in all API requests.

## API Integration

The frontend communicates with the backend API at `http://localhost:8000`:

- `POST /api/auth/login` - User authentication
- `GET /api/skills` - Fetch available skills
- `GET /api/skills/{skillId}` - Fetch skill details
- `POST /api/chat/{skillId}/message` - Send chat message
- `GET /api/chat/{skillId}/stream` - SSE streaming endpoint
- `GET /api/chat/{skillId}/history` - Fetch chat history

## Development Guidelines

### Code Style

- Use functional components with hooks
- Follow TypeScript best practices
- Use Material-UI components consistently
- Implement proper error handling
- Write clear, descriptive variable names

### Component Structure

- Keep components focused and single-purpose
- Extract reusable logic into custom hooks
- Use TypeScript interfaces for props
- Implement proper prop validation

### State Management

- Use React Context for global state (auth)
- Use local state for component-specific data
- Implement proper loading and error states

## Troubleshooting

### CORS Issues

If you encounter CORS errors, ensure the backend is configured to allow requests from `http://localhost:3000`.

### SSE Connection Issues

If SSE connections fail:
1. Check that the backend is running
2. Verify the API_BASE_URL in `.env`
3. Check browser console for errors
4. Ensure authentication token is valid

### Build Errors

If you encounter build errors:
1. Delete `node_modules` and `package-lock.json`
2. Run `npm install` again
3. Clear Vite cache: `rm -rf .vite`

## License

Proprietary - Aquagen
