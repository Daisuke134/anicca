# Minimal relay (no DB)

Render free tier: Root Directory `products/anicca-products/apps/api`
Build: `npm install --omit=dev --ignore-scripts`
Start: `node src/minimalRelay.js`
Env: PROXY_GUEST_JWT_SECRET, MANAGER_PRODUCT_URL, MANAGER_SERVICE_TOKEN (PORT is set by Render)
Routes: GET /health, POST /api/auth/guest, POST /api/manager/{chat,decide,outcomes}, GET /api/manager/health
Local round trip (fake upstream): guest token -> chat 200 echo; no token 401; unknown path 404.
