# Anicca Monk DB — remote MCP server

Read-only Buddhist teachings database exposed over MCP (stateless Streamable HTTP, JSON responses). One endpoint serves ChatGPT apps, Claude connectors, Muse connectors and any MCP client.

- Tools: `search_teachings`, `get_teaching`, `daily_dhamma` (all `readOnlyHint: true`).
- Data: `data/teachings.json`. Seed = full Dhammapada (423 verses), F. Max Müller’s 1881 public-domain translation via Project Gutenberg eBook #2017. Rebuild with `npm run build-data` (raw source: `scripts/raw-dhp-muller/pg2017.txt`).
- Run locally: `npm run dev` → `http://localhost:8787/mcp`. Test: `npm test`.
- Live endpoint: `https://aniccaai.com/.netlify/functions/monk-teachings-mcp` (Netlify function in `Daisuke134/anicca-products`). Cloudflare Workers is optional (`npx wrangler deploy`); `src/server.mjs` exports `{ fetch }`, so it also runs on Vercel/Netlify/Deno edge.

Spec and store submission steps: `docs/team/specs/monk-db-plugin.md`.
