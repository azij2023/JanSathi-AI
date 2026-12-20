# Development Log

## Step 1: Environment inspection

Inspected the Windows x64 development environment, confirmed Python 3.11 is installed, and recorded the available tools and hardware limitations. No software was installed during this step.

## Step 2: Project initialization

Created the backend/frontend/evaluation/docs scaffolding, initialized a local Git repository on `main`, created the isolated Python 3.11 environment, added workspace interpreter settings, `.gitignore`, environment templates, and the initial README.

## Step 3: Backend dependency installation

Installed the requested backend dependencies into `backend/.venv` using Python 3.11. No global Python/Anaconda changes, SQLite installation, PyTorch installation, Whisper model download, application code, or React initialization were performed.

### Technologies installed

FastAPI, Uvicorn with standard extras, Groq, LangGraph, NetworkX, rank-bm25, Pydantic, python-dotenv, Faster-Whisper, python-multipart, NumPy, PyMuPDF, Pytest, and HTTPX. Exact resolved versions are recorded in `backend/requirements.txt`; direct dependencies are listed in `backend/requirements.in`.

### Verification results

- Python 3.11 virtual environment and its pip were confirmed.
- Package imports, `pip check`, and in-memory NetworkX and SQLite checks are part of Step 3 verification.
- No external Groq API calls or Whisper model downloads were performed.

## Step 4: FastAPI backend foundation

### Files created

- `backend/main.py` — application construction, CORS, and sanitized exception handling.
- `backend/config.py` — dotenv loading and application/CORS settings.
- `backend/api/routes.py` — root, health, languages, and temporary mock chat routes.
- `backend/api/schemas.py` — Pydantic request and response contracts.
- `backend/tests/test_api.py` — automated endpoint and validation tests.
- `README.md` — backend run instructions, endpoints, examples, tests, and limitations.

### API architecture

The application entry point includes the API router. Route functions handle HTTP-level behavior, Pydantic schemas validate and shape input/output, and configuration values are kept outside the route module. CORS permits the two configured local Vite origins. Validation errors return 422 without echoing request values; unexpected failures return a generic 500 and log only the exception type.

### Tests and verification

- `python -m pip check` — passed with no broken requirements.
- `python -m pytest -v` — **21 passed**.
- HTTP checks: `/`, `/health`, `/docs`, and `/api/v1/languages` returned HTTP 200; POST chat succeeded for Hindi, English, and Hinglish with the requested greetings and `is_mock: true`.
- Chat validation covers blank/whitespace messages, unsupported language, missing message, invalid UUID, generated/preserved session IDs, max length and exact 2000-character boundary, Unicode input, non-string data, and mock flags.
- Both allowed CORS origins receive the matching allow-origin header; the disallowed test origin does not.
- The first console-only HTTP response print hit Windows CP1252 encoding with Hindi characters. The request itself succeeded; rerunning with JSON Unicode escapes confirmed the response. This was terminal rendering, not API encoding.

### Current limitations and pending stages

The chat endpoint returns fixed greetings only and does not echo or persist messages. There is no Groq/LangGraph integration, official service content, persistent session storage, operational speech processing, React client, or live government connectivity. Step 5 and later development stages remain pending.

## Step 5: Responsive multilingual React frontend

### Files created or modified

- Vite app and Tailwind v4 integration: `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.js`, and `frontend/index.html`.
- Main UI and design system: `frontend/src/App.jsx`, `frontend/src/main.jsx`, and `frontend/src/index.css`.
- Reusable layout, assistant, and journey components under `frontend/src/components/`.
- Assistant, report, and evaluation routes under `frontend/src/pages/`.
- Central translations and non-evaluated mock labels: `frontend/src/i18n/translations.js` and `frontend/src/data/mockData.js`.
- Original JanSathi mark: `frontend/public/jansathi-mark.svg`.
- `README.md` and this development log.

### Architecture and decisions

React Router provides `/`, `/report`, and `/evaluation`. Shared language state and translation strings are centralised in the app and i18n file. The assistant uses local state only: citizen text is not sent to the backend, responses are labelled mock text, and messages stay in the current component session. The microphone button does not request permission. Readiness and evaluation data remain unmeasured, and the report download is disabled. Tailwind CSS v4 is integrated through `@tailwindcss/vite`; custom CSS defines the visual system and responsive layouts.

### Verification

- `npm run build` — passed.
- `npm run lint` (oxlint) — passed with no warnings after cleanup.
- Browser: all three routes loaded; language switching changed labels and kept existing conversation messages; Enter sent, Shift+Enter inserted a newline, blank send was rejected, restart prompted before clearing, and microphone click showed the pending integration notice without requesting access.
- Layout measured at CSS viewport widths 1440, 1366, 768, 390, and 360 pixels — no horizontal document overflow.
- Browser console/page errors during route checks — none observed.
- Backend regression: `python -m pytest -v` — **21 passed**.

### Issues and resolutions

- Initial lint reported an unused journey icon import; removed and reran lint successfully.
- The browser tool uses an 80% zoom context, so responsive checks set the viewport accordingly and verified the resulting CSS layout widths directly.

### Limitations and pending work

No frontend-to-backend connection, real speech recognition/synthesis, Groq, LangGraph, knowledge graph, database, report generation, or actual service assessment is included. Evaluation indicators remain unmeasured. Step 6 and later stages remain pending.
