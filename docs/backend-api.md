# Backend API Reference

Base URL: `http://localhost:8000`

## Authentication

All protected endpoints require: `Authorization: Bearer <jwt>`

JWT is obtained from `POST /api/auth/register`.

---

## Endpoints

### Health

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/health` | No | Health check |

**Response**: `{"status": "ok"}`

---

### Auth (`/api/auth`)

#### POST `/api/auth/register`
Upsert user, encrypt Google token, return JWT.

**Request**:
```json
{
  "email": "user@example.com",
  "name": "John Doe",
  "google_token": "ya29.abc..."
}
```

**Response** (`TokenResponse`):
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "name": "John Doe",
    "has_notion": false
  }
}
```

#### GET `/api/auth/notion` (Auth required)
Redirects to Notion OAuth consent URL.

#### GET `/api/auth/notion/callback?code=...&state=...`
Exchanges Notion auth code for token, stores encrypted, redirects to frontend.

---

### Chat (`/api/chat`)

#### POST `/api/chat` (Auth required)
SSE streaming endpoint. Returns `text/event-stream`.

**Request**:
```json
{
  "message": "buy milk and finish report",
  "session_id": null
}
```

**SSE Event Types** (in order):

| Event | Payload | When |
|-------|---------|------|
| `thinking` | `{"stage": "parse\|clarify\|organize"}` | Processing begins |
| `token` | `{"item_id": 1, "token": "word"}` | Streaming clarify text |
| `question` | `{"item_id": 1, "text": "...", "is_clear": true\|false}` | Clarify question or [CLEAR] |
| `classified` | `{"id": 1, "title": "...", "gtd_type": "...", ...}` | Item classified |
| `error` | `{"message": "..."}` | Processing failed |
| `done` | `{"session_id": "uuid"}` | Stream complete |

**Chat Flow (State Machine)**:

```
New message (session_id=null)
  → Stage 1: PARSE — AI extracts items from text (function calling)
  → Stage 2: CLARIFY — For each item:
      → AI asks question → emit "question" (is_clear=false) → WAIT for user reply
      → AI marks [CLEAR] → emit "question" (is_clear=true) → next item
  → Stage 3: ORGANIZE — AI classifies all items into GTD buckets (function calling)
      → emit "classified" for each item
  → emit "done"

Follow-up message (session_id=uuid)
  → Load chain_state from last assistant message
  → Resume from current stage (usually clarify)
```

**Chain State** (persisted in `chat_messages.metadata`):
```json
{
  "items": [
    {
      "id": 1,
      "raw": "buy milk",
      "title": "Buy milk",
      "status": "needs_clarify|ready_to_classify|classified",
      "context": ["User: tomorrow", "[CLEAR] ..."]
    }
  ],
  "stage": "parse|clarify|organize|done",
  "pending_item_id": 1
}
```

---

### Tasks (`/api/tasks`)

Response uses **camelCase** (e.g., `gtdType`, `dueDate`, `notionPageId`).

#### GET `/api/tasks` (Auth required)
List user's tasks. Optional filter: `?gtd_type=next_action`

**Response**: `TaskOut[]`
```json
[
  {
    "id": "uuid",
    "title": "Buy milk",
    "gtdType": "next_action",
    "status": "not_started",
    "dueDate": null,
    "project": null,
    "context": null,
    "notes": null,
    "notionPageId": null,
    "notionSyncedAt": null,
    "createdAt": "2026-03-20T10:00:00Z"
  }
]
```

#### POST `/api/tasks` (Auth required)
Create a task. Background Notion sync if configured.

**Request** (`TaskCreate`):
```json
{
  "title": "Buy milk",
  "gtd_type": "next_action",
  "status": "not_started",
  "due_date": null,
  "project": null,
  "context": null,
  "notes": null
}
```

**Response**: `TaskOut`

#### POST `/api/tasks/confirm` (Auth required)
Batch create tasks (from chat classification).

**Request**: `TaskCreate[]`
**Response**: `TaskOut[]`

#### PATCH `/api/tasks/{task_id}` (Auth required)
Update a task by UUID. Background Notion sync if configured.

**Request** (`TaskUpdate` — all fields optional):
```json
{
  "status": "done"
}
```

**Response**: `TaskOut`
**Error**: 404 if task not found

---

### Calendar (`/api/calendar`)

#### GET `/api/calendar/today` (Auth required)
Today's Google Calendar events. Error 400 if Google not connected.

#### GET `/api/calendar/week` (Auth required)
This week's events. Error 400 if Google not connected.

---

### Notion Config (`/api/notion`)

#### GET `/api/notion/databases` (Auth required)
List user's Notion databases. Error 400 if Notion not connected.

#### POST `/api/notion/setup` (Auth required)
Save database selection and field mapping.

**Request**:
```json
{
  "database_id": "abc123",
  "field_mapping": {
    "name": "Task Name",
    "gtd_type": "GTD Type",
    "status": "Status",
    "due_date": "Due Date",
    "project": "Project",
    "context": "Context",
    "notes": "Notes"
  }
}
```

---

## GTD Types

`project`, `next_action`, `waiting_for`, `someday_maybe`, `reference`, `calendar`

## Task Statuses

`not_started`, `in_progress`, `done`, `waiting`
