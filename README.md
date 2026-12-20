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

Current status: **Step 4 — FastAPI backend foundation**. The backend now has a modular API shell and temporary validated mock chat. No React app, Groq integration, workflow orchestration, knowledge graph, speech model, or database persistence has been implemented.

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
  "response": "यह केवल परीक्षण के लिए एक mock जवाब है। अभी इसमें कोई सरकारी सेवा या छात्रवृत्ति की सलाह शामिल नहीं है।",
  "current_stage": "mock",
  "is_mock": true,
  "timestamp": "2026-12-20T00:00:00Z"
}
```

## Run automated tests

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
```

## Current limitations

- Chat responses are fixed mock text and do not use Groq or make recommendations.
- Language options are planned identifiers; speech recognition and text-to-speech are not wired up.
- Chat sessions are not persisted, and no database is connected.
- No official eligibility decision or live government integration is provided.
