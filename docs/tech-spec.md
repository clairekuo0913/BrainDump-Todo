# BrainDump Todo — Technical Specification

## Context

This tech spec translates the product spec (`docs/spec.md`) into an actionable implementation plan. BrainDump Todo is an AI-powered conversational GTD task clarification tool: users brain dump via chat → AI clarifies with GTD questions → auto-classifies into GTD buckets → syncs to Notion. No code exists yet — this is a greenfield project.

---

## 1. Project Structure (Monorepo)

```
braindump-todo/
├── frontend/                       # Next.js application
│   ├── src/
│   │   ├── app/                    # App Router
│   │   │   ├── layout.tsx          # Root layout (providers, fonts)
│   │   │   ├── page.tsx            # Landing / redirect to /app
│   │   │   ├── (auth)/login/page.tsx
│   │   │   ├── (app)/              # Authenticated route group
│   │   │   │   ├── layout.tsx      # App shell: dashboard top + chat bottom
│   │   │   │   ├── page.tsx        # Redirect to /app/inbox
│   │   │   │   ├── projects/page.tsx
│   │   │   │   ├── today/page.tsx
│   │   │   │   ├── inbox/page.tsx
│   │   │   │   └── later/page.tsx
│   │   │   ├── setup/page.tsx      # Onboarding: Notion + Google connect
│   │   │   └── api/auth/[...nextauth]/route.ts
│   │   ├── components/
│   │   │   ├── chat/               # ChatPanel, ChatInput, MessageList, MessageBubble, ClarifyCard, ClassifiedCard, ThinkingIndicator
│   │   │   ├── dashboard/          # DashboardTabs, ProjectList, ProjectCard, TodayView, InboxList, LaterList, TaskItem, CalendarEvent
│   │   │   ├── layout/             # AppShell (split pane), Navbar
│   │   │   ├── setup/              # NotionConnect, GoogleConnect, FieldMapper
│   │   │   └── ui/                 # Primitives (button, badge, etc.)
│   │   ├── lib/
│   │   │   ├── api.ts              # Fetch wrapper for backend
│   │   │   ├── sse.ts              # SSE client (fetch + ReadableStream, not EventSource — need POST + auth headers)
│   │   │   └── auth.ts             # NextAuth config
│   │   ├── hooks/
│   │   │   ├── useChat.ts          # Chat SSE state management
│   │   │   ├── useTasks.ts         # SWR for Notion tasks
│   │   │   └── useCalendar.ts
│   │   ├── stores/
│   │   │   └── chatStore.ts        # Zustand: messages, streaming state, pending/classified items
│   │   └── types/
│   │       ├── chat.ts             # Message, SSEEvent, ParsedItem, ClassifiedItem
│   │       └── task.ts             # NotionTask, GTDType, Status
│   ├── tailwind.config.ts
│   ├── next.config.js
│   └── package.json
│
├── backend/                        # Python FastAPI
│   ├── app/
│   │   ├── main.py                 # App factory, CORS, lifespan
│   │   ├── config.py               # Pydantic Settings (.env)
│   │   ├── dependencies.py         # get_db, get_current_user
│   │   ├── routers/
│   │   │   ├── chat.py             # POST /api/chat (SSE stream)
│   │   │   ├── tasks.py            # CRUD /api/tasks (Notion proxy)
│   │   │   ├── auth.py             # OAuth flows
│   │   │   ├── calendar.py         # GET /api/calendar/*
│   │   │   └── notion_config.py    # DB selection + field mapping
│   │   ├── services/
│   │   │   ├── ai_chain.py         # 3-stage prompt chain state machine
│   │   │   ├── ai_prompts.py       # System prompts per stage
│   │   │   ├── openai_client.py    # OpenAI API wrapper (streaming)
│   │   │   ├── notion_service.py   # Notion API CRUD
│   │   │   ├── notion_mapper.py    # Field mapping engine
│   │   │   ├── calendar_service.py # Google Calendar reader
│   │   │   └── auth_service.py     # Token encryption, JWT
│   │   ├── models/                 # SQLAlchemy models (user, chat, sync_log)
│   │   ├── schemas/                # Pydantic request/response
│   │   └── db/
│   │       ├── session.py          # AsyncSession (asyncpg)
│   │       └── migrations/         # Alembic
│   ├── tests/
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── Dockerfile
│
├── docker-compose.yml              # Local dev: postgres + backend + frontend
└── .env.example
```

---

## 2. Implementation Phases

### Phase 0: Foundation (Days 1–2)
- Init Next.js (App Router, Tailwind, TS) + FastAPI (SQLAlchemy async, Alembic)
- `docker-compose.yml` for PostgreSQL
- Run Alembic migrations (4 tables: users, chat_sessions, chat_messages, notion_sync_log)
- `/api/health` endpoint, verify frontend → backend connectivity
- CORS config

### Phase 1: Authentication (Days 3–5)
- NextAuth.js with Google provider (include `calendar.readonly` scope)
- Backend `POST /api/auth/register` — upsert user, issue JWT
- JWT middleware on backend (`Depends(get_current_user)`)
- Login page + protected `(app)` route group
- Token stored inside NextAuth session (not localStorage)

### Phase 2: Chat Core (Days 6–10)
- Chat UI components: ChatPanel, ChatInput, MessageList, MessageBubble
- SSE endpoint `POST /api/chat` with streaming response
- 3-stage AI prompt chain (`ai_chain.py`) — see Section 5
- `useChat` hook + Zustand store for chat state
- ThinkingIndicator, ClarifyCard, ClassifiedCard components
- Message persistence to `chat_messages`

### Phase 3: Notion Integration (Days 11–16)
- Notion OAuth flow (separate from login — it's an integration, not auth provider)
- Setup page: list databases, pick one, field mapping UI
- `notion_mapper.py` — bidirectional field translation
- `notion_service.py` — CRUD against Notion API
- `POST /api/tasks` writes confirmed items to Notion
- `notion_sync_log` for every sync operation
- Rate limiting: `asyncio.Semaphore(3)`, exponential backoff on 429

### Phase 4: Dashboard (Days 17–21)
- 4 tabs: Projects, Today, Inbox, Later
- `GET /api/tasks` proxies Notion queries with filters
- SWR caching with 30s background revalidation
- Split-pane AppShell layout (dashboard top, chat bottom)
- Inline status toggle → `PATCH /api/tasks/:id`
- ProjectCard with progress bar (done/total next actions)

### Phase 5: Google Calendar (Days 22–24)
- `calendar_service.py` reads today/week events
- Feed calendar context into Stage 2 (Clarify) prompts
- CalendarEvent component in TodayView

### Phase 6: Polish & Deploy (Days 25–30)
- Error handling: toasts, SSE reconnection, rate limit retries
- Loading skeletons, responsive design
- Deploy: Vercel (frontend) + Railway (backend + Postgres)
- E2E smoke test

---

## 3. Frontend Architecture

### State Management

| Category | Solution | Rationale |
|---|---|---|
| Chat messages + SSE stream | **Zustand** (`chatStore.ts`) | Frequent SSE push updates, imperative mutations |
| Server data (tasks, calendar) | **SWR** | Cache, background refetch, dedup |
| Auth session | **NextAuth `useSession`** | Built-in |
| UI state (active tab, modals) | Local `useState` | No need to globalize |

### Zustand Chat Store

```typescript
interface ChatStore {
  sessions: Map<string, ChatSession>;
  activeSessionId: string | null;
  isStreaming: boolean;
  pendingItems: ParsedItem[];
  classifiedItems: ClassifiedItem[];
  sendMessage: (content: string) => void;
  handleSSEEvent: (event: SSEEvent) => void;
  confirmClassification: (itemId: string) => void;
  editClassification: (itemId: string, changes: Partial<ClassifiedItem>) => void;
}
```

### Layout

- `(app)/layout.tsx` renders **AppShell**: vertically split pane (dashboard ~55%, chat ~45%)
- Draggable resize handle between panes
- < 768px: tab bar switching between Dashboard and Chat views

### SSE Client

Use `fetch` + `ReadableStream` (not `EventSource` — need POST + auth headers):

```typescript
// lib/sse.ts — POST to /api/chat, parse SSE events from stream
fetch(url, { method: "POST", headers: { Authorization: `Bearer ${jwt}` }, body, signal })
  .then(res => res.body.getReader())
  // Parse "event:" and "data:" lines, dispatch to handlers
```

---

## 4. Backend Architecture

### Module Responsibilities

- `routers/` — HTTP layer only (parse request, call service, return response)
- `services/` — All business logic
- `models/` — SQLAlchemy ORM
- `schemas/` — Pydantic validation
- `dependencies.py` — `get_db()` (AsyncSession), `get_current_user()` (JWT decode)

### Error Handling

Custom exceptions: `NotionAPIError`, `NotionNotConfiguredError`, `OpenAIError`, `SyncConflictError` — registered as FastAPI exception handlers returning structured JSON errors.

---

## 5. AI Prompt Chain (Core Logic)

### State Machine (Not 3 Sequential Calls)

```
User sends brain dump
    → Stage 1 (Parse): extract items from raw text → SSE "thinking"
    → Stage 2 (Clarify): per-item
        → if clear: SSE "classified" → Stage 3
        → if unclear: SSE "question" → wait for user reply → re-run Stage 2
    → Stage 3 (Organize): assign GTD buckets → SSE "classified"
    → User confirms → POST /api/tasks → SSE "synced"
```

### Chain State Persistence

Stored in `chat_messages.metadata` JSONB:

```json
{
  "chain_state": {
    "items": [
      {"id": 1, "raw": "明天要交報告", "status": "needs_clarify", "context": []},
      {"id": 2, "raw": "牙醫下午三點", "status": "classified", "classification": {}}
    ],
    "stage": "clarify",
    "pending_item_id": 1
  }
}
```

Backend is **stateless** — chain state survives server restarts.

### OpenAI Function Calling

- **Stage 1** + **Stage 3**: Use `tools` (function calling) to enforce structured JSON output
- **Stage 2**: Conversational prompt (no function calling) — generates natural-language questions
- Stream Stage 2 tokens directly for "typing" effect; buffer Stage 1/3 function call args then parse

### SSE Event Types

| Event | Payload | Frontend Action |
|---|---|---|
| `thinking` | `{ stage }` | Show indicator |
| `question` | `{ item_id, text, token? }` | Render ClarifyCard (stream tokens if present) |
| `classified` | `{ item_id, type, title, ... }` | Render ClassifiedCard |
| `synced` | `{ item_id, notion_page_id }` | Checkmark + SWR revalidation |
| `error` | `{ message }` | Toast |

---

## 6. Authentication Flow

### Architecture

NextAuth handles Google OAuth. Backend issues **its own JWT** (decouples frontend auth from Python backend).

```
1. User signs in with Google via NextAuth
2. NextAuth jwt callback → POST /api/auth/register { email, name, google_token }
3. Backend upserts user, encrypts google_token (Fernet), returns { jwt, user }
4. Frontend stores backend JWT inside NextAuth session token
5. All backend calls: Authorization: Bearer <backend-jwt>
```

### Notion OAuth (Separate)

Not a login provider — connected after user is logged in:
1. Frontend → `GET /api/auth/notion` → redirect to Notion consent
2. Notion → callback → backend exchanges code, encrypts token, stores in DB
3. Redirect back to frontend setup page

### Token Storage

| Token | Location | Protection |
|---|---|---|
| NextAuth session | HTTP-only cookie | Signed by NEXTAUTH_SECRET |
| Backend JWT | Inside NextAuth session | HS256 signed, 24h expiry |
| Notion/Google tokens | PostgreSQL | Fernet encryption (ENCRYPTION_KEY) |

---

## 7. Notion Sync Architecture

### Field Mapping Engine (`notion_mapper.py`)

Users' Notion DBs have arbitrary property names. `field_mapping` (JSONB in users table) maps internal names → user's property names:

```json
{ "name": "Task Name", "gtd_type": "GTD Category", "status": "Status", "due_date": "Deadline" }
```

`NotionMapper.to_notion_properties(task)` → Notion API format
`NotionMapper.from_notion_page(page)` → internal task format

### Write Path (Chat → Notion)

User confirms ClassifiedCard → `POST /api/tasks` → `notion_mapper` → Notion API `POST /v1/pages` → `notion_sync_log`

### Read Path (Notion → Dashboard)

SWR calls `GET /api/tasks` → Notion API `POST /v1/databases/{id}/query` → `notion_mapper` → response

### Sync Strategy (MVP)

- **Last-write-wins** — no conflict resolution
- No webhooks (Notion doesn't have public webhooks yet)
- SWR revalidation every 30s picks up Notion-side changes
- Rate limiting: `asyncio.Semaphore(3)`, retry on 429 with exponential backoff

---

## 8. Environment Variables

```bash
# Frontend
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=<random-32-byte-base64>
GOOGLE_CLIENT_ID=<gcp>
GOOGLE_CLIENT_SECRET=<gcp>

# Backend
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/braindump
JWT_SECRET=<random-32-byte-hex>
ENCRYPTION_KEY=<fernet-key>
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
NOTION_CLIENT_ID=<notion>
NOTION_CLIENT_SECRET=<notion>
NOTION_REDIRECT_URI=http://localhost:8000/api/auth/notion/callback
FRONTEND_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000
```

---

## 9. Key Technical Decisions

| Decision | Choice | Rationale | Trade-off |
|---|---|---|---|
| Backend JWT | Separate from NextAuth | Clean decoupling, Python doesn't need NextAuth internals | Extra round-trip on first login |
| Tasks in Notion, not PG | Notion is source of truth | Core product value — user owns their data | Dashboard latency; limited queries |
| SSE over WebSocket | SSE | Unidirectional streaming is sufficient; simpler | Can't push unsolicited messages |
| Function calling | Stages 1 & 3 | Guarantees valid JSON output | ~200 extra tokens per call |
| Chain state in DB | chat_messages.metadata | Stateless backend; survives restarts | Serialize/deserialize overhead |
| Token encryption | Fernet | Simple, well-audited, includes HMAC | Single master key risk |
| No background workers | On-demand sync only | Operational simplicity for MVP | No retry on silent failures |

---

## 10. Testing Strategy

### Backend (pytest + pytest-asyncio + httpx)

- **ai_chain**: Mock OpenAI, test state machine transitions and JSON parsing
- **notion_mapper**: Unit test field mapping in both directions
- **notion_sync**: Mock Notion API, verify sync_log writes and rate-limit retry
- **chat router**: Mock AI chain, verify SSE event format
- **auth**: Test JWT issuance, Fernet encrypt/decrypt, expired token rejection

### Frontend (Vitest + React Testing Library + MSW)

- **ChatPanel**: Mock SSE endpoint, verify thinking/question/classified renders
- **Dashboard tabs**: Mock `/api/tasks`, verify task rendering and status toggle
- **useChat hook**: Unit test SSE lifecycle and error handling

### E2E (Playwright — Phase 6)

1. Login → setup → connect Notion → field mapping → arrive at app
2. Brain dump → thinking → classified items → confirm → dashboard update
3. Toggle task status on dashboard

---

## 11. Verification Plan

1. `docker compose up` → Postgres, backend (:8000), frontend (:3000) all running
2. Visit `/login` → Google OAuth → redirected to `/setup`
3. Connect Notion → pick database → map fields → redirected to `/app/inbox`
4. Type brain dump in chat → see thinking indicator → see AI questions → answer → see classified items
5. Confirm items → verify they appear in Notion database
6. Check dashboard tabs: Projects shows project with progress, Today shows calendar events
7. Toggle a task's status → verify update reflected in Notion
8. Run `pytest` in backend → all pass
9. Run `npm test` in frontend → all pass
