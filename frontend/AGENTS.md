# Next.js 16 — Breaking Changes

This project uses Next.js 16 which has breaking changes from earlier versions. **Always read the relevant guide in `node_modules/next/dist/docs/` before writing any code.** Heed deprecation notices.

## Key Differences

- **Proxy, not Middleware**: `src/proxy.ts` replaces `middleware.ts`. Same API, renamed for clarity.
- **Node 20+ required**: The runtime requires Node.js 20 or later.
- **Check docs first**: If unsure about any API, route convention, or config option, read the corresponding doc file before assuming it works the same as Next.js 14/15.
