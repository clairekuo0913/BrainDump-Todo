# BrainDump Todo

AI-powered conversational GTD task clarification tool. Chat your brain dump, AI clarifies with GTD questions, auto-classifies into actionable buckets, and saves tasks to your dashboard — with optional Notion sync.

## What It Does

Most task management tools assume you already know what to do. BrainDump Todo handles the messy part — turning unstructured thoughts into organized, actionable tasks:

1. **Brain Dump** — Type whatever's on your mind in the chat
2. **AI Clarifies** — The AI asks GTD-style follow-up questions to clarify each item
3. **Auto-Classify** — Items are sorted into GTD buckets (Next Action, Project, Calendar, Someday, Waiting For, Reference, Trash, Delegate)
4. **Save & View** — Confirmed tasks are saved to your dashboard with four GTD views
5. **Optional Notion Sync** — Connect Notion to automatically sync tasks in the background

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 16, TypeScript, Tailwind CSS, Zustand, SWR |
| Backend | Python FastAPI, SQLAlchemy async, PostgreSQL |
| AI | Gemini (primary) + Claude (fallback), function calling, SSE streaming |
| Auth | NextAuth v5 (Google OAuth), backend JWT, Fernet token encryption |
| Tasks | PostgreSQL (primary), optional Notion sync with field mapping |
| Calendar | Google Calendar API (optional, read-only context for AI) |

## Prerequisites

- **Node.js 20+** (use `nvm use 20`)
- **Python 3.11+**
- **PostgreSQL 16** (or use Docker)
- **API Keys**: Google OAuth, Gemini and/or Anthropic. Notion and Google Calendar are optional.

## Quick Start

### 1. Clone and configure

```bash
git clone https://github.com/clairekuo0913/BrainDump-Todo.git
cd BrainDump-Todo
cp .env.example .env
# Edit .env with your API keys
```

### 2. Run with Docker (recommended)

```bash
docker compose up
```

This starts PostgreSQL, the backend (`:8000`), and the frontend (`:3000`).

### 3. Or run manually

**Database:**

```bash
# Start PostgreSQL (or use your own)
docker compose up postgres
```

**Backend:**

```bash
cd backend
pip install -e ".[dev]"
alembic upgrade head        # Run migrations
uvicorn app.main:app --reload  # Starts on http://localhost:8000
```

**Frontend:**

```bash
cd frontend
nvm use 20
npm install
npm run dev                 # Starts on http://localhost:3000
```

## Environment Variables

Copy `.env.example` and fill in the values:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `JWT_SECRET` | Yes | Secret for backend JWT signing |
| `ENCRYPTION_KEY` | Yes | Fernet key for encrypting OAuth tokens |
| `GEMINI_API_KEY` | Yes* | Google Gemini API key |
| `ANTHROPIC_API_KEY` | Yes* | Anthropic Claude API key (fallback) |
| `GOOGLE_CLIENT_ID` | Yes | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Yes | Google OAuth client secret |
| `NEXTAUTH_SECRET` | Yes | NextAuth session signing secret |
| `NOTION_CLIENT_ID` | No | Notion OAuth client ID |
| `NOTION_CLIENT_SECRET` | No | Notion OAuth client secret |

\* At least one AI provider key is required. If both are set, Gemini is primary with Claude as fallback.

Generate an encryption key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Project Structure

```
braindump-todo/
├── frontend/                # Next.js 16 application
│   ├── src/
│   │   ├── app/             # App Router (pages, layouts)
│   │   ├── components/      # React components (chat, dashboard, layout, setup, ui)
│   │   ├── hooks/           # useChat, useTasks, useCalendar
│   │   ├── stores/          # Zustand chat store
│   │   ├── lib/             # API client, SSE client, NextAuth config
│   │   └── types/           # TypeScript definitions
│   └── package.json
├── backend/                 # Python FastAPI application
│   ├── app/
│   │   ├── routers/         # HTTP endpoints (auth, chat, tasks, calendar, notion_config, health)
│   │   ├── services/        # Business logic (ai_chain, task_service, notion_service, auth_service, etc.)
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   └── db/              # Session factory + Alembic migrations
│   ├── tests/               # pytest tests
│   └── pyproject.toml
├── docs/                    # Product spec and technical spec
├── docker-compose.yml
└── .env.example
```

## How It Works

### AI Chain (3-Stage State Machine)

The core logic is a 3-stage pipeline with SSE streaming:

```
Brain dump text
  → Stage 1 (Parse): Extract discrete items via function calling
  → Stage 2 (Clarify): Per-item GTD questions (conversational, streamed)
      → If unclear: ask follow-up → wait for reply → re-run
      → If clear: move to Stage 3
  → Stage 3 (Organize): Classify all items into GTD buckets via function calling
  → User confirms → Save to PostgreSQL (+ optional Notion sync in background)
```

Chain state is persisted in `chat_messages.metadata` (JSONB), making the backend fully stateless.

### Dashboard

Four GTD views: **Inbox**, **Projects**, **Today**, **Later** — all reading from PostgreSQL with SWR caching (30s revalidation).

### Auth Flow

1. Google sign-in via NextAuth
2. Backend issues its own JWT (decoupled from NextAuth)
3. App is fully usable immediately after login
4. Notion/Calendar integrations can be connected later via Integrations page
5. All OAuth tokens encrypted at rest with Fernet

## Testing

```bash
# Backend (19 tests, no database required for unit tests)
cd backend && python -m pytest tests/ -v

# Frontend
cd frontend && npm run build   # Type checking + build verification
cd frontend && npm run lint    # ESLint
```

## License

MIT
