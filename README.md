# JanSathi AI

**EY Techathon 7.0 — Problem Statement 1: AI for Every Citizen**

## Step 19.10 · Supervised natural Hindi and Hinglish voice

[Owner voice trial](docs/step19-10/manual.md) · [Results](docs/step19-10/README.md) · [Local startup and tests](docs/step19-10/reproduce.md) · [Safety and cost](docs/step19-10/ledger.md)

The ordinary site stays local. The private pilot supports an operator's own fictional wording with explicit one-time review, restricted vocabulary and local speech recognition. On five cached clips, the revised route produced Devanagari instead of Arabic script. Voice-only completion remains 0/1. Two of four live typed developer inputs reached confirmed reports. The real microphone trial is pending. Use the Step 19.10 launcher for this milestone.

## Step 19.9.3 · Supervised synthetic pilot

The ordinary site stays local. [Manual Chrome pilot](docs/step19-9-3/manual.md) · [Trial evidence and limits](docs/step19-9-3/README.md). Three developer paragraphs produced 24/24 raw profile values with local numeric assistance. Only the Hindi proposal passed the complete evidence checks. One owner call remained at handoff. Use fictional text only.

## Step 19.9.2 · Multilingual citizen review

**Supervised testing. Local processing by default.** The original site can use a separately authorized Groq experiment for reviewed synthetic text. It checks proposed facts against message evidence and asks for confirmation before changing the report. The six controlled profiles passed offline. An owner-authorized Free-plan run confirmed all eight facts and missing proof on the original synthetic Hinglish case after two rejected attempts. The income correction required local confirmation. Broader live accuracy remains unknown. A configured key alone cannot activate the experiment.

[Results and limitations](docs/step19-9-2/README.md) · [Safe setup and opt-in](docs/step19-9-2/reproduce.md) · [Architecture](docs/step19-9-2/architecture.md)

## Step 19.9.1 · Spoken family income

When the public site hears an unclear income word, it can ask the citizen to confirm an amount, owner and period together. An interrupted profile can retain school results, education support and a separate proof question. The five synthetic utterances still need follow-up answers. **Supervised testing only.** [Evidence, remaining failures and reproduction](docs/step19-9-1/README.md).

## Step 19.9 · Unclear certificate names

[Evidence, failure ledger and reproduction](docs/step19-9/README.md). The public site asks before recording a possible missing income certificate. An identity-only answer still requires an explicit status. The same-author paired text matrix passed 66/66. A synthetic voice journey remained incomplete, while one keyboard confirmation resolved unclear hi05 after typed setup. Continue supervised testing.

## Step 19.8.2 · Hypothetical scores and interruptions

[Evidence and reproduction guide](docs/step19-8-2/README.md). The public assistant now keeps hypothetical scores out of a recorded result and can record a missing certificate while waiting for score ownership. The same-author matrix passed 40/40 conversations. Earlier frozen journeys remain 36/51. Continue supervised testing.

## Step 19.8.1 · Supervised testing

[Student record corrections and interrupted journeys](docs/step19-8-1/README.md) covers owner clarification, Hindi referrals and deferred questions. The original scorer reached 36/51 complete journeys. The separate same-author follow-ups passed 24/24. The evaluation dashboard retains the earlier Step 19.8 baseline.

## Project overview

JanSathi AI is a voice-first citizen service assistant designed to guide people through one organizer-selected essential service journey using approved information. It supports Hindi, English, and Hinglish and provides guidance—not official eligibility decisions or live government integration.

## Citizen scholarship case file

[Step 19.7F.2 walkthrough and test evidence](docs/step19-7f2/README.md) covers the [citizen site](http://127.0.0.1:5173/) and [report](http://127.0.0.1:5173/report). Public mode compares a self-reported profile with one historical SVMCM fresh route. The 2025–26 student closing date could not be reconfirmed. Current applications and institution dates remain unverified. [Source review](docs/OFFICIAL_KNOWLEDGE_SOURCES.md) · [Mode and storage rules](docs/OPERATING_MODES.md)

## Interactive demonstration

[Step 19.3 setup, examples and screenshots](docs/INTERACTIVE_DEMO.md) cover the local [interactive demo](http://127.0.0.1:5173/demo). Start an empty conversation with **Try interactive demo**, use synthetic details, answer one question at a time and open the live readiness report to inspect citations or print a fictional PDF. The two student pathways require development mode, loopback access and `DEMO_JOURNEY_ENABLED=true`. The flag defaults to false. Demo turns use a separate temporary session with no provider or database access. Public chat still requires approved knowledge.

The [21 synthetic journeys](evaluation/step19_3_results.json) matched 15 original expectations across 112 turns. Six mismatches concern the confirmation list and partial readiness. See the [benchmark notes](docs/INTERACTIVE_DEMO.md#verification) for the original failures and follow-up checks.

## Multilingual understanding

[Step 19.2](docs/SEMANTIC_UNDERSTANDING.md) separates exam results from goals, attendance and aid percentages. It tracks current studies, prior exams and income scope across English, Hindi and Hinglish. Short answers apply to the pending question. Public chat continues to withhold service guidance when approved knowledge is unavailable.

The [offline evaluator](evaluation/run_step19_2_evaluation.py) reproduced six known regressions and matched 85/90 new synthetic cases, including 27/30 frozen cases. Five answers asked an extra question about the exam. The [results](evaluation/step19_2_results.json) include all mismatches and timings.

## Technology stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide React, Recharts, React Flow (development dashboard)
- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic, SQLite
- **AI and knowledge:** Groq API, LangGraph, NetworkX, BM25 retrieval, deterministic Python rules
- **Voice:** local Faster-Whisper and optional IndicConformer for speech-to-text, browser Speech Synthesis for text-to-speech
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

Store an existing Groq credential only in the backend environment. Never put it in frontend code or a VITE variable. See the [synthetic experiment instructions](docs/step19-9-2/reproduce.md) for all required gates.

## Development progress

**Step 19.7C** adds [contextual extraction and reviewed speech](docs/CONTEXTUAL_INTELLIGENCE.md). In the [fictional demo](http://127.0.0.1:5173/demo), review or append recordings, then confirm income and exam marks separately. The contextual replay matched 169/180 cases including 34/45 held out. View the [local dashboard](http://127.0.0.1:5173/evaluation) for before, first-run and revised measurements.

**Step 19.7B** compares [seven local decoders](docs/INDIAN_SPEECH_BENCHMARK.md) on matched Hindi and Hinglish recordings. Multilingual IndicConformer 600M RNN-T reached 96.63% Hindi and 88.89% Hinglish critical-field F1 on labeled synthetic prompts. In the [speech lab](http://127.0.0.1:5173/speech-test), select Hindi recognition and **All 7 Hindi decoders**. With approved snapshots installed and both development flags enabled, Hindi and Hinglish microphone choices use the 600M Hindi head. English and automatic recognition retain Whisper. Check income periods, documents and corrections before sending.

**Step 19.7A** adds [Indian currency normalization](docs/CURRENCY_NORMALIZATION.md). Income accepts grouped rupee figures and spoken amounts. Conflicting currency markers need confirmation. The local speech test shows the original and normalized transcript alongside the income interpretation.

**Step 19.6 adds a [guided local speech test](http://127.0.0.1:5173/speech-test)** and a speech comparison in [Benchmark Analytics](http://127.0.0.1:5173/evaluation). Set `SPEECH_TEST_ENABLED=true` in a development process to enable the local test. Read Roman Hindi, record or choose authorized audio, then compare Base and Small sequentially. The lab is optional and separate from citizen chat. Base remains the default. With Small cached, set `WHISPER_SMALL_HINDI_RETRY=true` in development to offer a manual second pass on the same clip. See [speech measurements, sources, limitations and setup](docs/SPEECH_BENCHMARK.md).

**Step 19.5 adds spoken-number understanding and a transcript display choice.** Select **Roman Hindi** for readable Hindi in Latin letters or **Both** to compare it with the original. Review the editable text before sending. You can correct an earlier figure during another question. The demo asks for confirmation and rebuilds the report. See [speech reliability, Edge screenshots and offline tests](docs/SPEECH_RELIABILITY.md).

**Step 19.4 separates microphone, interface and reply languages.** For Hindi speech, choose **Hindi · हिन्दी** under **Microphone language** on [the assistant](http://127.0.0.1:5173/) or [the demo](http://127.0.0.1:5173/demo). See [speech recognition](#speech-recognition) for the microphone check. Faster-Whisper Base on CPU INT8 puts transcription in an editable draft. Browser speech synthesis uses installed voices. No organizer-approved information pack is connected. Only the explicitly enabled demonstration can use fictional pathways in conversation.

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
| GET | `/api/v1/languages` | Hindi (`hi`), English (`en`), and Hinglish (`hinglish`) choices and language metadata |
| POST | `/api/v1/chat` | Local conversation or separately authorized synthetic interpretation, with per-turn attribution |
| GET | `/api/v1/citizen-intelligence` | Synthetic experiment availability and, when enabled, model and remaining attempt allowance |
| POST | `/api/v1/transcribe` | Locally transcribes a short uploaded recording using Faster-Whisper; does not call Groq |

Example chat request:

```json
{
  "message": "मुझे scholarship के बारे में जानना है",
  "language": "hi",
  "session_id": null
}
```

Illustrative deterministic response when no Groq key is configured (the session ID and timestamp vary):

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

- Earlier versions used a classifier for ambiguous intent. The current public experiment uses a separate strict claim contract and local response rendering.
- Local speech uses Whisper Base or Small on CPU INT8 and optional development IndicConformer on CPU FP32. Real-world Hindi/Hinglish accuracy, real microphones, background noise, accents, and browser/codec combinations need further testing. Text-to-speech uses browser/device voices, whose language coverage, pronunciation, availability, and local-versus-remote behavior vary by platform.
- Temporary conversations expire after inactivity (default 30 minutes). Explicitly saved progress uses SQLite with a fixed seven-day default lifetime.
- No official eligibility decision or live government integration is provided. Live inference has not been validated against a real Groq request in this development step.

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

`frontend/.env.example` sets `VITE_API_BASE_URL=http://127.0.0.1:8000` and a separate 90-second transcription request timeout. The client also has that safe local fallback if the variable is absent. Local `.env.local` files are ignored by Git; the example is trackable. Never put backend credentials or the Groq key in Vite variables because `VITE_*` values are exposed to the browser.

Start the backend separately from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal from `frontend/` with `npm run dev -- --host 127.0.0.1`. Open <http://127.0.0.1:5173>. The header checks `/health` once on load and offers a manual retry when unavailable. Available language options are read from `/api/v1/languages`; if that request fails, the existing English, Hindi, and Hinglish selector remains available. The health check only indicates backend availability, not AI availability.

### Chat API example

First request (no session yet):

```json
{
  "message": "मेरे परिवार की सालाना आय डेढ़ लाख रुपये है।",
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
  "response": "मैंने समझा कि परिवार की आय डेढ़ लाख प्रति वर्ष है। क्या यह सही है?",
  "current_stage": "deterministic",
  "is_mock": true,
  "timestamp": "2026-12-20T12:00:00Z"
}
```

Restarting the conversation aborts an active request, clears in-memory messages and the session UUID, and makes the next request start with `session_id: null`. Changing language affects the next request without changing old message text. Restart clears temporary progress or detaches a saved application. The browser owner cookie remains available for returning to saved applications.

Network, timeout, HTTP 422 validation, server, and unexpected errors are converted into concise English, Hindi, or Hinglish messages. A failed citizen message stays visible and can be retried without adding a duplicate citizen message. No raw server payload or stack trace is shown.

Build and lint the frontend from `frontend/`:

```powershell
npm run build
npm run lint
```

### Current frontend functionality and limitations

- Chat uses the FastAPI `/api/v1/chat` endpoint. Processing labels describe the latest individual response. The assistant supports Enter-to-send, Shift+Enter for a newline, a 2000-character limit, validation, loading, retry and confirmed restart.
- Chat messages stay in memory. Saved applications can be resumed from structured progress using the same authorized browser profile.
- The microphone asks for permission only after a click, records up to 30 seconds, and sends the audio to local Faster-Whisper. The returned transcript is editable and is not sent to chat automatically. Existing typed drafts are not overwritten without an explicit choice.
- Assistant responses can be replayed with the speaker button. Automatic speech is off until the citizen enables it. Voice controls include pause, resume, stop, speed, volume, and voice selection; playback stops when recording begins, the conversation restarts, the language changes, or the citizen navigates away.
- Audio uploads are limited to 5 MB and 30 decoded seconds. Supported inputs depend on the installed PyAV/FFmpeg decoders; the browser selects an available MediaRecorder format.
- Audio is not saved into project storage or conversation history. FastAPI's multipart upload object is closed after handling; in-memory chat and draft data remain ephemeral. A server process downloads the selected model on first initialization if it is not already in the Hugging Face cache.
- The readiness report shows a private preparation summary. Approved service assessments remain unavailable. The evaluation dashboard requires an explicit local development flag.
- Continuous listening and approved official service information remain unavailable. The application makes no service recommendations or eligibility decisions.

### Speech recognition

The interface, microphone, transcript display and assistant reply settings are independent. **Transcript display** defaults to Original. Both shows the original above the Roman draft. An edited draft takes precedence over later display changes. The header changes the interface. **Microphone language** starts on Automatic and locks for the current recording. **Assistant replies** follows the interface by default, with explicit English, Hindi and Hinglish choices. Preferences stay in React memory across route changes and reset on a page reload.

| Microphone choice in either assistant | Multipart `language` and FastAPI value | Faster-Whisper language | Language detection |
| --- | --- | --- | --- |
| Hindi | `hi` | `hi` | Off |
| English | `en` | `en` | Off |
| Automatic | `auto` | `None` | On |
| Hinglish (development selector or API) | `hinglish` | `None` | On for Whisper |

With `APP_ENV=development`, `INDIC_SPEECH_ENABLED=true` and `INDIAN_SPEECH_ROUTING=true`, the first Hindi and Hinglish requests use the [installed IndicConformer Hindi head](docs/INDIAN_SPEECH_BENCHMARK.md). Both report effective language `hi` and no detection probability. An explicit retry uses the configured Whisper Hindi path. An unavailable snapshot or memory guard can trigger a reported fallback. Review the text before sending.

Whisper routes use `task="transcribe"`, beam size 5, voice activity filtering and no previous-window text conditioning. The local service uses multilingual Base on CPU INT8, four threads by default and one concurrent inference slot. The browser requests echo cancellation, noise suppression, automatic gain and mono capture as preferences, with a 96 kbps target for supported formats. PyAV decodes and resamples to 16 kHz mono. The upload limits remain 5 MB and 30 decoded seconds.

Choose `WHISPER_MODEL=base` or `WHISPER_MODEL=small` before server startup. The existing single-worker default and four CPU threads limit concurrent work. `WHISPER_FALLBACK_BASE=true` allows a cached Base fallback on Small initialization failure. Diagnostics identify the effective model. The lab compares only the requested cached sizes. For Hindi, review the script and figures and use the manual retry if necessary.

#### Physical microphone check

1. Use the [local development setup](docs/INTERACTIVE_DEMO.md#local-startup) with cached models. Keep the header in English. Choose **Hindi · हिन्दी** for the microphone and **Follow interface** for replies.
2. Click the microphone, grant permission, speak a short fictional sentence and stop. Try “मेरा बेटा ग्यारहवीं कक्षा में पढ़ता है। मेरे परिवार की सालाना आय डेढ़ लाख रुपये है।”
3. Before sending, open **Speech diagnostics** below the microphone in local Vite development. Check that selected, requested and effective languages are all `hi`, the task is `transcribe`, and the script is Devanagari or a reasonable mixture for your words. A dash under auto-detection is expected for forced languages. Changing the header or reply language leaves the microphone setting intact.
4. Check names, classes and amounts yourself. If needed, use **Retry this recording in Hindi** once, then compare the new text with the editable draft. Choose which to keep. A retry uses forced Hindi, zero temperature and a repeated six-token sequence limit. A retry can still be wrong. Re-record or type corrections before pressing Send.
5. Repeat in Automatic mode to see the detected language. Automatic recognition may choose Urdu. An explicit English decoder may produce English-sounding words from Hindi speech. No automatic conversion of misheard words into facts is performed.

The browser sends `audio` and `language` to `POST /api/v1/transcribe`. Only an explicit retry adds `retry_hindi=true` with `language=hi`. The UI temporarily retains the last nonempty Automatic or English clip, or a flagged Hindi clip, in memory for up to 60 seconds. Retry, clearing, sending, cancellation, a new recording and unmounting release the retry reference. No recording or transcript goes into diagnostic logs. Existing drafts require explicit replacement. The development panel shows metadata for the last completed decode. The selected language refers to recording start, while the request and decoder fields reflect any retry.

Review flags cover unexpected scripts, repetition, empty speech, uncertain automatic detection and weak decoder signals. They can miss errors or flag valid code-switching. The service preserves the model text for editing. Forced requests return null for `detected_language` and `language_probability` because Whisper did not run independent detection. Automatic language probability measures language identification only.

Example from real Base INT8 inference on a 7.208-second synthetic English Windows voice sample, with timing specific to this machine.

```json
{
  "success": true,
  "transcript": "My son is in class 11. Our annual family income is 150,000 rupees.",
  "requested_language": "en",
  "effective_language": "en",
  "detected_language": null,
  "language_probability": null,
  "task": "transcribe",
  "model": "base",
  "audio_duration_seconds": 7.208,
  "processing_time_ms": 800,
  "speech_detected": true,
  "output_script": "Latin",
  "review_reasons": [],
  "hindi_retry": false
}
```

With both servers running offline and Groq disabled, use `python evaluation/verify_step19_4_browser.py` to exercise both pages with a simulated device and stubbed transcriptions. Use `python evaluation/verify_step19_4_inference.py` to send local synthetic English speech through Chrome MediaRecorder and the real FastAPI model. Both checks need Playwright and Chrome. The second also requires Windows System.Speech and Microsoft David Desktop. Neither test establishes physical Hindi microphone accuracy.

### Speech synthesis

Text-to-speech uses the browser Web Speech API (`speechSynthesis` and `SpeechSynthesisUtterance`); no TTS server or paid service is added. The app reads the browser's voice list and refreshes it when the browser raises `voiceschanged`, since some browsers initially return an empty list. English prefers a local `en-IN` voice; Hindi requires a Hindi-compatible voice; Hinglish uses script and common Romanized-Hindi cues to choose Hindi or Indian English. Hinglish is not sent as a synthetic locale code.

Local voices are preferred. A remote voice is blocked until **Allow remote voices for this session** is explicitly enabled in Voice settings because remote providers may receive the response text. This consent and all playback preferences stay in memory and are not saved. If no suitable voice is present, the response remains readable and the UI explains the limitation rather than silently using an incompatible voice.

Automatic playback is off by default. Enable **Speak new assistant replies automatically** after opening the assistant. The speaker control beside each assistant message manually replays that one response. Playback controls provide pause, resume, stop, speed (0.75x, 0.9x, 1.0x, 1.1x, 1.25x), volume, and voice selection. A microphone click cancels speech before recording; recording and transcription states suppress automatic playback. Restart and language changes cancel active or pending speech, while navigating away stops playback and returning does not replay history.

Only the spoken copy is formatted: Markdown decoration and URLs are simplified, currency and percentages use English/Hindi words where supported, and negative statements and disclaimers remain. The visible message is unchanged. Conversion is deliberately conservative; unusual amounts, acronyms, code-switching, and pronunciation still depend on the browser voice.

To manually test playback, open the assistant on a device/browser that lists a compatible voice, enable automatic responses or use an assistant message's speaker button, then test pause/resume/stop and voice settings. To test Hindi, confirm a `hi`/`hi-IN` voice appears in Voice settings. If only a remote Hindi voice is listed, enable the explicit remote-voice option before replaying. Actual audible quality must be checked by a person; deterministic browser automation verifies calls and selected voice metadata, not sound quality. The shared Chromium browser loaded three local `en-US` Microsoft voices asynchronously and had no Hindi voice.

### Step 8 verification

- Installed Faster-Whisper: 1.2.1; CTranslate2: 4.9.4; PyAV: 18.1.1.
- Multilingual Base model: downloaded and loaded successfully on CPU INT8. Initial load including download took about 78.2 seconds; a later warm local initialization took about 1.14 seconds.
- A synthetic English speech clip was transcribed by the service and through the live local HTTP endpoint. Browser automation used a mocked microphone stream to validate permission messaging, recording controls, draft insertion/replacement, cancellation, restart-stale-response protection, language switching, and mobile layout. The browser also sent synthetic silent WAV through real CORS/API handling and received the localized no-speech result.
- Full backend tests, dependency check, frontend build, and lint results are recorded in `docs/DEVELOPMENT_LOG.md`.

### Step 9 verification

- `npm test` — 9 speech formatter and voice-selection tests passed.
- `npm run build` and `npm run lint` — passed.
- Mocked browser checks covered delayed voices, automatic playback once, manual replay, pause/resume/stop, language switching, local Hindi priority, remote-consent blocking and opt-in, Hinglish locale selection, microphone interruption with fake media, restart cleanup, navigation cleanup, and no historical replay on return. No physical microphone was opened and all chat/API traffic in that run was intercepted; no live Groq request was made.
- Actual shared-browser enumeration first returned an empty list, then loaded three local English voices (Microsoft David, Mark, and Zira; `en-US`); no Hindi voice was available. No audible or human pronunciation-quality claim is made.

## Step 7: Structured multilingual Groq integration (historical baseline; revised in Step 7.3)

### Files created or modified

- `backend/intelligence/schemas.py` — strict Pydantic response contract and Groq JSON-schema adapter.
- `backend/intelligence/prompts.py` — centralized multilingual safety prompt; citizen input is serialized as untrusted JSON data.
- `backend/intelligence/normalization.py` — deterministic parsing of explicitly stated Indian numeric/income expressions without inferring period or owner.
- `backend/intelligence/extraction.py` — deterministic official-approval boundary and explicit-fact normalization.
- `backend/intelligence/llm.py` — asynchronous Groq client, strict structured inference, timeout/retry policy, sanitized provider errors, latency and token metadata logging.
- `backend/config.py`, `backend/api/routes.py`, `backend/api/schemas.py`, and `backend/main.py` — model/timeout/token configuration, asynchronous chat route, unchanged public response fields, safe error mapping, and client cleanup.
- `backend/.env.example` — safe model and inference setting placeholders; no credential value.
- `backend/tests/test_api.py` and `backend/tests/test_llm.py` — quota-free endpoint, schema, normalization, prompt-safety, provider-error, retry, and route tests using mocked Groq responses.
- `frontend/src/services/api.js`, `frontend/src/components/assistant/ConversationHistory.jsx`, and `frontend/src/i18n/translations.js` — accept the unchanged response contract for mock or live replies and label their source in the UI.
- `README.md` and `docs/DEVELOPMENT_LOG.md` — current setup, behavior, verification, and limitations.

### Architecture and safety decisions

The original route applied a deterministic rule for approval requests and otherwise used `AsyncGroq` with `openai/gpt-oss-20b`, a 20-second timeout, one retry only for transient connection/server errors, and a 700-token output cap. Step 7.3 replaces the broad provider response contract with a compact intent-only schema and a deterministic extraction/response pipeline; see the final Step 7.3 section below.

Without a configured backend key, existing mock mode remains available and `is_mock` is true. A successfully validated provider response uses `is_mock: false`; a deterministic approval-boundary response remains marked mock because it is generated locally. The prompt prohibits unsupported scheme, deadline, fee, document, eligibility, and source claims. Numeric normalization preserves explicit amount, period, owner, and approximation and does not fill unknown context. This is a prototype safeguard, not a guarantee that generative output is factually correct.

### Verification

- Project-local Python 3.11 virtual environment and installed Groq SDK were used; no global Python was used or modified.
- `python -m pytest -q --tb=short` — **67 passed** (mocked provider only; no quota-consuming inference in the normal test suite).
- Groq schema tests confirm all schema fields are required, nullable facts use nullable schema types, and unknown properties are disallowed.
- Deterministic tests cover Hindi/English/Hinglish extraction examples, Indian number normalization, missing/ambiguous facts, prompt injection text treated as untrusted data, transient retry, malformed output, timeout, authentication, rate limits, invalid model requests, and the unchanged public response contract.
- Frontend response validation accepts both `is_mock: true` and `false` while still validating all response fields; response-source labels are localized in all three UI languages.
- No live Groq API request was made. The local key is configured, but the account's billing/rate-limit tier was not established; skipping a live request preserves the zero-paid-budget constraint.

### Limitations and pending work

No organizer-approved service content is connected. Therefore the model is intentionally prevented from presenting specific government scheme facts, documents, deadlines, fees, or eligibility results. The structured extraction is provisional and has not been measured on a representative dataset. No LangGraph, knowledge graph, BM25/RAG, database persistence, speech recognition/synthesis, or government integration was added. The UI displays only the conversational response and does not expose extracted facts as assessed citizen data. Live provider behavior and account-specific availability remain unverified.

## Step 7.3: Hybrid multilingual extraction and evidence-based merging

### Architecture

The chat pipeline preserves the original message, extracts explicit values with reusable rules, assigns each field deterministic or LLM provenance with its supporting expression, and detects multiple incompatible values before response generation. Explicit facts and safety rules take precedence. Only an unresolved intent can call Groq with the configured model and a strict intent-only schema; no extra call is made for entities or response prose. The pre-existing bounded transient-failure retry policy remains in place. A provider failure leaves local facts intact and uses a truthful deterministic fallback; the API does not present it as a live AI result. Responses come from multilingual templates rather than provider-generated prose, and corrected amounts are acknowledged without repeating the superseded value.

The comprehensive internal Pydantic contract remains separate from the provider schema. The measured UTF-8 compact schema size changed from **2,641 bytes (20 root properties)** to **436 bytes (1 root property)**, an **83.49% reduction**. Strict JSON Schema mode remains enabled. This offline size/shape change does not prove that the prior provider HTTP 400 is fixed.

### Offline extraction evaluation

Run the deterministic, no-network evaluation from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe evaluation\run_extraction_evaluation.py
```

The checked-in synthetic dataset contains 60 development examples and 12 held-out examples. It measures deterministic rules only—not Groq or mocked model performance.

| Metric | Development | Held out |
|---|---:|---:|
| Intent rule accuracy | 60/60 (100%) | 9/12 (75%) |
| Entity field precision | 107/107 (100%) | 24/24 (100%) |
| Entity field recall | 107/107 (100%) | 24/30 (80%) |
| Numeric extraction accuracy | 25/25 (100%) | 5/6 (83.33%) |
| Correction handling | 6/6 (100%) | 0/1 (0%) |
| Ambiguity handling | 4/4 (100%) | 1/1 (100%) |
| Unsupported positive claims in template responses | 0 | 0 |

The perfect development-set scores are not independent evidence. Held-out misses include a document-state change phrased as “no longer have,” a correction whose numbers precede the income context, and a request to guarantee approval classified under the authority boundary. These held-out cases were not used to change the rules. Language identification is retained in each case output but is not scored because this dataset does not carry independent gold language labels.

### Current limitations

- The evaluation is small, synthetic, and offline; it does not establish real-world accuracy.
- Four of five forced Step 7.4 provider checks returned HTTP 400 `json_validate_failed`, including both previously failing Hinglish education/marks inputs. The compact schema did not eliminate this behavior in this sample.
- Romanized spellings, corrections whose numbers precede income context, and some document-state revisions need broader evaluation and additional rule coverage.
- No approved service information is connected. The assistant cannot recommend schemes, determine eligibility, identify official required documents, or make decisions.
- Step 7 preceded speech, orchestration, knowledge retrieval and opt-in progress storage. See the later implementation sections below.

## Step 7.4: Controlled live verification

The benchmark used synthetic input only, the configured `openai/gpt-oss-20b` model, strict one-property schema, and no SDK or application retries. A request counter observed **6 outbound calls**: five forced direct provider classifications and one call through normal hybrid routing. The authorization ceiling was ten.

| Direct provider metric | Result |
|---|---:|
| Valid structured output | 1/5 (20%) |
| HTTP 400 | 4/5 (80%) |
| Intent accuracy among valid outputs | 1/1 (100%; conditional, very small sample) |
| Mean latency for valid inference | 536 ms (n=1) |
| Usage metadata available | 1/5 calls; 511 tokens total |

Normal hybrid processing invoked Groq for **1/5 (20%)** requests and resolved **4/5 (80%)** locally. End-to-end intent accuracy was **2/5 (40%)**; field precision **3/5 (60%)**, recall **3/9 (33.33%)**, and F1 **42.86%**. Numeric extraction was **1/1** for expected numeric fields in this five-case sample. The response scan detected **0 unsupported positive claims**. Mean end-to-end latency, including local cases, was **106.4 ms**. The sole successful hybrid provider call used **515 tokens**; four local cases used no provider tokens.

Step 7.2 reported 3/5 successful full-application structured responses and 1,092 ms mean successful inference latency with the previous 20-property, 2,641-byte schema. Step 7.4’s forced direct test used a different five-input set and isolated intent-only classification; it achieved 1/5 with the 436-byte schema. These are not like-for-like accuracy estimates, so no causal improvement or regression is attributed to schema size. The repeated `json_validate_failed` responses show that the earlier issue remains.

The detailed sanitized results, including per-case extraction, responses, latencies, token metadata and safe provider diagnostics, are in [evaluation/step7_4_live_results.json](./evaluation/step7_4_live_results.json). Given the provider errors and hybrid intent/entity misses, **speech integration is not recommended yet**; resolve provider reliability and improve offline intent/document/correction coverage first.

## Step 7.5: Reliability update

Groq completion settings are configurable in `backend/.env`: `GROQ_MAX_COMPLETION_TOKENS` defaults to `1024` and `GROQ_REASONING_EFFORT` defaults to `low` for GPT-OSS. The previous application code capped completions at 128 tokens even when configuration requested more. Four controlled calls using the existing strict 436-byte schema all returned valid JSON (0/4 HTTP 400); the original failing Hinglish request used 163 completion tokens in one successful run. This supports—but does not prove—the token-budget hypothesis.

Rules now route only explicit, high-precision intents locally; extracting an entity alone is not enough. Document status is tracked separately as available, missing, expired, pending, or unknown. Contextual corrections preserve previous/current values and ownership/period where stated. A single internal response decision produces both the reply and clarification metadata. These changes do not connect approved service information or make eligibility decisions.

The predeclared, manually authored synthetic offline set contains 36 additional examples. Deterministic intent accuracy was 32/36 (88.89%); entity precision 64/75 (85.33%), recall 64/70 (91.43%), F1 88.28%; numeric extraction 9/9; correction accuracy 6/6; document-state accuracy 17/18; clarification metadata consistency 36/36; unsupported positive claims detected 0. These small synthetic metrics are not representative production accuracy. The detailed per-case report and live checks are in [evaluation/step7_5_reliability_results.json](./evaluation/step7_5_reliability_results.json); the predeclared cases are in [evaluation/step7_5_fresh_cases.json](./evaluation/step7_5_fresh_cases.json).

The three Step 7.4 failures repeated in this step (original Hinglish, English, Hindi) succeeded at 1,024 tokens. The separate second Hinglish failure was not retested. Speech integration is still **not recommended** until the remaining semantic and document-state misses are addressed and evaluated on independently collected, consented, representative data.

Verification: **112 backend tests passed**, `pip check` is clean, and frontend build and lint passed. Regression tests use mocked provider responses; the fresh offline evaluator made no network calls.

## Step 10: Validated knowledge base foundation

The knowledge package uses strict Pydantic records, cross-reference validation, source/page evidence, and cached dictionary indexes. Its two configured modes are `demo` and `approved`. Demo mode loads only the bundled synthetic pack; approved mode requires a complete local directory selected with `KNOWLEDGE_PACK_PATH` and never silently falls back to demo. Only the isolated demo chat can use the bundled pack.

The fictional pack includes two related student-support pathways for software testing only. Every manifest/source is marked fictional and `demo_only`; it is not official policy or eligibility information. PDF text extraction is page-level with metadata and OCR-candidate flags, but no OCR or policy inference is performed and extracted sources stay unapproved.

Configure in `backend/.env` (the real file remains ignored):

```dotenv
KNOWLEDGE_MODE=demo
KNOWLEDGE_PACK_PATH=
```

See [docs/KNOWLEDGE_ARCHITECTURE.md](./docs/KNOWLEDGE_ARCHITECTURE.md) for record relationships, validation, private pack replacement guidance, and future NetworkX/RAG integration boundaries. The fictional dataset is under `backend/knowledge/demo/`; confidential or organizer-approved source files must remain in a private local directory.

## Step 11: Offline knowledge graph

See [knowledge graph documentation](docs/KNOWLEDGE_GRAPH.md) for typed relationships, bounded traversal and evidence tracing. Run `python -m evaluation.run_step11_graph_demo` in demo mode. The interactive demo traces evidence through the fictional graph. Policy evaluation runs separately.

## Step 12: Offline hybrid retrieval

See [hybrid retrieval](docs/HYBRID_RETRIEVAL.md) for CPU-only E5 provisioning, evidence checks and evaluation. Run `python -m evaluation.run_step12_retrieval_benchmark` in demo mode. The internal retriever combines BM25, optional local E5 and graph paths with reciprocal rank fusion. The interactive demo uses retrieved sources to identify candidate pathways.

## Step 13: Stateful LangGraph workflow

[Workflow architecture, session privacy and measurements](docs/LANGGRAPH_WORKFLOW.md). Normal chat supports contextual replies and corrections but cannot use fictional service guidance. Keep the owner cookie or frontend session binding when reusing a UUID. Restart calls POST /api/v1/chat/reset. Run `python -m evaluation.run_step13_workflow_demo` for the isolated fictional evaluation only.

## Step 14: Provisional requirement assessments

[Policy evaluation](docs/POLICY_EVALUATION.md) explains exact comparisons, three-valued conditions, evidence checks and workflow integration. Run `python -m evaluation.run_step14_policy_demo` and `python -m evaluation.run_step14_evaluation` for the isolated synthetic examples. No official decisions or fictional guidance in public chat.

## Step 15 — Personalized document checklists

[Document intelligence and readiness](docs/DOCUMENT_INTELLIGENCE.md) explains the four separate indicators, evidence, corrections and provisional counts. Run `python -m evaluation.run_step15_document_demo` for 20 fictional examples and `python -m evaluation.run_step15_evaluation` for 48 labelled offline cases.

For the separate local preview, run `npm run dev -- --host 127.0.0.1` in `frontend` and append `?documents=fictional` to the printed URL. It displays fixed backend-generated synthetic examples. Normal chat has no fictional assessment. All document statuses are self-reported. Organizer-approved information remains unavailable.

## Step 16 — Save and resume application progress

Conversations start in temporary mode. **Save progress** asks before storing structured details on the local server. **Saved applications** lets the same authorized browser profile resume or delete them. Starting a new conversation leaves saved applications intact. The default expiry is seven days from the first save. Avoid saving on a shared browser. Anyone with access to that profile may see saved information.

From the project root in PowerShell, initialize and run the local backend with the existing virtual environment.

```powershell
$py = ".\backend\.venv\Scripts\python.exe"
& $py -m backend.database.migrations
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal, start Vite with `npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort`. The [database guide](docs/DATABASE_ARCHITECTURE.md) covers ownership, schema, consent, expiry, migrations, configuration and exact test commands. Run `python -m evaluation.run_step16_persistence_demo` and `python -m evaluation.run_step16_evaluation` with the backend environment active for isolated synthetic exercises. They do not use the application database.

## Step 17 — Multilingual service-readiness case files

Open **Readiness report** after a conversation or resume a saved application. Use the language selector, refresh, read the short summary aloud or open **Print / Save as PDF**. Temporary reports require no storage consent. No PDF is automatically saved. Organizer-approved service information remains unavailable, so normal reports show self-reported details and leave service assessments unscored.

For the separate fictional demonstration, run `npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort` from the repository root. Open [the local fictional report](http://127.0.0.1:5173/?report=fictional), choose a sample, then select **Print / Save as PDF** and choose Save as PDF with A4 portrait in Chrome. This preview uses sanitized examples and needs no backend.

See the [case file guide](docs/CASE_FILE_GENERATION.md) for API ownership, multilingual templates, PDF checks, the 20-scenario demonstration and [40 synthetic results](evaluation/step17_report_results.json). No application is submitted, no document is authenticated and no eligibility decision is made.

## Step 17.1 — Interactive PDF reports

[Browse all nine fictional PDFs](artifacts/sample_reports/) or open the [English](artifacts/sample_reports/01_English_Report.pdf), [Hindi](artifacts/sample_reports/02_Hindi_Report.pdf), [Hinglish](artifacts/sample_reports/03_Hinglish_Report.pdf) and [extended](artifacts/sample_reports/09_Long_Report.pdf) reports. Open a PDF in a viewer with a bookmarks panel to navigate its sections. Select a numbered citation to read the original source. The footer links return to the overview, checklist and action plan.

The React report builds the summary and numbered steps from the current case file. Readiness bars use the percentages supplied by the backend. A dashed track indicates an unavailable or unresolved percentage. A reported missing proof may still have an accepted alternative or exemption. The extended example includes a source index on page four. Normal report access still requires the owning browser and never loads these examples.

To regenerate the samples, run the following from the repository root with the frontend dependencies installed, Chrome and Python Playwright available, and the backend virtual environment set up.

```powershell
python -m evaluation.verify_step17_print
& .\backend\.venv\Scripts\python.exe -m evaluation.sample_reports
```

The generator starts a temporary loopback Vite server on port 5189, prints the development preview, validates all nine PDFs and replaces the named synthetic samples. It uses no citizen sessions, API keys or external PDF services. The generator explicitly enables tagged PDFs and bookmarks. The interactive **Print / Save as PDF** button uses the same HTML and CSS. Bookmark retention in that dialog depends on the browser and print driver.


## Step 18 — Interactive evaluation dashboard

Open the [dashboard guide](docs/EVALUATION_DASHBOARD.md) for setup, screenshots of all six views, API details and offline reproduction. To enable it locally, set `EVALUATION_ENABLED=true` with `KNOWLEDGE_MODE=demo` and no custom knowledge pack, then restart FastAPI on loopback. Use Vite development mode and open [System evaluation](http://127.0.0.1:5173/evaluation).

Explore the existing NetworkX graph, follow citations and inspect 13 recorded synthetic LangGraph scenarios. The dashboard compares retrieval methods, displays measured benchmark limitations and retains earlier failures. The flag defaults to off. Production builds exclude the interactive dashboard. The evaluation endpoints read only bundled fictional knowledge and synthetic artifacts.

![Step 18 evaluation overview](docs/evaluation/overview.png)

## Step 19.7D · Short-answer recovery

In the local fictional demo, try the enrollment question, review an uncertain transcript or use a suggested answer. The new benchmark includes held-out misses and separate voice and assisted results. See [methods, results and limitations](docs/CONVERSATION_RECOVERY.md).

## Step 19.7E · Citizen preparation

The original assistant now organizes education requests, confirms volunteered details and prints a personal summary even without approved service information. The separate fictional demo retains its own rules. See [citizen verification and limitations](docs/CITIZEN_EXPERIENCE.md).

## Step 19.7F · Scoped public scholarship preparation

Set `CITIZEN_SERVICE_MODE=public` to use the reviewed West Bengal SVMCM higher-secondary catalog on the original website. The record covers the published 2025–26 cycle. The app displays current application status as unverified. Ask about scholarships, review the supported conditions and document guidance, then open the case file or the official portal.

The default competition mode requires organizer-approved information for scheme guidance. Fictional pathways remain under the existing local demo guard. See [the service walkthrough](docs/SERVICE_DISCOVERY.md), [source review](docs/OFFICIAL_KNOWLEDGE_SOURCES.md) and [startup and mode rules](docs/OPERATING_MODES.md).

## Pre-19.8 citizen audit repair

See the [known-case comparison and offline reproduction guide](docs/pre19-8-audit/README.md). The public assistant pauses comparisons on a possible student change or an unsupported year inquiry. The original case can be resumed. Reviewed 2025-26 rules remain historical. This repair adds no scheme, model or deployment.

## Step 19.8 · Reliability and generalization

The [Step 19.8 reliability report](docs/step19-8/README.md) records 32/51 complete synthetic journeys and 35/51 successful endpoints. Public preparation needs supervision. Organizer delivery remains blocked.
