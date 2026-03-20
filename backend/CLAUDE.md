# Backend — BrainDump Todo

Python FastAPI application with SQLAlchemy async, PostgreSQL, Alembic migrations.

## Structure

- `app/main.py` — App factory, CORS, lifespan (auto-creates tables on startup)
- `app/config.py` — Pydantic Settings from .env
- `app/dependencies.py` — FastAPI dependencies: `get_db()`, `get_current_user()`
- `app/routers/` — HTTP layer only (auth, chat, tasks, calendar, notion_config, health)
- `app/services/` — Business logic (ai_chain, openai_client [Gemini+Claude], task_service, notion_service, notion_mapper, calendar_service, auth_service)
- `app/models/` — SQLAlchemy ORM models (User, Task, ChatSession, ChatMessage, NotionSyncLog)
- `app/schemas/` — Pydantic request/response schemas
- `app/db/` — Session factory and Alembic migrations
- `app/exceptions.py` — Custom HTTP exceptions (NotionAPIError, OpenAIError, etc.)

## Commands

```bash
uvicorn app.main:app --reload          # Dev server on :8000
python -m pytest tests/ -v             # Run tests (18 tests, no DB needed for unit tests)
alembic upgrade head                   # Run migrations
alembic revision --autogenerate -m ""  # Generate migration
```

## Key Patterns

- **Auth**: Backend issues its own JWT (separate from NextAuth). Google/Notion tokens encrypted with Fernet.
- **AI Chain**: 3-stage state machine (Parse → Clarify → Organize). State persisted in `chat_messages.metadata` JSONB. Backend is stateless.
- **AI Providers**: Gemini (primary) with Claude (fallback). Set `GEMINI_API_KEY` and/or `ANTHROPIC_API_KEY`. If only one is set, it becomes the sole provider. `openai_client.py` contains `AIClient` (aliased as `OpenAIClient` for compat).
- **SSE**: `POST /api/chat` returns `StreamingResponse` with event types: thinking, question, classified, synced, error, token, done.
- **Tasks**: Stored in PostgreSQL `tasks` table. Notion sync is optional — runs as a background task after create/update when user has Notion configured.
- **Notion**: Rate-limited with `asyncio.Semaphore(3)` + exponential backoff on 429. Field mapping is user-configurable.
- **Routers vs Services**: Routers handle HTTP concerns only. All business logic in `services/`.
- **Models**: All primary keys are UUIDs. Use `UUIDPrimaryKeyMixin` and `TimestampMixin` from `models/base.py`.

## Testing

Tests are in `tests/`. Unit tests (auth, mapper, ai_chain) don't require a database. The health test needs the app but uses ASGITransport (no real HTTP). Set env vars via `conftest.py`.
