# JanSathi AI

**EY Techathon 7.0 — Problem Statement 1: AI for Every Citizen**

## Project overview

JanSathi AI is a voice-first citizen service assistant designed to guide people through one organizer-selected essential service journey using approved information. It supports Hindi, English, and Hinglish and provides guidance—not official eligibility decisions or live government integration.

## Technology stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide React, Recharts, optional React Flow
- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic, SQLite
- **AI and knowledge:** Groq API, LangGraph, NetworkX, BM25 retrieval, deterministic Python rules
- **Voice:** Faster-Whisper for speech-to-text; browser Speech Synthesis for text-to-speech
- **Testing:** Pytest and an automated evaluation framework

## Backend environment setup

Use Python 3.11. From the repository root in PowerShell, create the local virtual environment if it does not already exist:

```powershell
py -3.11 -m venv backend/.venv
```

Install dependencies into that environment:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

The local `.env` file is ignored by Git. Copy values from `backend/.env.example` when configuring local settings; do not commit credentials. Whisper weights are not included or downloaded by dependency installation.

## Development progress

Current status: **Step 5 — responsive multilingual React frontend**. The FastAPI backend foundation remains in place; the frontend is a local prototype and is not connected to the backend. Groq integration, workflow orchestration, knowledge graph, speech processing, and database persistence remain pending.

## Start the backend

From the repository root in PowerShell:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive Swagger UI: <http://127.0.0.1:8000/docs>

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Application name, version, running status, and documentation path |
| GET | `/health` | Local availability, version, and UTC timestamp; no external checks |
| GET | `/api/v1/languages` | Planned Hindi (`hi`), English (`en`), and Hinglish (`hinglish`) choices |
| POST | `/api/v1/chat` | Validated temporary mock chat; no LLM or service recommendations |

Example chat request:

```json
{
  "message": "मुझे scholarship के बारे में जानना है",
  "language": "hi",
  "session_id": null
}
```

Example response (the generated session ID and timestamp vary):

```json
{
  "success": true,
  "session_id": "d65754c8-254b-4a56-9c3d-89b464695ee8",
  "language": "hi",
  "response": "नमस्ते! मैं जनसाथी हूँ। कृपया बताइए कि मैं आपकी किस प्रकार सहायता कर सकता हूँ?",
  "current_stage": "mock",
  "is_mock": true,
  "timestamp": "2026-12-20T00:00:00Z"
}
```

## Run automated tests

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -v
```

## Current limitations

- Chat responses are fixed greeting mock text and do not use Groq or make recommendations.
- Language options are planned identifiers; speech recognition and text-to-speech are not wired up.
- Chat sessions are not persisted, and no database is connected.
- No official eligibility decision or live government integration is provided.

## Frontend

### Architecture

The React/Vite client is under `frontend/src`. The shared `ChatProvider` is above React Router so conversation messages and the returned session UUID remain in memory while moving between `/`, `/report`, and `/evaluation`. `useChat` exposes conversation actions to the assistant UI, and `services/api.js` centralises Axios configuration, request validation, and safe error normalization. Centralised translations supply the three supported language identifiers (`en`, `hi`, and `hinglish`).

### Install and run

From the repository root in PowerShell:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm run dev -- --host 127.0.0.1
```

`frontend/.env.example` sets `VITE_API_BASE_URL=http://127.0.0.1:8000`. The client also has that safe local fallback if the variable is absent. Local `.env.local` files are ignored by Git; the example is trackable. Never put backend credentials or the Groq key in Vite variables because `VITE_*` values are exposed to the browser.

Start the backend separately from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal from `frontend/` with `npm run dev -- --host 127.0.0.1`. Open <http://127.0.0.1:5173>. The header checks `/health` once on load and offers a manual retry when unavailable. Available language options are read from `/api/v1/languages`; if that request fails, the existing English, Hindi, and Hinglish selector remains available. The health check only indicates backend availability, not AI availability.

### Chat API example

First request (no session yet):

```json
{
  "message": "मुझे scholarship के बारे में जानना है",
  "language": "hi",
  "session_id": null
}
```

The frontend displays the backend response and stores its returned `session_id` in memory. Subsequent requests reuse it:

```json
{
  "message": "What should I do next?",
  "language": "en",
  "session_id": "0512ae7b-da58-4193-89af-5974b77fcebf"
}
```

Response shape (the UUID and UTC timestamp vary):

```json
{
  "success": true,
  "session_id": "0512ae7b-da58-4193-89af-5974b77fcebf",
  "language": "hi",
  "response": "नमस्ते! मैं जनसाथी हूँ। कृपया बताइए कि मैं आपकी किस प्रकार सहायता कर सकता हूँ?",
  "current_stage": "mock",
  "is_mock": true,
  "timestamp": "2026-12-20T12:00:00Z"
}
```

Restarting the conversation aborts an active request, clears in-memory messages and the session UUID, and makes the next request start with `session_id: null`. Changing language affects the next request without changing old message text. This UUID is a client correlation value only; the backend does not persist conversation memory.

Network, timeout, HTTP 422 validation, server, and unexpected errors are converted into concise English, Hindi, or Hinglish messages. A failed citizen message stays visible and can be retried without adding a duplicate citizen message. No raw server payload or stack trace is shown.

Build and lint the frontend from `frontend/`:

```powershell
npm run build
npm run lint
```

### Current frontend functionality and limitations

- Chat now uses the FastAPI `/api/v1/chat` endpoint, but the backend still returns a fixed mock response. The assistant supports Enter-to-send, Shift+Enter for a newline, a 2000-character limit, empty-message validation, request loading, retry, and confirmed restart.
- Messages and the session UUID are held in memory only; they are lost on page reload and are not persisted by the backend.
- The microphone control explains that voice integration is pending; it does not request microphone permission or record audio.
- Readiness and evaluation metrics remain “Not assessed” or “Not evaluated”; the report download remains disabled until report generation exists.
- Groq, speech processing, LangGraph, knowledge graphs, database persistence, and official service information are not integrated. The application makes no service recommendations or eligibility decisions.
