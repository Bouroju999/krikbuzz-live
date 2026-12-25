# Krikbuzz Live 🏏
A mobile-first live cricket match centre with FastAPI, React, SQLAlchemy, WebSockets, predictions, fan chat and grounded match Q&A.

## Quick start
### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```
API: http://localhost:8000 · Docs: http://localhost:8000/docs  
The `demo` match simulator starts automatically and emits a delivery every 2.5 seconds.

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Set `VITE_API_URL` if the API is hosted elsewhere.

## Demo admin
Set `ADMIN_EMAIL` before starting the API, then sign up using that email. Admin role is assigned server-side. Never use the default JWT secret in production.

## Important production notes
- Use PostgreSQL (`DATABASE_URL=postgresql+psycopg://...`) for deployment.
- Configure a strong `JWT_SECRET`, HTTPS, trusted CORS origins, and managed secrets.
- The included AI commentary and moderation use deterministic safe fallbacks; connect a provider and enforce moderation policy before public launch.
- This demo uses an in-process WebSocket hub and in-memory rate limiter. Add Redis pub/sub + shared rate-limit storage for multi-instance deployments.
- For strict reconnect/live ordering under concurrent writes, use a per-match event log and subscription barrier (documented in ARCHITECTURE.md). Client deduplicates by sequence.
- The simulator resets the demo innings after 20 overs or 10 wickets. It is synthetic demo data, not a real match feed.

## Tests
```bash
cd backend
pip install pytest
pytest
```

## Deploy on Render

1. Sign in to Render and choose **New → Blueprint**.
2. Connect the GitHub repository `Bouroju999/krikbuzz-live`.
3. Render reads `render.yaml` and creates the `krikbuzz-api` backend and `krikbuzz-live` static frontend.
4. Wait for both services to finish their first deploy, then open `https://krikbuzz-live.onrender.com`.

The blueprint uses free services and SQLite for a zero-cost demo setup. Free web services can sleep when idle, so the first request may take a little time to wake. SQLite on a free instance is not durable across redeploys/restarts; use a managed PostgreSQL database and set `DATABASE_URL` before using this beyond a temporary demo. The simulator is synthetic demo data, not a live cricket data feed.

If Render asks for approval or billing details, review them before confirming. Do not paste secrets into GitHub.


## Sportradar live cricket integration

The backend provides `/api/sportradar/status`, `/api/sportradar/matches/live`, `/api/sportradar/matches/{match_id}/summary`, and `/api/sportradar/matches/{match_id}/timeline`.

Configure on the Render API service: `SPORTRADAR_API_KEY` (secret) and `SPORTRADAR_ACCESS_LEVEL` (`t` for trial or `p` for production, according to your account). When the key is present, the synthetic simulator is disabled. Without a key, the live panel explains how to configure it and the demo remains available. Actual competition and feed coverage depend on the Sportradar subscription.
