# x402-agents on Cloudflare Workers

Port of `apps/x402-agents` (Express) to Workers (2026-11-29).
- Live: https://x402-agents.anicca-ai.workers.dev
- Express 5 via `cloudflare:node` `handleAsNodeRequest` (lazy init in the fetch handler).
- Prisma replaced by a D1 shim (`src/lib/prisma.js`), D1 db `x402-agents`, schema `schema.sql`. Existing 37 public settlements imported from the Railway feed.
- Secrets (wrangler secrets, never committed): OPENAI_API_KEY, CDP_API_KEY_ID, CDP_API_KEY_SECRET, X402_WALLET_ADDRESS.
- Deploy: `CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=fb4d962ca86b1ee422ac466297ae62d2 npx wrangler deploy`
