# Backend Architecture

## System Overview

```mermaid
graph TB
    subgraph Frontend["Frontend (Next.js)"]
        UI[Browser UI]
        NextAuth[NextAuth v5]
    end

    subgraph Backend["Backend (FastAPI)"]
        subgraph Routers
            AuthR[auth router]
            ChatR[chat router]
            TaskR[tasks router]
            CalR[calendar router]
            NotionR[notion_config router]
            HealthR[health router]
        end

        subgraph Services
            AuthS[auth_service]
            AIChain[ai_chain]
            AIClient[openai_client]
            TaskS[task_service]
            NotionS[notion_service]
            NotionM[notion_mapper]
            CalS[calendar_service]
        end

        subgraph Dependencies
            GetDB[get_db]
            GetUser[get_current_user]
        end
    end

    subgraph External
        Google[Google OAuth]
        GCal[Google Calendar API]
        Gemini[Gemini API]
        Claude[Claude API]
        NotionAPI[Notion API]
    end

    subgraph Storage
        PG[(PostgreSQL)]
    end

    UI -->|SSE stream| ChatR
    UI -->|REST| TaskR
    NextAuth -->|POST /register| AuthR
    UI -->|OAuth redirect| NotionR

    AuthR --> AuthS
    ChatR --> AIChain
    ChatR --> CalS
    TaskR --> TaskS
    CalR --> CalS
    NotionR --> NotionS

    AIChain --> AIClient
    AIClient -->|primary| Gemini
    AIClient -->|fallback| Claude
    TaskS -->|background| NotionS
    NotionS --> NotionM
    NotionS --> NotionAPI
    CalS --> GCal
    AuthS --> Google

    AuthR --> PG
    ChatR --> PG
    TaskR --> PG
    TaskS --> PG
```

## Authentication Flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant NA as NextAuth
    participant G as Google OAuth
    participant API as Backend API
    participant DB as PostgreSQL

    B->>NA: Click "Sign in with Google"
    NA->>G: Redirect to Google consent
    G->>NA: Auth code callback
    NA->>G: Exchange code for tokens
    G-->>NA: access_token, id_token

    Note over NA: jwt callback fires

    NA->>API: POST /api/auth/register<br/>{email, name, google_token}
    API->>API: Encrypt google_token (Fernet)
    API->>DB: Upsert user
    API->>API: Create JWT (HS256, 24h)
    API-->>NA: {access_token, user}

    Note over NA: Store backendToken in session

    NA-->>B: Session cookie set
    B->>API: All requests with<br/>Authorization: Bearer <jwt>
    API->>API: verify_jwt → get user_id
    API->>DB: SELECT user WHERE id=user_id
```

## Chat Flow — Full Brain Dump Cycle

```mermaid
sequenceDiagram
    participant B as Browser
    participant API as Chat Router
    participant Chain as AIChain
    participant AI as Gemini/Claude
    participant DB as PostgreSQL

    B->>API: POST /api/chat<br/>{message: "buy milk and call dentist", session_id: null}
    API->>DB: Create ChatSession
    API->>DB: Save user message

    Note over API: Load chain_state from<br/>last assistant message (null for new)

    API->>Chain: process_message(text, null)

    rect rgb(240, 248, 255)
        Note over Chain,AI: Stage 1: PARSE
        Chain->>B: SSE: thinking {stage: "parse"}
        Chain->>AI: chat_completion(PARSE_PROMPT, tools=PARSE_TOOLS)
        AI-->>Chain: function_call: parse_items({items: [...]})
        Note over Chain: items = [{id:1, title:"Buy milk"}, {id:2, title:"Call dentist"}]<br/>stage → "clarify"
    end

    rect rgb(255, 248, 240)
        Note over Chain,AI: Stage 2: CLARIFY (item 1)
        Chain->>B: SSE: thinking {stage: "clarify", item_id: 1}
        Chain->>AI: stream_chat_completion(CLARIFY_PROMPT for item 1)
        loop Token streaming
            AI-->>Chain: token
            Chain->>B: SSE: token {item_id: 1, token: "..."}
        end
        AI-->>Chain: full response
        Note over Chain: Response does NOT start with [CLEAR]
        Chain->>B: SSE: question {item_id: 1, text: "...", is_clear: false}
        Note over Chain: PAUSE — wait for user reply
    end

    Chain->>B: SSE: done {session_id: "abc"}
    API->>DB: Save assistant message + chain_state

    Note over B: User types answer

    B->>API: POST /api/chat<br/>{message: "tomorrow at Costco", session_id: "abc"}
    API->>DB: Save user message
    API->>DB: Load chain_state from last assistant msg

    Note over API: chain_state.stage = "clarify"<br/>pending_item_id = 1

    API->>Chain: process_message(answer, chain_state)

    rect rgb(255, 248, 240)
        Note over Chain: Stage 2: CLARIFY (resume)
        Note over Chain: Append "User: tomorrow at Costco" to item 1 context<br/>item 1 status → "ready_to_classify"

        Note over Chain,AI: Stage 2: CLARIFY (item 2)
        Chain->>B: SSE: thinking {stage: "clarify", item_id: 2}
        Chain->>AI: stream_chat_completion(CLARIFY_PROMPT for item 2)
        AI-->>Chain: "[CLEAR] Simple phone call..."
        Note over Chain: Response starts with [CLEAR]<br/>item 2 status → "ready_to_classify"
        Chain->>B: SSE: question {item_id: 2, text: "[CLEAR]...", is_clear: true}
    end

    rect rgb(240, 255, 240)
        Note over Chain: All items ready → Stage 3: ORGANIZE
        Chain->>B: SSE: thinking {stage: "organize"}
        Chain->>AI: chat_completion(ORGANIZE_PROMPT, tools=ORGANIZE_TOOLS)
        AI-->>Chain: function_call: classify_items({items: [...]})
        Chain->>B: SSE: classified {id:1, title:"...", gtd_type:"next_action", ...}
        Chain->>B: SSE: classified {id:2, title:"...", gtd_type:"next_action", ...}
        Note over Chain: stage → "done"
    end

    Chain->>B: SSE: done {session_id: "abc"}
    API->>DB: Save assistant message + chain_state

    Note over B: User clicks "Save Task" on classified cards

    B->>API: POST /api/tasks {title, gtd_type, ...}
    API->>DB: INSERT INTO tasks
    API-->>B: TaskOut (with id)
    Note over API: Background: sync_to_notion(task_id, user_id)
```

## Task Lifecycle

```mermaid
stateDiagram-v2
    [*] --> BrainDump: User types in chat

    BrainDump --> Parsed: AI extracts items
    Parsed --> Clarifying: AI asks questions
    Clarifying --> Clarifying: User answers, AI asks more
    Clarifying --> Ready: AI marks [CLEAR]
    Ready --> Classified: AI assigns GTD bucket

    Classified --> Saved: User clicks "Save Task"
    Saved --> NotionSynced: Background sync (if configured)
    Saved --> [*]: No Notion configured

    NotionSynced --> [*]

    state Saved {
        [*] --> PostgreSQL
        PostgreSQL --> Dashboard: Visible in Inbox/Projects/Today/Later
    }

    state Dashboard {
        not_started --> in_progress: Toggle
        in_progress --> done: Toggle
        done --> not_started: Toggle
    }
```

## AI Provider Failover

```mermaid
graph LR
    Request[AI Request] --> Primary{Gemini API}
    Primary -->|Success| Response[Return Response]
    Primary -->|Error| Fallback{Claude API}
    Fallback -->|Success| Response
    Fallback -->|Error| Raise[Raise Exception]

    style Primary fill:#4285f4,color:#fff
    style Fallback fill:#d97706,color:#fff
    style Response fill:#16a34a,color:#fff
    style Raise fill:#dc2626,color:#fff
```

```
AIClient
├── chat_completion(messages, tools)     # Non-streaming (Parse, Organize stages)
│   ├── Try: GeminiProvider.chat_completion()
│   └── Fallback: ClaudeProvider.chat_completion()
│
└── stream_chat_completion(messages)     # Streaming (Clarify stage)
    ├── Try: GeminiProvider.stream_chat_completion()
    └── Fallback: ClaudeProvider.stream_chat_completion()
```

## Notion Sync (Background)

```mermaid
sequenceDiagram
    participant R as Tasks Router
    participant TS as TaskService
    participant DB as PostgreSQL
    participant NS as NotionService
    participant NM as NotionMapper
    participant N as Notion API

    R->>TS: create_task(db, user_id, data)
    TS->>DB: INSERT INTO tasks
    TS-->>R: Task object
    R-->>R: BackgroundTasks.add_task(sync_to_notion)
    R-->>R: Return response to client immediately

    Note over TS: Background task starts

    TS->>DB: Load user (check Notion config)

    alt User has Notion configured
        TS->>TS: decrypt_token(notion_token_encrypted)
        TS->>NM: to_notion_properties(task_data)
        NM-->>TS: Notion-formatted properties

        alt New task (no notion_page_id)
            TS->>NS: create_page(token, db_id, properties)
            NS->>N: POST /v1/pages
            N-->>NS: page object
            NS-->>TS: {id: "notion-page-id"}
            TS->>DB: UPDATE task SET notion_page_id, notion_synced_at
        else Existing task (has notion_page_id)
            TS->>NS: update_page(token, page_id, properties)
            NS->>N: PATCH /v1/pages/{id}
            TS->>DB: UPDATE task SET notion_synced_at
        end

        TS->>DB: INSERT notion_sync_log (status: success)

    else User has NO Notion configured
        Note over TS: Return silently, do nothing
    end

    Note over TS: Errors caught silently,<br/>logged to notion_sync_log
```

## Database Schema

```mermaid
erDiagram
    users {
        uuid id PK
        string email UK
        string name
        text google_token_encrypted
        text notion_token_encrypted
        string notion_database_id
        jsonb field_mapping
        datetime created_at
        datetime updated_at
    }

    tasks {
        uuid id PK
        uuid user_id FK
        text title
        string gtd_type
        string status
        date due_date
        text project
        text context
        text notes
        string notion_page_id
        datetime notion_synced_at
        datetime created_at
        datetime updated_at
    }

    chat_sessions {
        uuid id PK
        uuid user_id FK
        string title
        datetime created_at
        datetime updated_at
    }

    chat_messages {
        uuid id PK
        uuid session_id FK
        enum role
        text content
        jsonb metadata
        datetime created_at
    }

    notion_sync_log {
        uuid id PK
        uuid user_id FK
        enum action
        string notion_page_id
        enum status
        text error_message
        datetime created_at
    }

    users ||--o{ tasks : "has"
    users ||--o{ chat_sessions : "has"
    users ||--o{ notion_sync_log : "has"
    chat_sessions ||--o{ chat_messages : "has"
```

## Request Routing

```mermaid
graph LR
    subgraph "HTTP Layer (Routers)"
        A["/api/health"]
        B["/api/auth/*"]
        C["/api/chat"]
        D["/api/tasks/*"]
        E["/api/calendar/*"]
        F["/api/notion/*"]
    end

    subgraph "Business Logic (Services)"
        S1[auth_service]
        S2[ai_chain + openai_client]
        S3[task_service]
        S4[calendar_service]
        S5[notion_service + mapper]
    end

    subgraph "Data (Models)"
        M1[User]
        M2[ChatSession + ChatMessage]
        M3[Task]
        M4[NotionSyncLog]
    end

    B --> S1 --> M1
    C --> S2 --> M2
    C --> S4
    D --> S3 --> M3
    D -.->|background| S5 --> M4
    E --> S4
    F --> S5
```

## Module Dependency Map

```
main.py
├── routers/
│   ├── health.py          (no dependencies)
│   ├── auth.py            → auth_service, models/user
│   ├── chat.py            → ai_chain, calendar_service, auth_service, models/chat
│   ├── tasks.py           → task_service, models/user
│   ├── calendar.py        → calendar_service, auth_service, models/user
│   └── notion_config.py   → notion_service, auth_service, models/user
│
├── services/
│   ├── auth_service.py    → config (JWT_SECRET, ENCRYPTION_KEY)
│   ├── ai_chain.py        → openai_client, ai_prompts
│   ├── openai_client.py   → config (API keys), google-genai, anthropic
│   ├── ai_prompts.py      (no dependencies — pure constants)
│   ├── task_service.py    → models/task, notion_service, notion_mapper, auth_service
│   ├── notion_service.py  → httpx (Notion API)
│   ├── notion_mapper.py   (no external dependencies)
│   └── calendar_service.py → httpx (Google Calendar API)
│
├── models/
│   ├── base.py            → sqlalchemy
│   ├── user.py            → base
│   ├── task.py            → base, user
│   ├── chat.py            → base, user
│   └── sync_log.py        → base, user
│
├── schemas/               (Pydantic — no cross-dependencies)
├── dependencies.py        → auth_service, db/session, models/user
├── exceptions.py          (no dependencies)
└── config.py              → pydantic_settings
```
