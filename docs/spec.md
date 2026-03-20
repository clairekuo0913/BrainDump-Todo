# BrainDump Todo — Product Spec

> AI 對話式思緒拆解器：聊天就好，AI 幫你整理成可執行的任務，同步到你的 Notion。

---

## 1. Problem statement

大部分人的任務管理失敗，不是因為沒有工具，而是因為：

1. **腦袋裡的東西太混亂，不知道從何開始整理** — 現有工具（Todoist、Notion、Things）要求你「已經想好要做什麼」才能輸入，但真正的痛點是「還沒想清楚」的階段。
2. **GTD 的 Clarify 步驟太累** — GTD 方法論的核心在於 Capture → Clarify → Organize，但 Clarify（釐清每一條到底是什麼、該怎麼做）全靠人工，大部分人在這步就放棄了。
3. **Project 沒分好，Todo 就廢了** — 「準備面試」不是一個 task，是一個 project。但大部分人把它當 task 丟進清單，然後永遠不會開始。
4. **工具太複雜或太封閉** — 純 GTD app（Nirvana）沒有 AI；有 AI 的工具（Goblin.tools）只做一次性拆解不會追問；所有工具都把資料鎖在自己的系統裡。

---

## 2. Solution overview

BrainDump Todo 是一個**入口極低但底層邏輯扎實**的工具。

使用者只需要用聊天的方式把腦袋裡的東西倒出來。AI 會：
- **追問釐清**（不是一次性生成，而是對話式引導）
- **自動分類**到 GTD 的桶子裡（Next Action / Project / Calendar / Someday / Waiting For / Reference / Trash / Delegate）
- **同步到 Notion Database**，讓任務進入使用者自己的工作系統
- **讀取 Google Calendar**，提供上下文（不是排程工具）

核心哲學：**這個工具只負責 GTD 的前三步（Capture → Clarify → Organize），第四步 Reflect 和第五步 Engage 交給 Notion + Calendar。**

---

## 3. Target users

- 有在用 Notion 但 todo 系統半殘的人
- 知道 GTD 或子彈筆記但執行不下去的人
- 想要一個簡單入口把腦中想法變成行動的人
- 不想學新工具、不想手動分類的人

---

## 4. Core features (MVP)

### 4.1 Chat interface — Brain dump + AI clarify

| 項目 | 說明 |
|------|------|
| 輸入方式 | 純文字聊天框，自由格式輸入 |
| AI 行為 | 收到 brain dump 後，AI 進入 Clarify 模式，逐條追問 |
| 追問邏輯 | 基於 GTD Clarify 流程：這是什麼？需要行動嗎？下一步具體是什麼？有截止時間嗎？是一個步驟還是一個 project？ |
| 上下文感知 | AI 讀取使用者的 Google Calendar + 現有 Notion Projects，在追問時提供相關資訊（例：「你明天 calendar 排滿了，這件事要今天先處理嗎？」）|
| 輸出 | 釐清後自動分類到 GTD 桶，使用者確認後同步到 Notion |

**Prompt chain 設計（三階段）：**

```
Stage 1: Parse（解析）
  System: 你是 GTD 助理。使用者會用自然語言傾倒腦中的想法。
         你的任務是把這段文字拆解成獨立的 items。
  Input:  使用者的 brain dump 文字
  Output: JSON array of raw items
         [{"raw": "明天要交報告", "id": 1}, {"raw": "牙醫下午三點", "id": 2}, ...]

Stage 2: Clarify（釐清）
  System: 對每個 item，判斷是否需要追問。
         參考使用者的 calendar 和現有 projects。
         如果 item 已經夠清楚（例：「牙醫下午三點」），直接分類。
         如果模糊（例：「那個 API 的事」），生成追問問題。
  Input:  parsed items + calendar context + existing projects
  Output: [
    {"id": 1, "status": "needs_clarify", "questions": ["報告主題是什麼？大概還需要做哪些步驟？"]},
    {"id": 2, "status": "clear", "classification": "calendar", "title": "牙醫", "datetime": "..."}
  ]

Stage 3: Organize（組織）
  System: 把釐清後的 items 分類到 GTD 桶。
         如果一個 item 需要多個步驟，標記為 Project 並拆出 Next Actions。
  Input:  clarified items
  Output: [
    {
      "type": "project",
      "title": "交提案報告",
      "next_actions": ["整理競品分析資料", "補完技術架構段落", "輸出 PDF"],
      "due": "2026-03-21"
    },
    {
      "type": "calendar",
      "title": "牙醫",
      "datetime": "2026-03-21T15:00"
    }
  ]
```

### 4.2 Dashboard — 結構化檢視

四個 tab，資料來源皆為 Notion Database：

| Tab | 內容 | 說明 |
|-----|------|------|
| Projects | Project 列表 + 底下的 Next Actions + 進度條 | 核心 view。讓使用者看到「全局」和每個 project 的進展 |
| Today | Google Calendar 行程 + 今日可做的 Next Actions | 不是排程，是「你今天有空的話可以做這些」 |
| Inbox | 還沒釐清的 items | Brain dump 後 AI 還沒問完的、使用者還沒確認分類的 |
| Later | Someday/Maybe + Waiting For | 低壓力存放區，不急但不想忘 |

**關鍵設計原則：**
- Dashboard 和 Chat 永遠同時可見（上 Dashboard 下 Chat）
- 使用者不需要手動決定「這個該放哪」— AI 分類，使用者只需確認
- Dashboard 的資料是 Notion Database 的即時映射，不是另一份資料

### 4.3 Notion integration

| 項目 | 說明 |
|------|------|
| 認證 | Notion OAuth 2.0（Public integration） |
| 資料模型 | 使用者授權後，選擇一個 Notion Database 作為 task 儲存位置 |
| 同步方向 | 雙向讀寫 — 從 chat 寫入 Notion，Dashboard 從 Notion 讀取 |
| Database schema 要求 | 最低欄位：Title, Status, GTD Type, Project, Due Date, Notes |
| 彈性 | 使用者可以用自己現有的 Notion template，只需映射欄位 |

**Notion Database 建議 schema：**

```
| Property     | Type          | 說明                                          |
|-------------|---------------|-----------------------------------------------|
| Name        | Title         | 任務名稱                                       |
| GTD Type    | Select        | next_action / project / calendar / someday /   |
|             |               | waiting_for / reference / delegate             |
| Status      | Status        | not_started / in_progress / done               |
| Project     | Relation      | 關聯到哪個 Project（self-relation）              |
| Due Date    | Date          | 截止日期（可選）                                 |
| Context     | Multi-select  | @home / @work / @computer / @phone / @errands  |
| Energy      | Select        | high / medium / low                            |
| Notes       | Rich text     | AI 釐清過程中的備註                              |
| Source      | Select        | braindump_chat / manual                        |
| Created     | Created time  | 自動                                           |
```

### 4.4 Google Calendar integration（read-only）

| 項目 | 說明 |
|------|------|
| 認證 | Google OAuth 2.0 |
| 權限 | 唯讀（`calendar.readonly` scope） |
| 用途 1 | Dashboard「Today」tab 顯示今日行程 |
| 用途 2 | AI Clarify 時的上下文（「你明天 10-12 有會議，報告要在那之前交嗎？」）|
| 不做 | 不寫入 Calendar、不排程、不取代使用者的日曆 app |

---

## 5. Technical architecture

```
┌─────────────────────────────────────────────────┐
│                   Frontend                       │
│        Next.js (React) + Tailwind CSS           │
│   ┌──────────────┐  ┌────────────────────┐      │
│   │  Chat UI     │  │  Dashboard (tabs)  │      │
│   │  - input     │  │  - Projects        │      │
│   │  - messages  │  │  - Today           │      │
│   │  - confirm   │  │  - Inbox           │      │
│   │              │  │  - Later           │      │
│   └──────┬───────┘  └────────┬───────────┘      │
└──────────┼───────────────────┼──────────────────┘
           │ WebSocket / REST  │ REST
           ▼                   ▼
┌─────────────────────────────────────────────────┐
│                Backend (FastAPI)                  │
│                                                  │
│  /api/chat          → Prompt chain processing    │
│  /api/tasks         → CRUD (proxy to Notion)     │
│  /api/notion/auth   → OAuth flow                 │
│  /api/notion/sync   → Read/write Notion DB       │
│  /api/calendar      → Read Google Calendar       │
│                                                  │
│  ┌─────────────┐ ┌──────────┐ ┌──────────────┐  │
│  │ OpenAI API  │ │ Notion   │ │ Google Cal   │  │
│  │ (GPT-4o)    │ │ API      │ │ API          │  │
│  └─────────────┘ └──────────┘ └──────────────┘  │
│                                                  │
│  ┌─────────────────────────────────────────┐     │
│  │  PostgreSQL                              │     │
│  │  - users (auth, tokens)                 │     │
│  │  - chat_sessions                        │     │
│  │  - chat_messages                        │     │
│  │  - notion_config (db_id, field_mapping) │     │
│  └─────────────────────────────────────────┘     │
└─────────────────────────────────────────────────┘
```

### Tech stack

| Layer | Technology | 理由 |
|-------|-----------|------|
| Frontend | Next.js + Tailwind CSS | SSR for SEO、React 生態系、快速開發 |
| Backend | Python FastAPI | 非同步處理 chat stream、你最熟悉的語言 |
| AI | OpenAI GPT-4o API | Prompt chaining + function calling |
| Database | PostgreSQL | 儲存使用者設定、chat 歷史（task 本身存在 Notion） |
| Auth | NextAuth.js | Google + Notion OAuth 整合 |
| Deploy | Vercel (frontend) + Railway (backend) | 免費/低成本、快速部署 |

---

## 6. Database schema (PostgreSQL)

注意：**任務本身不存在這裡，存在使用者的 Notion Database**。PostgreSQL 只存應用程式自己需要的資料。

```sql
-- 使用者
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    name            VARCHAR(255),
    notion_token    TEXT,          -- encrypted, Notion OAuth access token
    google_token    TEXT,          -- encrypted, Google OAuth access token
    notion_db_id    VARCHAR(255),  -- 使用者選擇的 Notion Database ID
    field_mapping   JSONB,         -- 欄位映射設定
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Chat sessions
CREATE TABLE chat_sessions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    ended_at        TIMESTAMPTZ
);

-- Chat messages
CREATE TABLE chat_messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role            VARCHAR(20) NOT NULL,  -- 'user' | 'assistant' | 'system'
    content         TEXT NOT NULL,
    metadata        JSONB,                 -- parsed items, classifications, etc.
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Notion sync log（追蹤同步狀態）
CREATE TABLE notion_sync_log (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    notion_page_id  VARCHAR(255),
    action          VARCHAR(50),   -- 'create' | 'update' | 'delete'
    payload         JSONB,
    status          VARCHAR(20),   -- 'success' | 'failed'
    error           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 7. API endpoints

### Chat

```
POST /api/chat
Body: { session_id, message }
Response: SSE stream of AI responses
  - type: "thinking"  → AI 正在處理
  - type: "question"  → AI 追問（顯示在 chat）
  - type: "classified" → item 已分類（更新 dashboard）
  - type: "synced"    → 已同步到 Notion
```

### Tasks (Notion proxy)

```
GET    /api/tasks                → 從 Notion DB 讀取所有 tasks
GET    /api/tasks?type=project   → 篩選特定 GTD type
POST   /api/tasks                → 建立新 task（寫入 Notion）
PATCH  /api/tasks/:notion_page_id → 更新 task
DELETE /api/tasks/:notion_page_id → 刪除 task
```

### Auth

```
GET  /api/auth/notion          → 開始 Notion OAuth flow
GET  /api/auth/notion/callback → OAuth callback
GET  /api/auth/google          → 開始 Google OAuth flow
GET  /api/auth/google/callback → OAuth callback
```

### Calendar

```
GET /api/calendar/today   → 取得今日 Google Calendar 事件
GET /api/calendar/week    → 取得本週事件（for AI context）
```

### Notion config

```
GET  /api/notion/databases       → 列出使用者可選的 Notion databases
POST /api/notion/config          → 儲存使用者選擇的 DB + 欄位映射
GET  /api/notion/config          → 取得目前設定
```

---

## 8. Non-goals (MVP 不做)

- 不做手機 app（先做 responsive web）
- 不做排程/時間區塊規劃
- 不做 Calendar 寫入
- 不做多人協作
- 不做離線模式
- 不做自訂 AI 人格
- 不取代 Notion 的 UI（使用者想要進階編輯就去 Notion）

---

## 9. Success metrics

| 指標 | 目標 |
|------|------|
| Brain dump → 分類完成率 | > 80% 的 items 在一次對話內完成分類 |
| Notion 同步成功率 | > 95% |
| 使用者回訪率 | 第二天回來用的比例 > 40% |
| Inbox 清零率 | 使用者每次使用後 inbox 清空的比例 > 60% |

---

## 10. 資料科學應用點（課程作業對應）

| 應用 | 說明 |
|------|------|
| NLP / Prompt Engineering | 設計三階段 prompt chain（Parse → Clarify → Organize），將非結構化文字轉為結構化任務 |
| 文本分類 | 自動判斷 GTD type（next_action / project / calendar / someday / waiting_for / reference / trash / delegate） |
| 資料結構轉換 | 自然語言對話 → JSON → Notion Database properties 的完整 pipeline |
| 使用者行為分析 | 分析 brain dump 時段分佈、任務分類比例、Project 完成率、Inbox 滯留時間等數據，產出視覺化 dashboard |
