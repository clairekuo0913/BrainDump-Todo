# Frontend — BrainDump Todo

Next.js 16 application with App Router, TypeScript, Tailwind CSS.

@AGENTS.md

## Structure

- `src/app/` — App Router pages and layouts
  - `(app)/` — Authenticated route group (inbox, projects, today, later)
  - `(auth)/` — Login page
  - `setup/` — Notion onboarding flow
  - `api/auth/` — NextAuth route handler
- `src/components/` — React components organized by domain (chat, dashboard, layout, setup, ui)
- `src/lib/` — Utilities (api fetch wrapper, SSE client, NextAuth config)
- `src/hooks/` — Custom hooks (useChat, useTasks, useCalendar)
- `src/stores/` — Zustand stores (chatStore)
- `src/types/` — TypeScript type definitions

## Commands

```bash
nvm use 20          # Required: Node 20+
npm run dev         # Dev server on :3000
npm run build       # Production build
npm run lint        # ESLint
```

## Key Patterns

- **State**: Zustand for chat/SSE state, SWR for server data, NextAuth useSession for auth
- **Auth**: NextAuth v5 with Google provider; backend JWT stored inside NextAuth session
- **SSE**: fetch + ReadableStream (not EventSource) — needs POST + auth headers
- **Routing**: `(app)` route group does NOT add `/app` prefix to URLs. Routes are `/inbox`, `/projects`, etc.
- **Proxy**: Next.js 16 uses `src/proxy.ts` (renamed from middleware.ts)
- **Split pane**: AppShell renders dashboard (top ~55%) and chat (bottom ~45%) with draggable divider; mobile switches between views
