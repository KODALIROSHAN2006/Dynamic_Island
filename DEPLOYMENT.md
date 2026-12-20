# Zero-Configuration AI Assistant — Backend Deployment Guide

Anyone who downloads and installs **Windows Dynamic Island** from GitHub can use the AI Assistant immediately with **no `.env` file** and **no user-supplied Gemini API key**.

## Architecture

```text
Windows Desktop App (main.py / DynamicIslandPython.exe)
  └─> HostedBackendSearchProvider (island/services/ai_search.py)
        │  HTTPS GET  /api/ai/status   (no API key in client)
        │  HTTPS POST /api/ai/chat     (no API key in client)
        ▼
Hosted Express Backend (server.ts, Node 22+)
  ├─ CORS + JSON validation + input control-char sanitization
  ├─ Rate limiting (20/min, 150/hr, 2 concurrent per IP, 180/min global)
  └─ Reads process.env.GEMINI_API_KEY strictly on the server
        ▼
Google Gemini Interactions API (@google/genai) + Google Search grounding
```

## Production Endpoints

- `GET /api/health` — Returns `{ ok, status, aiConfigured, service, timestamp }`.
- `GET /api/ai/status` — Returns `{ available, status, provider, model, webSearchSupported, rateLimit, reason }`.
- `POST /api/ai/chat` — Validates `{ query, context, history, webSearch, stream }`, enforces limits, and streams SSE (`delta`, `done`, `error`) or JSON from Gemini.

Default production backend configured in `island/services/ai_search.py`:

```python
DEFAULT_AI_BACKEND_URL = "https://ais-pre-k7c7enxugvwrjtlumanewa-700643346519.asia-east1.run.app"
```

---

## Option A: Publish Shared App URL via AI Studio (Matches Default URL)

If you want `https://ais-pre-k7c7enxugvwrjtlumanewa-700643346519.asia-east1.run.app` to go live directly:

1. Store `GEMINI_API_KEY` in AI Studio **Secrets** (never commit `.env` or API keys to Git).
2. Click **Publish / Deploy** in AI Studio so the Shared App URL (`https://ais-pre-k7c7enxugvwrjtlumanewa-700643346519.asia-east1.run.app`) is provisioned.
3. Verify the live endpoint returns HTTP `200` and `"available": true`:

   ```bash
   curl https://ais-pre-k7c7enxugvwrjtlumanewa-700643346519.asia-east1.run.app/api/ai/status
   ```

---

## Option B: Deploy via Google Cloud Console (Cloud Run)

The repository includes a production `Dockerfile` (`node:22-slim`, builds Vite assets, prunes devDependencies, and runs `CMD ["node", "server.ts"]`).

### 1. Create the Gemini API Key Secret in Secret Manager
1. Open **Google Cloud Console** -> **Security** -> **Secret Manager**.
2. Click **Create Secret**.
3. **Name**: `GEMINI_API_KEY`.
4. **Secret value**: paste your Google AI Studio / Gemini API key, then click **Create secret**.

### 2. Deploy the Service in Cloud Run
1. Open **Cloud Run** -> **Write a function** / **Deploy container** -> choose **Continuously deploy from a repository** (connect `KODALIROSHAN2006/windows-dynamic-island`) or deploy via Cloud Build using the root `Dockerfile`.
2. **Service name**: `windows-dynamic-island-backend`
3. **Region**: `asia-east1` (or your preferred region)
4. **Build configuration**: Select **Dockerfile** (`/Dockerfile`).
5. **Authentication**: Select **Allow public access** (`--allow-unauthenticated`) so desktop users can call `/api/ai/status` and `/api/ai/chat` without Google Cloud IAM login.
6. Expand **Container(s), Volumes, Networking, Security**:
   - **Container port**: `3000` (Cloud Run overrides `PORT` dynamically, and `server.ts` reads `process.env.PORT || 3000` and binds `0.0.0.0`).
   - **Variables & Secrets** -> **Secrets** -> **Reference a secret**:
     - Secret: `GEMINI_API_KEY` (version `latest`), Exposed as **Environment variable** named `GEMINI_API_KEY`.
   - **Environment variables** (non-secret optional tuning):
     - `NODE_ENV=production`
     - `GEMINI_MODEL=gemini-3.5-flash-lite`
     - `AI_RATE_LIMIT_PER_MIN=20`
     - `AI_RATE_LIMIT_PER_HOUR=150`
     - `AI_MAX_CONCURRENT_PER_IP=2`
     - `AI_GLOBAL_RATE_LIMIT_PER_MIN=180`
7. Click **Create** / **Deploy**.

### Equivalent CLI Command
```bash
gcloud run deploy windows-dynamic-island-backend \
  --source . \
  --region asia-east1 \
  --port 3000 \
  --allow-unauthenticated \
  --set-env-vars NODE_ENV=production,GEMINI_MODEL=gemini-3.5-flash-lite \
  --set-secrets GEMINI_API_KEY=GEMINI_API_KEY:latest
```

---

## Connecting the Desktop App to a Custom Cloud Run URL

- If Cloud Run creates a new service URL (for example `https://windows-dynamic-island-backend-<hash>-de.a.run.app`), update `DEFAULT_AI_BACKEND_URL` in `island/services/ai_search.py` to that exact `https://...run.app` URL before tagging a GitHub release or building `DynamicIslandPython.exe` (`python build.py`).
- For local testing without modifying code, set `DYNAMIC_ISLAND_BACKEND_URL=http://127.0.0.1:3000`.
