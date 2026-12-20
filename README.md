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

Current status: **Step 3 — backend dependency installation and verification**. Project scaffolding and the Python 3.11 environment were completed in Step 2. No application logic or React app has been created.