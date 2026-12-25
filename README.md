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
