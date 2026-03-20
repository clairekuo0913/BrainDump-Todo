# BrainDump Todo

AI-powered conversational GTD task clarification tool. Users brain dump via chat, AI clarifies with GTD questions, auto-classifies into GTD buckets, syncs to Notion.

## Architecture

Monorepo: `frontend/` (Next.js 16 + TypeScript) and `backend/` (Python FastAPI + SQLAlchemy async).

- **Frontend**: Next.js App Router, Tailwind CSS, Zustand (chat state), SWR (server data), NextAuth v5 (Google OAuth)
- **Backend**: FastAPI, SQLAlchemy async + asyncpg, Alembic migrations, PostgreSQL
- **AI**: Gemini (primary) + Claude (fallback) with function calling for structured parsing/classification, streaming SSE for chat
- **Storage**: Tasks in PostgreSQL (primary), optional Notion sync. Auth/sessions in PostgreSQL

## Key Commands

```bash
# Frontend (requires Node 20+)
cd frontend && nvm use 20 && npm run dev    # dev server on :3000
cd frontend && npm run build                 # production build

# Backend
cd backend && uvicorn app.main:app --reload  # dev server on :8000
cd backend && python -m pytest tests/ -v     # run tests (18 tests)

# Docker (Postgres + backend + frontend)
docker compose up
```

## Project Conventions

- Backend routers are HTTP-layer only; business logic lives in `services/`
- Backend uses Pydantic Settings for config (.env file)
- All DB primary keys are UUIDs
- SSE (not WebSocket) for chat streaming — unidirectional is sufficient
- Chain state persisted in `chat_messages.metadata` JSONB — backend is stateless
- Tasks stored in PostgreSQL `tasks` table; Notion sync is optional background operation
- Notion field mapping is user-configurable (stored in `users.field_mapping` JSONB)
- Frontend uses `(app)` route group for authenticated routes, `(auth)` for login
- Next.js 16 uses `proxy.ts` instead of `middleware.ts`

## Environment Variables

See `.env.example` at project root. Required: DATABASE_URL, JWT_SECRET, ENCRYPTION_KEY, GEMINI_API_KEY (or ANTHROPIC_API_KEY), GOOGLE_CLIENT_ID/SECRET, NEXTAUTH_SECRET. Notion and Calendar keys are optional.

## Doc Sync Rule

When modifying any code, also read and update **all related documentation** (README.md, CLAUDE.md, backend/CLAUDE.md, frontend/CLAUDE.md, docs/*.md) to reflect the current state. Remove references to old code, deleted features, or renamed files — do not preserve outdated information. Docs should always describe what the code does **now**, not what it used to do.
