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

## Step 6: Axios frontend-to-backend integration

### Files created or modified

- `frontend/.env.example` — local API base URL template; real local `.env.local` remains ignored.
- `frontend/src/services/api.js` — centralized Axios instance, health/language/chat functions, response validation, cancellation, timeout, and safe error normalization.
- `frontend/src/hooks/useChat.js` and `frontend/src/hooks/ChatProvider.jsx` — lightweight in-memory conversation/session provider and consumer hook.
- `frontend/src/App.jsx` and `frontend/src/components/layout/Header.jsx` — health indicator, manual retry, API-provided language options, and app-level provider.
- `frontend/src/pages/AssistantPage.jsx` and assistant components — real backend response display, processing state, mock label, retry and error UI.
- `frontend/src/i18n/translations.js` and `frontend/src/index.css` — localized connection/chat errors and restrained status/loading styles.
- `README.md` and this log — integration setup, request/response examples, session behavior, tests, and limitations.

### Architecture and decisions

Axios uses `VITE_API_BASE_URL` with a local `127.0.0.1:8000` fallback and a 30-second timeout. The API layer normalizes errors without forwarding raw server messages, validates response shapes, and accepts `AbortSignal` for cancellation. A `ChatProvider` above the router holds the citizen messages, returned UUID, processing/error state, and retry target in memory. The first request sends `session_id: null`; later requests reuse the returned UUID. Restart aborts the pending request, increments a generation guard so stale replies cannot update the new conversation, and clears that state. The backend still has no conversation persistence.

The header requests `/health` and `/api/v1/languages` once on startup, with a manual health/language retry and a local language-list fallback. “Backend connected” describes process availability only, not AI availability. The selector sends the exact backend identifiers (`en`, `hi`, `hinglish`). Citizen text is displayed immediately; the assistant bubble uses the actual response body and is labelled as mock only when `is_mock` is true. Failed messages can be retried without duplicating the citizen bubble.

### Verification

- `npm run build` — passed.
- `npm run lint` — passed with no warnings.
- `python -m pytest -v` using the project virtual environment — **21 passed**.
- Browser requests from `http://127.0.0.1:5173` to the live backend returned HTTP 200 for English, Hindi, and Hinglish. First session ID was null; the UUID returned by the first response was reused in both subsequent requests. Hindi Unicode request and response were preserved.
- Browser navigation from Assistant to Readiness Report and back retained the in-memory conversation. Restart cleared it; the next chat request sent null and received a new UUID.
- A mocked network failure showed localized error and retry UI; retry returned HTTP 200 and did not duplicate the citizen message. Mocked health failure exposed the unavailable state and manual retry restored connected status.
- Loading UI was observed while a request was deliberately held in flight; the send button was disabled, and a second submit did not create another HTTP request. Restart aborted an in-flight request and no stale citizen or assistant message appeared afterward.
- Empty input and the 2000-character boundary were reviewed against the UI limit and existing backend validation. The backend suite covers 2000-character acceptance and over-limit rejection.
- Intentional intercepted network failures produced browser network-console entries; normal successful chat flows had no uncaught page errors.

### Current limitations and pending stages

The chat UUID is a correlation value only and the backend stores no messages. No database persistence, speech recognition/synthesis, LangGraph, knowledge graph, eligibility assessment, or live government integration was added.

## Step 7: Structured multilingual Groq integration

### Files created or modified

- `backend/intelligence/schemas.py` — strict structured response schema with explicit intent, language, optional extracted facts, correction fields, and user-facing response.
- `backend/intelligence/prompts.py` — centralized guardrails and language-aware prompt construction; citizen text is JSON-encoded as untrusted data.
- `backend/intelligence/normalization.py` — deterministic number and income normalization for explicit Indian numeric expressions.
- `backend/intelligence/extraction.py` — approval-request boundary response and deterministic normalization of explicit income facts.
- `backend/intelligence/llm.py` — asynchronous Groq client, strict schema request, bounded time/retry/output settings, sanitized errors, token/latency metrics.
- `backend/config.py`, `backend/api/routes.py`, `backend/api/schemas.py`, and `backend/main.py` — Groq settings, async provider route, stable public response shape, safe error mapping, and client lifecycle cleanup.
- `backend/.env.example` — safe model/timeout/output settings while leaving the API key blank.
- `backend/tests/test_api.py` and `backend/tests/test_llm.py` — deterministic API and mocked provider tests; no network inference in the test suite.
- `frontend/src/services/api.js`, `frontend/src/components/assistant/ConversationHistory.jsx`, and `frontend/src/i18n/translations.js` — response validation and localized indicators for mock versus live AI responses.
- `README.md` and this development log — current behavior and constraints.

### Architecture and decisions

The async chat route checks for a direct official approval request first and returns a deterministic authority-boundary response. For normal messages, it calls Groq only when the server-side key is present; without a key it retains the existing localized mock response. The default model is `openai/gpt-oss-20b`; requests have a 20-second timeout, a maximum 700 generated tokens, low temperature, SDK retries disabled, and one application retry for transient connection/server failures. Responses use strict JSON Schema and are independently validated by Pydantic. The public `ChatResponse` fields are unchanged. Only a successful validated provider response gets `is_mock: false`; local boundary and no-key responses stay true.

Prompt rules forbid invented service facts, scheme details, document requirements, deadlines, fees, source claims, and eligibility decisions because no organizer-approved service pack is present. Provider and internal errors are mapped to safe localized messages; citizen content and credentials are not logged. Extraction metadata, token counts, and credentials are not exposed through the API. Explicit amount normalization does not infer whether income is personal/family or monthly/annual when the citizen does not say so.

### Verification

- Used only `backend/.venv` and its installed Groq SDK; did not modify global Python/Anaconda.
- `backend/.venv/Scripts/python.exe -m pytest -q --tb=short` — **67 passed**. Provider behavior is tested with mocks; test suite performs no external inference.
- Tests cover strict schema shape, supported language extraction examples, untrusted prompt input, numeric normalization, missing/ambiguous facts, deterministic approval boundary, timeout, authentication, rate limit, invalid provider request/output, one transient retry, and API response flags.
- Frontend API response validation accepts the existing schema for both mock and live provider result; source labels are translated in English, Hindi, and Hinglish.
- No live Groq request was performed. Although an API key is present locally, the account's billing/rate-limit tier is not known; skipping inference honors the zero-paid-budget constraint.
- Security review: `.env` remains ignored and was not read or staged; `.env.example` contains no credentials. No API key is included in frontend config or request payloads.

### Issues, resolutions, and limitations

- The existing frontend originally required `current_stage: "mock"` and `is_mock: true`; its response validation was generalized to accept the unchanged string/boolean response contract. UI labels now distinguish backend mock output from live AI output without claiming that backend health means AI availability.
- No approved information pack or measured evaluation dataset exists. Model extraction and answers are provisional and must not be used as official service guidance. The model can still make mistakes despite schema and prompt guardrails.
- LangGraph, knowledge graph, BM25/RAG, speech recognition/synthesis, database persistence, and live government integrations remain out of scope. Step 8 and later work remain pending.

## Step 7.1: Live Groq preliminary benchmark

### Evaluation artifact

- `evaluation/step7_live_benchmark.json` — sanitized report for the eight requested synthetic cases, including expected intents/entities, actual status, request counts, available token/latency values, and aggregate metrics.

### Actual findings

- The requested model was `openai/gpt-oss-20b`. The account was confirmed by the user to be on the Free plan; no billing setting, paid plan, or credits were changed.
- Test 1 issued exactly one outbound Groq request. Groq rejected the request with `BadRequestError` (HTTP 400), internally sanitized as `provider_request` (“configured model or structured request rejected”). No response or usage metadata was returned.
- To avoid wasting the free allowance and stay within the eight-request ceiling, model tests 2–7 were not sent. The deterministic local authority-boundary test (8) completed without a Groq request and returned the Hindi refusal/limitation response with `is_mock: true`.
- The outbound request counter includes retries and enforces an absolute maximum of eight; observed count was one. No retry was triggered for the HTTP 400.
- Because no model response was produced, model intent/entity/number/language accuracy, average model latency, token consumption, and unsupported-claim rate are not measurable. The structured-output success rate for the single attempted model case is 0/1. The reviewed deterministic response contained no unsupported service claim; this is not evidence about model output quality.
- The exact provider error body was intentionally not preserved by the service’s privacy-safe sanitizer. Current Groq documentation lists GPT-OSS 20B as supporting strict structured outputs, so the remaining possibilities include request-schema/provider validation or account-side model availability. Distinguishing them would require another live request, which was not made.

### Issue and resolution

- Windows PowerShell 5.1’s console encoding could not print Hindi from the first report output and raised a local `UnicodeEncodeError` after the UTF-8 report had been written. The report’s synthetic source strings were corrected/verified as UTF-8 and the report was reserialized using ASCII-safe console output. This did not send another Groq request.
- No implementation change was made because the sanitized 400 does not identify a specific code defect and a duplicate live request was avoided. The Step 7 offline suite remained at **67 passing tests**; the benchmark artifact is explicitly marked preliminary and incomplete.

## Step 7.3: Hybrid multilingual entity extraction and evidence-based merging

### Files created or modified

- `backend/intelligence/deterministic_extraction.py` — reusable explicit-fact patterns for beneficiary, current/completed education, marks, income, corrections, and documents; records source and supporting expression.
- `backend/intelligence/intent_rules.py` — ordered multilingual intent and authority-boundary rules; education facts alone do not become a scholarship request.
- `backend/intelligence/fact_merger.py` — deterministic-first field merge; incompatible explicit values are preserved as conflicts and produce a clarification rather than a guess.
- `backend/intelligence/normalization.py` — Hindi/English/Romanized numeric and income normalization, contextual filters, owner/period/approximation, and correction values.
- `backend/intelligence/response_templates.py` — local English/Hindi/Hinglish acknowledgements, clarification and authority responses; it does not make service/eligibility claims or repeat a superseded correction value.
- `backend/intelligence/schemas.py`, `prompts.py`, and `llm.py` — provider-facing strict schema reduced to intent only, retaining the larger internal Pydantic contract; the LLM is used only for unresolved semantic intent and may not replace decisive explicit facts.
- `backend/intelligence/extraction.py`, `backend/api/routes.py`, and `backend/config.py` — compatibility layer and API integration, with deterministic fallback remaining clearly labelled and the semantic output cap set to 128 tokens.
- `backend/tests/test_hybrid_extraction.py` — evidence, numeric, conflict, correction, safe-response, prior failed Hinglish-case, schema and authority-boundary regression tests.
- `evaluation/extraction_test_cases.json` — 60 development and 12 held-out synthetic cases with expected intents and facts.
- `evaluation/run_extraction_evaluation.py` and `evaluation/step7_3_offline_results.json` — reproducible offline-only scoring and sanitized outputs. No provider client is imported by the runner.
- `README.md`, `backend/.env.example`, and this log — current settings and Step 7.3 architecture/results.

### Architecture and schema change

The backend preserves citizen text, extracts explicit evidence deterministically, applies intent rules, merges fields, and asks for clarification when explicit values conflict. Each internal fact retains a deterministic/LLM source, a supporting expression where available, and whether confirmation is needed. Clear deterministic facts are not overwritten by provider intent. Only an unresolved intent can use strict structured Groq inference; no extra LLM call is made for entities or response prose. The pre-existing bounded transient-failure retry policy remains in place. If inference fails, extracted facts remain available and a safe deterministic template is used with `is_mock: true`/`deterministic_fallback`; provider failure is not represented as model success. Public API fields remain unchanged.

The previous 20-property internal contract measured 2,641 UTF-8 bytes; the strict provider schema now has one intent property and measures 436 bytes (83.49% smaller). Internal field validation stays in Pydantic. This is an offline schema-size/shape result only and does not establish that the prior provider-side `json_validate_failed` was fixed.

### Offline evaluation and previous failure regressions

- Development split (60 cases): intent **60/60 (100%)**; field precision **107/107 (100%)**; field recall **107/107 (100%)**; numeric **25/25 (100%)**; correction **6/6 (100%)**; ambiguity **4/4 (100%)**; unsupported positive template claims **0**.
- Held-out split (12 cases): intent **9/12 (75%)**; field precision **24/24 (100%)**; field recall **24/30 (80%)**; numeric **5/6 (83.33%)**; correction **0/1 (0%)**; ambiguity **1/1 (100%)**; unsupported positive template claims **0**.
- Development-perfect results are not independent evidence. Held-out failures remain visible: a document state change phrased as “no longer have” was classified as a correction and its missing-document field was missed; a correction with both amounts before its income anchor was not parsed; and “guarantee approval” is classified under the official-authority boundary instead of the benchmark's generic unsupported-request label. No rule was tuned using held-out cases.
- Both exact Hinglish education/marks inputs that previously caused Groq HTTP 400 were run through deterministic offline regressions and extracted `son`, `Class 11`, and `78%` correctly. The previously successful English education case with an unsupported “we can help” style risk now uses a local template that explicitly says approved service information is not connected.
- Language detection is retained in case output but not scored because the dataset has no independent gold language annotations. Entity scores count only expected non-null fields; null/unknown values do not count as successes.

### Verification

- Project venv: Python 3.11.9.
- `backend/.venv/Scripts/python.exe -m pytest -v` — **86 passed, 0 failed**.
- `backend/.venv/Scripts/python.exe -m pip check` — no broken requirements.
- `evaluation/run_extraction_evaluation.py` — completed offline and wrote the metrics above.
- Frontend `npm run build` — passed; `npm run lint` — passed.
- **Live Groq calls in Step 7.3: 0.** Existing Step 7.1 and Step 7.2 reports were preserved; no live reliability claim is made for the changed schema.
- Credentials and citizen inputs were not logged or exposed; the evaluation data is synthetic. No frontend/API contract change was made.

### Remaining limitations

The data is small and synthetic, and the held-out scores show real gaps. Correction language with unusual ordering, changing document possession, Hinglish spelling variation, and semantic intent labels need broader independently annotated testing. The prior provider 400 remains unresolved until separately authorized live verification. No approved service data, eligibility decision, speech, LangGraph, knowledge graph, RAG, or persistence was added.


## Step 7.2: Groq structured inference diagnostics and correction hardening

### Files created or modified

- `backend/intelligence/llm.py` ? safe bounded provider diagnostics for HTTP status/type/code/parameter/request ID; diagnostic calls can disable transient retries. Citizen text, prompts, response bodies, and credentials are not included in logs or frontend errors.
- `backend/intelligence/normalization.py` and `backend/intelligence/extraction.py` ? deterministic correction normalization for two explicit income values with a correction cue; the later value is selected and both source expressions are retained in correction fields.
- `backend/tests/test_llm.py` ? regression checks for strict schema shape, safe JSON-validation diagnostics, correction normalization, retry disabling, and provider-error isolation.
- `evaluation/step7_2_diagnostics.json` ? sanitized request counts, diagnostics, synthetic outputs, quality metrics, and offline correction result.
- The Step 7.1 report at `evaluation/step7_live_benchmark.json` was preserved unchanged.

### Root-cause evidence and result

Before live calls, the installed Groq SDK was 1.7.0 and Pydantic was 2.14.4. The generated application schema has one object root, 20 required properties, `additionalProperties: false`, nullable `anyOf` fields, string arrays, and enums. It contains no nested object schema, `$ref`/`$defs`, Pydantic defaults, numeric/string bounds, or unsupported keyword found in the audit. The request used the documented `json_schema` response format with `strict: true`, the documented `openai/gpt-oss-20b` model, `temperature=0.2`, and `max_completion_tokens=700`; streaming and optional reasoning parameters were not used.

Seven additional live requests were made, with SDK retries disabled and application retries explicitly disabled. Stage A plain-text connectivity passed (`OK`); Stage B minimal strict JSON schema passed; Stage C using the existing application schema passed for English. The full application schema also returned valid structured output for Hindi income and one Hinglish correction. Two distinct Hinglish education/marks inputs each returned HTTP 400, `invalid_request_error`, code `json_validate_failed`, with no invalid parameter or schema path. The same request schema succeeding for three other inputs argues against a static malformed schema; the evidence is an input-dependent provider JSON/schema validation failure. Because Groq supplied no field/parameter path in the safe error metadata, the precise provider-side cause is not established. The original Step 7.1 response body was not retained, so its separate 400 cannot be retrospectively attributed.

Strict structured output and the configured model were retained. No automatic identical retry, best-effort downgrade, model switch, billing change, or extra live request was made. Current official documentation lists GPT-OSS 20B as supporting strict structured outputs and describes strict mode as schema-constrained; the observed 400 is therefore retained as an unresolved provider behavior rather than presented as a confirmed local schema defect.

### Live results and quality observations

- Request count: 7 new calls in Step 7.2, 0 retries; with the one Step 7.1 call, 8 total across the authorized benchmark allowance.
- Successful application calls: 3 of 5 (60%). The two Hinglish education/marks inputs failed with the provider validation code above.
- Among the three valid application outputs, language identification was 3/3; intent was 1/3; explicitly expected entity fields were 3/10; numeric values were 1/2. These are tiny-sample, success-only conditional metrics and exclude provider failures; they are not a representative accuracy estimate.
- Mean latency for valid application outputs was 1,092 ms. Application-call usage was 4,908 tokens (3,346 prompt, 1,562 completion); all successful calls including the two staged diagnostics used 5,253 tokens. Failed requests returned no usage metadata.
- One unsupported capability claim was counted: the English response said ?we can help? although no approved information pack is connected. No specific scheme, eligibility, deadline, fee, or official approval claim was found.
- The live correction response was conversationally appropriate, but the pre-fix structured extraction kept 150,000 and did not mark a correction despite the explicit later ?three lakh.? The deterministic correction parser was fixed and verified offline against this synthetic input: it now yields 300,000, `correct_information`, and both source values. No additional live call was spent to re-run it.
- The English result missed the explicit beneficiary; the Hindi result identified language, amount, and annual period but missed intent and family ownership.

### Verification

- Project Python 3.11.9 backend suite: `python -m pytest -v` ? **74 passed**.
- `python -m pip check` ? no broken requirements.
- `npm run build` ? passed.
- `npm run lint` ? passed.
- No frontend redesign, model change, schema downgrade, secret exposure, paid plan change, or speech feature was introduced.

### Remaining limitations

Live inference is partially operational but not reliable for the requested language/input coverage because two distinct Hinglish education/marks requests returned provider HTTP 400. The exact failing field is unknown and no further live request is authorized in this step. The benchmark is a small preliminary test with synthetic text only. Extraction quality misses and the single unsupported capability phrase need further offline prompt/rule review before broader citizen-facing use. Approved service information, official decisions, speech processing, LangGraph, knowledge graph, RAG, and persistence remain out of scope.

## Step 7.4: Controlled live verification of compact schema and hybrid routing

### Method and request accounting

Used Python 3.11.9 in `backend/.venv`, Groq SDK 1.7.0, Pydantic 2.14.4, and the configured `openai/gpt-oss-20b` model. Before calls, the actual provider schema was confirmed as strict `json_schema`, one required `intent` property, `additionalProperties: false`, 436 compact UTF-8 bytes. All six observed request envelopes used that same schema. The five direct tests deliberately called provider classification even where local rules could decide. Five further synthetic cases used the normal deterministic-first `generate_reply` service. Both SDK retries and application retries were disabled; an explicit wrapper incremented the outbound counter before each create call and enforced the ten-call ceiling.

**Actual outbound requests: 6** — five forced direct-provider calls plus one normal hybrid call. Four locally resolved hybrid inputs did not call Groq. No retries or repeated identical failed inputs occurred. No credential or raw provider body was logged or added to the result.

### Direct provider results

| Case | Result | Predicted intent | Latency | Usage |
|---|---|---|---:|---:|
| T1 prior Hinglish failure | HTTP 400, `json_validate_failed` | unavailable | 1,001 ms | unavailable |
| T2 English education request | HTTP 400, `json_validate_failed` | unavailable | 723 ms | unavailable |
| T3 Hindi family income | HTTP 400, `json_validate_failed` | unavailable | 588 ms | unavailable |
| T4 Hindi/Hinglish multiple facts | HTTP 200, valid strict output | `provide_information` (expected) | 536 ms | 396 input + 115 output = 511 |
| T5 second prior Hinglish failure | HTTP 400, `json_validate_failed` | unavailable | 602 ms | unavailable |

Direct structured success was **1/5 (20%)**; HTTP 400 was **4/5 (80%)**. Intent accuracy among valid structured outputs was **1/1 (100%, conditional on the only success)**. Mean successful inference latency was **536 ms (n=1)**. Usage metadata was returned for **1/5** calls: 511 known tokens. The four failed requests returned no token usage and are excluded, not counted as zero.

Both exact Hinglish inputs that failed in Step 7.2 failed again: T1 and T5. T2 and T3 also returned the same sanitized 400 code. The successful T4 response was valid against the compact strict schema and classified its input as `provide_information`.

### Normal hybrid results

- **T6:** local `provide_information`; extracted beneficiary `child`; expected education financial assistance, so intent failed.
- **T7:** Groq called; HTTP 200 and `education_financial_assistance` matched. Response: “मैं समझता हूँ कि आप शिक्षा सहायता ढूँढ रहे हैं। स्वीकृत सेवा जानकारी अभी उपलब्ध नहीं है, इसलिए मैं किसी योजना की सलाह या पात्रता का आकलन नहीं कर सकता।” Usage: 395 input + 120 output = 515 tokens; 520 ms end to end.
- **T8:** local `clarification`; expected `document_inquiry`. It also extracted `requested_service: application`, so this case failed intent and included an extra entity.
- **T9:** local `provide_information`; extracted ₹300,000 annual, but missed family ownership, correction intent, and previous/corrected-value markers.
- **T10:** local `correct_information`; classified the certificate as available instead of missing. This is a deterministic document-state defect.

In the stored outputs, the `clarification_required` flag was false for all five cases even where the response wording asked the citizen a follow-up question (T6, T8, and T10). This response/metadata mismatch is also recorded for future work; it was not changed during evaluation.

Hybrid intent accuracy was **2/5 (40%)**. Entity precision was **3/5 (60%)**, recall **3/9 (33.33%)**, and F1 **42.86%**. Numeric extraction was **1/1 (100%)** for the expected numeric fields in this five-case sample; this denominator is only the income amount in T9. Correction intent accuracy on T9/T10 was **1/2 (50%)**. The response scan found **0** unsupported positive claims. Local resolution was **4/5 (80%)**; Groq was required for **1/5 (20%)**. Mean end-to-end latency, including local cases, was **106.4 ms (n=5)**. The single successful hybrid Groq call used 515 tokens.

### Comparison and interpretation

Step 7.2 reported **3/5** successful full-application structured outputs, **1,092 ms** mean latency among successful calls, and the earlier **2,641-byte / 20-property** provider schema. Step 7.4 forced the provider classifier on a different five-input sample with the **436-byte / one-property** schema and had **1/5** valid outputs. Direct and hybrid test sets, tasks, and denominators differ; these small results cannot establish a causal schema-size effect or production accuracy. They do establish that simplifying the schema did **not** eliminate the `json_validate_failed` behavior in these live samples. Current official Groq documentation lists `openai/gpt-oss-20b` as strict Structured Outputs-capable; this supports model/schema eligibility, not a guarantee against the observed provider error.

The failure diagnostic remained `HTTP 400`, `invalid_request_error`, code `json_validate_failed`, with no safe invalid-parameter name or schema path. No model switch, schema downgrade, billing change, or tuning against these benchmark cases was performed. The complete sanitized per-case report is `evaluation/step7_4_live_results.json`; prior Step 7.1/7.2/7.3 reports were preserved.

### Regression and remaining work

The evaluation cases surfaced deterministic weaknesses in education-assistance intent (T6), Hinglish document question recognition (T8), Hindi correction ordering/owner extraction (T9), and a changed document-possession statement (T10). These are documented for a future development step, not changed during this benchmark. Because strict provider errors recur and hybrid extraction missed several requested intents/entities, speech integration is **not recommended yet**. Stabilize provider behavior and improve these offline areas before adding speech. No speech, LangGraph, knowledge graph, RAG, database, or real service data was added.

- `backend/.venv/Scripts/python.exe -m pytest -v` — **86 passed, 0 failed**. The test process received an empty `GROQ_API_KEY`, so no test could perform live inference; provider behavior uses mocks.
- `backend/.venv/Scripts/python.exe -m pip check` — no broken requirements.
- Frontend `npm run build` — passed; `npm run lint` — passed.
- The temporary live-runner source was removed after generating the report. Only the requested sanitized JSON result is retained.

## Step 7.5: Provider budget and hybrid reliability

### Controlled live diagnostics

Inspection found `GROQ_MAX_OUTPUT_TOKENS=128` was not merely the default: the request also applied `min(configured_value, 128)`, making a larger setting ineffective. SDK was Groq 1.7.0; configured model remained `openai/gpt-oss-20b`; strict structured output and the 436-byte one-property schema were retained. The request had no temperature override; timeout was 20 seconds. Official Groq documentation supports `max_completion_tokens` and `reasoning_effort` values `low`, `medium`, and `high` for GPT-OSS 20B. The SDK's automatic retries and application retry loop were both disabled for this four-call experiment.

| Experiment | Parameters | HTTP | Structured result | Intent | Prompt/completion tokens | Finish | Latency |
|---|---|---:|---|---|---:|---|---:|
| Original Hinglish failure | 1024 tokens | 200 | valid | provide_information | 396 / 163 | stop | 699 ms |
| Previous English failure | 1024 tokens | 200 | valid | education_financial_assistance | 385 / 98 | stop | 533 ms |
| Previous Hindi failure | 1024 tokens | 200 | valid | provide_information | 389 / 166 | stop | 711 ms |
| Original Hinglish, low effort | 1024 tokens, reasoning_effort=low | 200 | valid | provide_information | 348 / 38 | stop | 511 ms |

All four requests succeeded; `json_validate_failed` did not recur. The original Hinglish input used 163 completion tokens in one run, above the prior hard 128 cap, which supports insufficient budget as a plausible contributor. It does not prove causality: failed requests previously did not provide a safe truncation indicator, and generation varies. Four calls were made, zero retries; known usage was 1,518 prompt + 465 completion = 1,983 tokens. No hidden reasoning or raw response content was retained. Three prior Step 7.4 failures (Hinglish, English, Hindi) were re-tested successfully; the second distinct Hinglish failure was not retested.

### Implementation changes

- Replaced the ineffective 128-token ceiling with configurable `GROQ_MAX_COMPLETION_TOKENS` (default 1024). Added `GROQ_REASONING_EFFORT` (default `low`, allowed values low/medium/high; sent only for a GPT-OSS model). Updated `.env.example`; real `.env` remains ignored and credentials were not inspected or changed.
- Separated entity extraction from intent decisions. Local classification now requires explicit, high-precision patterns for reports/updates, document questions, education hardship/support, corrections, or authority/policy boundaries; unresolved semantics can use Groq rather than being forced to `provide_information` because an entity was found.
- Added internal per-document state values: available, missing, expired, pending, unknown. Negation is scoped by document and clause, with temporal “had but no longer have” handling and multiple-document coordination.
- Expanded explicit income and marks correction parsing; kept historical year-over-year changes distinct from corrections where phrasing supports that distinction. Previous/current evidence, corrected field, owner and period are preserved when explicit.
- Added one `ResponseDecision` for intent, validated facts, clarification state/reason/question, response type, processing route and reply text. Confirmation, clarification, refusal, acknowledgement, service guidance and technical fallback are distinct. Citizen API fields remain unchanged.
- Provider failure preserves extracted facts and is marked as deterministic fallback, not a successful AI response. No model switch, retry expansion or provider-mode downgrade occurred.

### Fresh offline evaluation

Gold expectations were authored in `evaluation/step7_5_fresh_cases.json` before the rule changes. The 36 manually authored synthetic cases were evaluated offline, with zero live calls, in `evaluation/step7_5_reliability_results.json`. Fresh-set results are separate from Step 7.4 live benchmark and earlier offline reports.

| Metric | Result |
|---|---:|
| Deterministic intent accuracy | 32/36 (88.89%) |
| Entity precision | 64/75 (85.33%) |
| Entity recall | 64/70 (91.43%) |
| Entity F1 | 88.28% |
| Numeric extraction | 9/9 (100%) |
| Correction accuracy | 6/6 (100%) |
| Document-state accuracy | 17/18 (94.44%) |
| Clarification metadata consistency | 36/36 (100%; same-decision structural check) |
| Unsupported positive claims detected | 0 |
| Deterministic local / provider-required route | 35/36 / 1/36 |

Fresh-set misses included beneficiary extraction in two non-English hardship statements, punctuation in one previous amount, an ambiguous multi-amount case, uncertain document validity, an education-fee phrase classified as unsupported, a pending-document route, and a document possession update classified as a correction. These findings were recorded, not tuned against. The small manually authored synthetic set does not represent production language distribution, dialects, transcription errors, or service-specific context. Model-generated synthetic cases would add prompt and label bias.

### Regression and remaining work

New tests cover completion configuration, strict schema request setup, provider validation failure, deterministic fallback fact retention, multilingual document state/negation, income and academic correction, high-precision routing, and response/clarification consistency. Final backend, dependency, frontend build and lint results are recorded in the verification section below. No speech recognition/synthesis, model change, LangGraph, knowledge graph, RAG, or database work was added. Speech integration remains not recommended until remaining semantic and document-state misses are independently evaluated and addressed.

### Step 7.5 verification

- `backend/.venv/Scripts/python.exe -m pytest -v` — **112 passed, 0 failed**. `GROQ_API_KEY` was blank for the test process; provider interactions were mocked and made no live requests.
- `backend/.venv/Scripts/python.exe -m pip check` — no broken requirements.
- Frontend `npm run build` — passed.
- Frontend `npm run lint` — passed.
- Offline evaluator — 36 fresh cases, **0 live requests**; detailed outcomes are in `evaluation/step7_5_reliability_results.json`.
- Live diagnostic count — **4 outbound requests**, **0 retries**, all HTTP 200 and schema-valid.
- Sensitive artifacts and local environment files are not included in the benchmark output or intended commit.

## Step 8: Local Faster-Whisper speech recognition

### Implementation

- Added `backend/voice/audio_validation.py` to decode uploads with PyAV, verify real audio content, enforce the 5 MB / 30-second limits while decoding, resample to mono 16 kHz, and keep application processing in memory.
- Added `backend/voice/transcription.py` with lazy per-process model initialization, a thread-safe singleton, configurable CPU thread count, CPU INT8 inference, one bounded inference slot, VAD filtering, original-language transcription, and safe model/inference error categories. Segment generators are fully consumed before returning.
- Added `POST /api/v1/transcribe` and a response schema containing transcript, detected/requested language, duration, processing time, speech-detected flag, model, and explicitly labelled language-identification probability. The endpoint does not call Groq. FastAPI upload objects are closed in a `finally` block.
- Updated language metadata to report local transcription availability while keeping Hinglish as an internal identifier rather than a Whisper speech-language code. Text-to-speech remains unavailable.
- Added a separate Axios multipart client with a configurable 90-second timeout. The new `useVoiceRecorder` hook asks for microphone access only after an explicit click, selects a supported browser recording type, limits recording to 30 seconds, samples actual Web Audio input for the waveform, releases tracks, supports cancellation, and discards stale responses after restart/unmount.
- Recognized text enters the existing editable draft and is not automatically sent. If a typed draft already exists, the citizen explicitly chooses whether to replace it or keep the current draft. Chat session state and navigation behavior remain unchanged.
- Added centralized English, Hindi, and Hinglish voice states/errors, `frontend/.env.example`, endpoint/setup/privacy documentation, and offline tests. No TTS, continuous listening, database persistence, or Groq inference was added.

### Model and local smoke verification

The installed packages were Faster-Whisper **1.2.1**, CTranslate2 **4.9.4**, and PyAV **18.1.1** in the project's Python 3.11.9 virtual environment. The official multilingual `base` model was downloaded to the user-level Hugging Face cache and successfully initialized using CPU INT8 and four threads. First initialization including the download took **78.21 seconds**; a later warm initialization in a new process took **1,142 ms**. One inference slot is configured to limit concurrent CPU/RAM demand.

A temporary English synthetic speech clip generated with the Windows speech test utility was removed after each smoke test. Direct service transcription returned `Jens Ather Local Speech Test` for the spoken “JanSathi local speech test.” A second clip through the actual local HTTP endpoint returned `Jansath a local end point speech test.`; API response fields included detected language `en`, 3.119 seconds audio, 692 ms processing, and language probability 1.0. This exposed a proper-name recognition weakness and is only a wiring smoke test, not an accuracy benchmark. No citizen recording was made, and no Hindi/Hinglish speech accuracy was measured.

The live local endpoint check returned HTTP 200 for `/`, `/health`, `/api/v1/languages`, and `/api/v1/transcribe`. Browser automation used a **mocked microphone stream** for UI checks: permission-denied message, recording/stop state, transcript population, preservation of an existing typed draft until an explicit replace action, and no auto-send. It also verified cancel and navigation track cleanup, restart aborting a delayed transcription without showing a stale transcript, language switching without deleting prior chat, and mobile input/mic visibility. For the real browser-to-backend path, a synthetic silent WAV sent from the Vite origin passed CORS and the real endpoint returned the localized no-speech message. The actual physical microphone was not opened; manually grant permission and test a real device using the README instructions.

### Regression results

- `backend/.venv/Scripts/python.exe -m pytest -v` — **136 passed, 0 failed**. The process had an empty `GROQ_API_KEY`; tests used mocked transcription and did not make Groq calls or initialize the speech model.
- `backend/.venv/Scripts/python.exe -m pip check` — no broken requirements.
- Frontend `npm run build` — passed.
- Frontend `npm run lint` — passed.
- A direct synthetic local-model inference and one real local HTTP transcription were performed; these used no external speech API and no Groq request.

### Remaining limitations

Base is a compact multilingual model, so proper names, accents, code-switching, noisy environments, and short/quiet speech may be misrecognized. Browser codec support depends on `MediaRecorder` and the installed PyAV/FFmpeg decoders. The permission and audio stream were mocked in browser automation; actual hardware, permission settings, and human Hindi/Hinglish recognition remain unverified. The server's first model load needs network access if the public weights are not cached. Windows Hugging Face cache emitted a symlink warning, so it stores files without symlink deduplication; no system setting was changed. Speech synthesis is intentionally deferred to Step 9.

## Step 9: Browser-native multilingual speech synthesis

### Implementation

- Added `frontend/src/hooks/useSpeechSynthesis.js` to detect the browser Web Speech API, read voices, observe `voiceschanged`, and provide speak, stop, pause, resume, repeat, voice selection, rate, volume, auto-speak, and remote-consent state. A generation token prevents stale utterance callbacks from restoring an obsolete speaking state; unmount cancels browser playback.
- Added `frontend/src/utils/speechLanguage.js` with locale heuristics and compatible voice selection. Local compatible voices rank ahead of remote voices; `en-IN`/`hi-IN` are preferred when available. Hinglish is resolved from script and Romanized-Hindi cues to Hindi or Indian English, never passed as a fake browser locale. Hindi text is not silently sent to an English-only voice.
- Added `frontend/src/utils/speechFormatter.js` for spoken-only Markdown/URL cleanup, common abbreviations, Indian currency words, percentages, and Hindi numerals. The source message remains unchanged and negative language/disclaimers are preserved. The number-word conversion is intentionally bounded and falls back to visible digits for unsupported numeric forms.
- Added per-assistant-message replay buttons, an opt-in automatic-response toggle (off by default), compact speed/voice/volume controls, remote-voice consent, localized status/errors, and pause/resume/stop controls. Preferences and consent remain in memory only.
- Coordinated microphone and speaker lifecycle: microphone start cancels playback; active recording/transcription suppresses auto-speech; language change and restart cancel playback/pending speech; restart clears the replay target; assistant-route unmount cancels speech. A `seenAssistantMessages` set means only newly arrived assistant messages can be auto-spoken, once. Returning to the assistant route does not replay preserved history.
- Added 9 Node built-in frontend tests for formatting and voice selection. No package was added.

### Verification

- The Step 8 commit was `d4f4d73`; local `main` was clean and aligned with `origin/main` before this work began.
- Project interpreter: `backend/.venv/Scripts/python.exe`, Python 3.11.9; pip 26.3.1 is under that venv. The Python-environment helper returned an invalid executable path, so the existing executable was checked directly and used; it was not recreated.
- `backend/.venv/Scripts/python.exe -m pip check` — no broken requirements.
- `backend/.venv/Scripts/python.exe -m pytest -v` — **136 passed, 0 failed**. The test process used an empty `GROQ_API_KEY`; no test made a live Groq request.
- From `frontend/`, `npm test` (`node --test`) — **9 passed, 0 failed**.
- From `frontend/`, `npm run lint` — passed with no warnings.
- From `frontend/`, `npm run build` — passed.
- Shared browser voice enumeration: Web Speech synthesis and `SpeechSynthesisUtterance` were present. The first `getVoices()` call was empty; a subsequent call found three local `en-US` voices (Microsoft David, Mark, and Zira), and no Hindi voice. This confirmed the need to check after listener registration as well as handle `voiceschanged`. Real voice metadata was observed, but audible quality was not verified.
- A fresh browser page with mocked SpeechSynthesis voices verified asynchronous voice loading, exactly-once auto-speech for a new reply, manual replay, pause/resume/stop, speed/voice settings, local English and Hindi preference, Hindi remote-voice blocking until consent, Hinglish resolving to `hi-IN` from Romanized cues, localized playback error handling, and suppression of historical replay on return. A fake `getUserMedia`/`MediaRecorder` stream verified that microphone start cancels playback and releases its track; no physical microphone was opened.
- The browser was then connected to the real local FastAPI server with a process-only empty Groq key. Two deterministic chat requests returned the actual backend mock responses, and the browser reused the first returned session UUID on the second request. Mock SpeechSynthesis received both responses. No live Groq request or paid TTS service was used.
- Browser console `pageerror` checks on the fresh automation page were empty. Synthetic browser chat data was not saved in the repository.

### Remaining limitations

The available desktop browser exposed three local English voices but no Hindi voice, so actual audio rendering, Hindi availability, and pronunciation were not established. Voice lists and pronunciation depend on OS/browser configuration. Remote voices can transmit citizen-related response text away from the device, so they remain blocked unless explicitly enabled for the current session. Hinglish pronunciation and spoken formatting are heuristic; uncommon units, currencies, acronyms, names, and mixed-script sentences may sound unnatural. Do a human listening check on a device with local Hindi and English voices before treating speech as ready for citizens. No Step 10 work had started at the time of this Step 9 verification.

## Step 10: Validated source-traceable knowledge base

### Implementation

- Added strict Pydantic schemas for manifests, services, requirements, documents, declarative rules, exceptions, actions, source evidence, and extracted PDF pages. Conditional records can represent nested `all`/`any` groups. Citizen document states are represented separately from policy-level document requirements.
- Added a cross-record validator for duplicate IDs, broken service/requirement/document/source links, missing source evidence, unsupported operators, incompatible values, invalid numeric ranges, alternative-document cycles, date order, mode consistency, and fictional/unapproved data in approved mode.
- Added a cached `KnowledgeBase` repository with dictionary indexes and reusable service/requirement/document/rule/exception/action/source lookups. Unknown identifiers return `None` or an empty tuple explicitly.
- Added fail-closed mode handling. `demo` loads the bundled fictional pack only. `approved` requires `KNOWLEDGE_PACK_PATH` and a validated non-fictional, approved manifest and sources. A missing or invalid approved pack reports unavailable and does not fall back to demo.
- Added two explicitly fictional educational demo pathways with 8 requirements, 4 synthetic numeric rules, 7 document records, 2 exceptions, 6 actions, and 8 synthetic source passages. All material data is source-linked. Demo content remains disconnected from the chat route.
- Added in-memory PyMuPDF page extraction, source metadata, original text preservation, empty-page marking, image-only OCR-candidate marking, and safe failure categories. No OCR, rule inference, PDF upload, disk temp file, or Groq call is involved.
- Extended `.gitignore` to exclude organizer-approved pack contents, private/staged/extracted knowledge, and PDFs while keeping the approved-directory README and synthetic demo dataset trackable.
- Added `docs/KNOWLEDGE_ARCHITECTURE.md` explaining source traceability, mode separation, validation, replacement workflow, and how Step 11 could map record IDs and evidence links into a NetworkX graph. No graph/retriever/orchestrator/rule engine was implemented.

### Verification

- Backend full suite: **174 passed, 0 failed**. The added knowledge tests cover mode isolation, lookups, malformed data, duplicate IDs, broken source/document/service references, numeric/operator validation, dates, alternatives and cycles, Unicode, and in-memory PDF extraction/OCR-candidate detection.
- Frontend Node tests: **9 passed**. Frontend production build and lint passed.
- `pip check`: no broken requirements.
- No live Groq calls were made. No PDF was uploaded or written during testing.
- Security checks confirmed confidential/approved knowledge paths and PDF files are ignored while `backend/knowledge/approved/README.md` and demo JSON are trackable.
- The isolated worktree has no ignored `node_modules`, so its first build/lint attempts could not resolve Vite/Oxlint. The unchanged frontend build and lint were rerun using the already-installed dependencies in the original checkout and passed; no frontend source was modified.
- Initial synthetic PDF test setup used unsupported metadata and an impossible zero-page PDF; the fixture was corrected to exercise supported metadata and a real blank page. Additional cross-service validation caught and corrected a demo exception association before final tests.

### Limits

There is no organizer-approved information pack. Demo values and rules are fictional examples only and cannot guide citizens. The app chat is not connected to either pack mode. The rule records are not executed; PDF OCR is not implemented; source review/approval remains a human process; NetworkX, BM25, semantic retrieval, and LangGraph remain future steps.

### Step 10 verification follow-up

Aligned fictional document and action passages with their conditions. Added strict boolean and page-number checks and nested comparison validation. Full backend suite: 179 passed; frontend: 9 passed, build and lint passed. No live Groq calls.

## Step 11 - Offline NetworkX knowledge graph

Projected the validated pack into 37 nodes and 82 directed relationships. Added bounded typed queries, isolated service views, direct evidence traces, integrity checks, sanitized exports and an offline demo. All 29 material records cite evidence. The uncited Hindi warning remains isolated by design. See [graph documentation](KNOWLEDGE_GRAPH.md) for timings and limitations.

Verification: 200 backend tests, 9 frontend tests, pip check, frontend build, lint and offline demonstration passed. No live Groq calls, chat changes, rule execution or retrieval implementation.

## Step 12 - Multilingual hybrid retrieval

Built eight traceable passages from the existing fictional pack. Added BM25, local CPU E5 (384 dimensions), typed graph lookup, RRF and scoped citation validation. Evaluated 46 synthetic cases with real embeddings. Full hybrid Hit@1 33/34, Hit@3 34/34; abstained on 12/12 unsupported or ambiguous cases. A document-list query ranked an action first. See [methods, limitations and timings](HYBRID_RETRIEVAL.md).

Verification: 233 backend tests with explicit real E5 integration, 9 frontend tests, build, lint and pip check passed. No Groq calls, chat integration, rule execution or LangGraph implementation.

## Step 13 - Stateful LangGraph orchestration

Added eight bounded workflow nodes, contextual answers, fact corrections, adaptive graph-based questions, scoped retrieval, browser-bound in-memory sessions and reset protection. Public chat cannot enable the fictional workflow. See [workflow notes](LANGGRAPH_WORKFLOW.md).

Offline verification: 25 turns in 12 synthetic conversations, 7/7 fact-retention checks, 4/4 contextual replies, 0/8 unnecessary repeats on designated transitions. Median 2.785 ms; first local semantic call dominated the mean. 267 backend tests including real local E5, 9 frontend tests, build, lint and pip check passed. Provider tests were mocked; no live Groq calls. No policy execution or persistence.

## Step 14 - Deterministic provisional requirement evaluation

Implemented typed comparisons, nested three-valued logic, applicability, explicit exception effects, scoped graph evidence, multilingual explanations and full reassessment after corrections. LangGraph now assesses permitted selected services before questions or retrieval. No canonical demo records changed. No official decision, readiness score, persistence or public fictional policy guidance.

Verification: 330 backend tests with the local E5 integration, 9 frontend tests, production build, lint, pip check and the 15-scenario demonstration passed. The [benchmark](../evaluation/step14_policy_results.json) matched 54/54 predefined outcomes (48 canonical, six isolated fixtures); no unsupported positive results or approval wording detected. No live Groq requests. See [policy evaluation](POLICY_EVALUATION.md) for limits and timings.

## Step 15 — Document intelligence and explainable readiness

Added service-scoped obligations, evidence-backed alternatives, explicit waivers, self-reported states, multilingual corrections and one-question follow-ups in the isolated LangGraph workflow. The local React preview uses allowlisted synthetic examples. The public API and canonical fictional knowledge stayed unchanged.

Offline verification passed 413 backend tests including local E5, 12 frontend tests, production build, lint, pip check, 20 demonstration scenarios and 54/54 prior policy outcomes. Chrome checks covered local preview, language changes, clearing results and production isolation. Zero live Groq requests. The [Step 15 benchmark](../evaluation/step15_document_results.json) matched 40/40 canonical cases and 8/8 isolated fixtures after two case-definition corrections described in the [architecture guide](DOCUMENT_INTELLIGENCE.md). These checks assess synthetic checklist behavior only. No official determination, file handling or persistence was added.

## Step 16 — Opt-in SQLite progress and restoration

Temporary conversations remain in memory. Explicit consent transfers the current structured session into SQLite. Saved turns commit atomically with revision checks. The same authorized browser profile can list, resume or delete its own applications. Resume regenerates a summary and pending question, validates knowledge scope and recomputes applicable results. No transcripts, source passages, recordings or browser credentials are stored in the database.

The [database guide](DATABASE_ARCHITECTURE.md) includes the schema, configuration, migration and test commands, fixed seven-day prototype retention and [synthetic timings](../evaluation/step16_persistence_results.json). The 15-part demonstration restored 4/5 reported proofs after restart and saved 5/5 after correction. Expired, deleted and foreign applications were unavailable. A privacy check caught a labelled income certificate number being misread as income. The workflow now screens explicitly labelled identifiers before extraction.

Verification passed 448 backend tests including local E5, 15 frontend tests, production build, lint, pip check, 54/54 policy cases and 48/48 document cases. Chrome exercised opting out, saving, browser and server restarts, resuming, updating, deleting, speech settings and a synthetic microphone. One restart run timed out waiting for the resume control. Two diagnostic reruns passed. No live Groq requests or model downloads. Official knowledge remains unavailable. No report generation was added.

## Step 17 — Multilingual service-readiness case files

Added the [versioned report and printing workflow](CASE_FILE_GENERATION.md). The browser-bound read-only API supports temporary and saved sessions without persisting reports. Citizen-facing output stays limited to a preparation summary while approved knowledge is unavailable. The isolated fictional preview uses the existing policy and document engines, numbered graph sources, four separate indicators, review limitations and clearly marked mock applications. React provides A4 printing and manual speech playback.

The offline demo exercised 20 scenarios. [Structured evaluation](../evaluation/step17_report_results.json) matched 39/39 canonical cases and 1/1 isolated waiver. Inspection of nine Chrome PDFs found a fixed footer overlapping content in the first iteration. The corrected print layout passed inspection on all 28 final pages, including Hindi and long evidence. A browser exercise covered saved application restoration, correction and deletion. Voice controls used a simulated voice. No local Hindi voice was available for audible playback.

Regression checks passed 475 backend tests including local E5, 22 frontend tests, production build, lint, pip check, 54/54 policy cases, 48/48 document cases and all 15 persistence scenarios. No live Groq calls or additional model downloads. The evaluation dashboard remains out of scope.

## Step 17.1 — Permanent PDF redesign

Integrated the supplied nine-report design into the shared React screen and print view. Localized templates use the existing facts, decisions, recommendations and evidence. Four separate bars preserve the backend percentages and withhold unresolved values. Reports include numbered actions, structured mock fields, page counters, clickable sources and section navigation. The [sample generator](../evaluation/verify_step17_print.py) generates a tagged outline from the report headings. The extended example uses the fourth page for an evidence index in place of repeated passages.

Regenerated [nine synthetic PDFs](../artifacts/sample_reports/) under the exact reference filenames. Inspected all 28 pages, aligned the provisional indicators, adjusted line wrapping and checked the final output again. The [PDF checks](../evaluation/sample_reports.py) validated page sizes, counts, warning and disclaimer text, internal destinations, source bookmarks and page numbers. Removed only the nine obsolete Step 17 synthetic PDF exports after validation. The supplied archive, knowledge records and input fixtures were preserved.

Passed 475 backend tests, 26 frontend tests, frontend production build, lint, Python dependency checks and the npm dependency tree check. Chrome also exercised a temporary public report, Hindi switching, simulated speech controls, save, resume, marks correction and deletion. No paid services or live Groq requests were used.

## Step 18 — Evaluation dashboard, knowledge graph and explainable traces

Replaced the placeholder at `/evaluation` with six development views. Added a guarded read-only FastAPI router, typed projections, cached offline results, a React Flow pathway explorer and Recharts comparisons. The [dashboard guide](EVALUATION_DASHBOARD.md) includes screenshots, startup and reproduction instructions.

Recorded 13 scenarios and 14 turns through the existing offline workflow. The normal workflow has no recorder. Graph coverage was 29/29 material nodes across 37 records and 82 edges. Hybrid retrieval matched 33/34 at rank one and 34/34 at rank three. Policy, document and report checks matched 54/54, 48/48 and 40/40. The workflow benchmark completed 25 turns. Temporary SQLite checks completed for 10, 100 and 1,000 synthetic sessions.

Preserved archived results. The repeated Step 7.5 set yielded 32/36 intent, 87.5% field F1 and 16/18 document states. F33 expects pending despite future-intent wording. The Step 7.3 rerun returned 46/60 development and 4/12 held-out intent matches. Twenty intents were unknown. Four previously failed hybrid examples matched their expected fields on deterministic replay. Live reliability and multilingual speech accuracy remain unverified.

Validation passed 503 backend tests including local E5, 34 frontend tests, production build, lint, pip check and npm dependency checks. Chrome exercised six tabs, service changes, evidence links, traces, charts, failures, assistant and report navigation at 1440, 820 and 390 pixels. A tablet rerun exposed a node measurement race during service changes. The graph now initializes node sizes and owns its measured layout per view. No paid services, new model downloads or live Groq calls were used.

## Step 19.2 — Multilingual semantic understanding and confirmation

Reproduced the six Step 19.1 cases on d44be3c in isolated sessions. Prepared 60 development and 30 frozen cases before changing the extraction rules. [The implementation and evaluation notes](SEMANTIC_UNDERSTANDING.md) include the original and updated interpretations, language breakdown, timings and remaining mismatches.

Added clause-based percentage roles, separate current and exam classes, higher education fields, broader family relationships, whole-token income parsing and compound assistance intents. Scoped questions now control which facts a short answer confirms. Updated consented session restoration and report labels without changing tables. Public chat retains the approved-knowledge boundary.

All six diagnostic cases matched. The new synthetic evaluation matched 58/60 development and 27/30 frozen cases. All five mismatches were additional exam questions. The 101 turns had a 2.803 ms median. The older Step 7.3 d31 negated income example now disagrees with its second-amount label. Historical results are unchanged.

Validation passed 585 backend and 34 frontend tests including all 537 baseline tests. Policy, document and report replays matched 54/54, 48/48 and 40/40. The 25-turn workflow replay, frontend build, lint, pip check and npm dependency listing passed. No live Groq calls, paid services or new model downloads were used.

## Step 19.3 — Interactive fictional demonstration

Connected the [development demo](INTERACTIVE_DEMO.md) to the existing multilingual LangGraph workflow, local hybrid retrieval, graph evidence, policy and document engines, and Step 17.1 report view. The browser starts empty and supports corrections, language changes, restart, exit and printing. The backend requires explicit development flags and loopback access. Separate ownership, expiring memory and a provider-free workflow isolate the demo from saved citizen sessions.

The original 21 synthetic expectations matched 12 initially and 15 after handling comma-separated document lists. Case 1 confirmed the income owner and period alongside the amount. Cases 4, 6, 12, 13 and 20 returned meaningful partial readiness where the original expectations contained null. All failures are retained. Separate follow-up checks reconciled the confirmed fields and checklist counts. Across 112 local API turns the cold first request took 7.90 s, median 21.13 ms and p95 45.70 ms.

All 619 baseline tests and 25 additions passed (606 backend, 38 frontend). The production build, lint, pip check and npm dependency listing passed. Semantic results stayed at 85/90, including 27/30 frozen. Policy, document and report replays matched 54/54, 48/48 and 40/40. Chrome exercised three languages, edited a simulated transcript, printed nine pages across three reports and verified restart and exit. The browser check waits for the public view to render after navigation. No real microphone assessment, live Groq requests, paid services or new model downloads.

## Step 19.4 — Speech recognition language routing

Started from 97cc29b to preserve the copy conversation control. Reproduced the earlier behaviour in Chrome on both the normal assistant and the demo. The header updated React's interface state. Both pages passed that state through VoiceAssistant to useVoiceRecorder at microphone start. Axios copied it unchanged into multipart FormData. FastAPI accepted en, hi, hinglish and auto. A fresh Hindi recording already forced hi. Starting in Hinglish and switching the header to Hindi before stopping still submitted hinglish, which selected automatic detection. English forced en. No missing demo prop or unconditional Hindi-to-auto mapping was found. The original microphone recording was unavailable, so the reported Urdu output on a fresh Hindi recording remains unexplained.

The header, microphone and reply choices now operate independently. Only Automatic or the legacy hinglish API value invokes language detection. Forced requests check the effective decoder language and withhold misleading detection confidence. Recording cleanup protects newer drafts from late permission, recorder and HTTP events. The browser requests mono capture, echo cancellation, noise suppression and gain control. Existing PyAV resampling and upload limits remain intact. The review panel flags unusual scripts, repetition, empty speech and weak decoding without changing the words. A user can request one forced Hindi retry from a temporary in-memory clip. See the [manual check](../README.md#physical-microphone-check).

The existing multilingual Base model ran locally on the i5-13420H using CPU INT8. A 7.208-second Windows synthetic English sample produced the expected class and amount with English forced in 800 ms and Automatic in 1,218 ms. Automatic identified English at 0.9973. Forced Hindi on that English sample still produced Latin text, flagged for review on both passes (620 and 590 ms). The Chrome MediaRecorder and live model check measured 822 ms in English, 1,174 ms in Automatic and 718 ms in forced Hindi. Times cover decoding and exclude initialization and recording. No authorized Hindi clip or local Hindi voice was available. Neither the synthetic English check nor simulated Chrome audio establishes Hindi recognition quality.

Base remains installed. Small INT8 is a reasonable candidate for a later comparison if verified Hindi requests still perform poorly. The [Faster-Whisper CPU benchmark](https://github.com/SYSTRAN/faster-whisper#small-model-on-cpu) reports 1,477 MB RAM for single-stream Small INT8 on a different eight-thread processor. The 16 GB laptop had roughly 3 GB available during testing. Actual latency and total memory with the retriever and browser running require local measurements. No model was downloaded.

All 644 previous automated tests plus 21 new backend and four new frontend tests passed (627 backend, 44 frontend). Production build, lint, pip check and npm dependency listing passed. Chrome tested both routes, microphone choices, all reply modes, language changes, draft replacement and preservation, cancellation, stale responses, one retry, script warnings and mobile layout. The Step 19.3 browser fixture now supplies the extended recognition contract. All three demo and PDF journeys passed. No policy changes, live Groq requests, new paid services or credential edits.

## Step 19.5 — Spoken numbers, correction handling and speech diagnostics

Reproduced the Hindi, Roman Hindi and income correction problems in Edge at d48d497. Added contextual number vocabulary, directional corrections, targeted confirmation invalidation, readable Roman Hindi drafts, capture measurements and an offline file harness. Existing policy thresholds, demo isolation, consent and storage rules remain in effect.

Edge passed A–H including a current three-page report showing ₹4,20,000 on Pathway B and a separate 4/5 proof check. The Hindi display test used a fixture. The real local speech test used synthetic English. The seven-profile comparison offered no evidence to change Base defaults. Physical microphone, human Hindi and mixed-language accuracy remain open.

The new synthetic suite improved from 34/90 to 90/90 development matches and scored 30/30 frozen. The historical semantic suite remains 85/90. Original journeys matched 15/21 strict and 21/21 consistency checks. Separate v2 expectations matched 21/21. Policy, documents and report benchmarks passed 54/54, 48/48 and 40/40. All 656 backend and 46 frontend tests passed, along with frontend build, lint and both dependency checks. No new dependencies, model downloads or live Groq calls.

See [speech reliability](SPEECH_RELIABILITY.md) for screenshots, metrics, reproduction steps and limitations and [interactive demo](INTERACTIVE_DEMO.md) for the six historical discrepancies.

## Step 19.6 — Local multilingual speech benchmark and guided comparison

Added a loopback-only [speech test](http://127.0.0.1:5173/speech-test), speech analytics in the existing benchmark tab, explicit model reporting, configurable fallback and an optional same-recording Hindi retry with Small. Extended deterministic handling of spoken school terms, documents and short answers. Production access rules and normal chat isolation remain in place.

Ran 416 paired local decodes across two models and 121 additional Base checks. The 70 source clips include 60 synthetic and ten public FLEURS recordings. Kept Base for responsiveness. Small reduced forced-Hindi script errors but both missed all 12 labeled Hindi numbers. One supplementary wall-clock interruption is flagged. No physical microphone or human Hinglish test was performed. The Small snapshot and evaluation-only Piper installation stay outside Git. No paid service or live Groq calls.

Edge matched typed state on all eight reviewed synthetic voice turns with two edited drafts. The income correction changed Pathway A at 4/5 to Pathway B at 3/5 after confirmation. The updated PDF and approval boundary passed. Desktop and mobile views, earlier Edge and Chrome journeys, speech routing and nine synthetic print examples passed.

680 backend and 48 frontend tests passed, along with production build, lint, pip check and npm dependency checks. Multilingual regression matched 120/120 including the frozen cases. Original Step 19.3 remained 15/21 strict with one confirmation and five readiness differences. Consistency and revised expectations each matched 21/21. Policy, document and report suites matched 54/54, 48/48 and 40/40.

See [speech benchmark](SPEECH_BENCHMARK.md) for results, scripts, attribution, reproduction, screenshots and limitations.

## Step 19.7A — Indian currency normalization and income extraction

Reproduced the dropped Rs. prefix and a zero from the final 000 in a mixed-separator synthetic transcript. Comma-only dollar plus rupees reproduced a silent currency assumption. Added full-token validation, proposal-only currency clarification, correction handling, consent-based session recovery and lab diagnostics.

All 150 synthetic numerical cases matched, including 30 held out. The 537 stored decodes had unchanged numerical hits and lower critical F1 after unsafe partial values were withheld. See [currency normalization](CURRENCY_NORMALIZATION.md) for counts, limitations and screenshots.

752 backend and 48 frontend tests passed. Build, lint, pip check, npm dependency checks, Edge A–J, lab, evaluation dashboard and corrected PDF passed. Semantic checks matched 85/90. Original journeys matched 15/21 strict, 21/21 consistency and 21/21 revised. Multilingual, policy, document and report checks matched 120/120, 54/54, 48/48 and 40/40. No Whisper changes, model downloads or Groq calls.

## Step 19.7B — Indian speech benchmarking, partial

Both official AI4Bharat assets returned HTTP 401. No consent was granted or custom model code run. Completed 112 new Whisper trials and 61 isolated Vosk trials. The paired corpus contains 90 recordings. Vosk Hindi recovered 15/16 numbers and 0/3 negative document states. Keep Base as the default and Vosk optional in development. See [measurements, dependencies, reproduction and screenshots](INDIAN_SPEECH_BENCHMARK.md).

Chrome desktop and mobile analytics and Edge's three-model comparison passed. All eight reviewed demo turns matched typed state with two edited drafts. The revised PDF, human review and approval boundary were verified. 767 backend and 49 frontend tests passed, along with production build, lint, pip check and npm dependency checks. Currency 150/150, multilingual 120/120, policy 54/54, documents 48/48 and reports 40/40. Historical semantic 85/90, original journeys 15/21 strict and 21/21 consistent, revised 21/21. No live provider calls or paid service usage.

## Step 19.7B — authorized IndicConformer comparison

Installed both pinned AI4Bharat snapshots outside the repository and verified the downloaded files. The [paired benchmark](INDIAN_SPEECH_BENCHMARK.md) covers 487 new inference calls and seven local decoder choices. Hindi-only RNN-T had the lowest raw WER on five FLEURS recordings. Multilingual 600M RNN-T recovered 16/16 Hindi and 15/17 mixed numeric targets. Explicit Hindi and Hinglish can use this model in development. English and automatic recognition stay on Whisper. Production keeps the existing defaults.

The new extraction rules support Hindi-script English loanwords and preserve the approval boundary. An approval-intent correction followed inspection of a held mixed prompt. The report separates its earlier and revised scores. The mixed results still miss all three labeled income periods.

791 backend tests passed with the real local E5 integration and 51 frontend tests passed. These include the 816 previous tests and 26 regressions. Production build, lint, dependency checks, 150 currency cases and nine Chrome print examples passed. The semantic suite matched 85/90, including 27/30 frozen prompts. Across 112 turns the original journey suite matched 15/21 strict and 21/21 consistency checks. Revised expectations matched 21/21. Multilingual text matched 120/120, policy 54/54, documents 48/48 and reports 40/40. No live Groq calls or paid inference.

Chrome checked the full and mobile comparison dashboard. Edge verified the seven-decoder speech lab, a Hinglish negative document statement, the eight-turn reviewed demo and its corrected PDF. Two edits were required. The earlier A–J currency workflows passed again. See the [browser evidence](../evaluation/step19_7b_browser.json).

## Step 19.7C — context, conversation and reviewed speech

Reproduced the unpunctuated Roman paragraph at b3dc2dd in Chrome. The percentage was misclassified as a goal and two class mentions competed for the current slot. The contextual parser now preserves Class 11, Class 10, 78% and annual family income of ₹1,50,000. Pathway A follows confirmation. A corrected ₹4,20,000 selects B after confirmation. Document aliases and negation, voice append and undo, per-turn policy reuse and evidence traversal were updated. An intermediate semantic check fell to 84/90 because an unrelated speaker age entered student memory. Scoping that field restored 85/90 without changing expectations.

The 180-case replay improved from 105 to 167 and then 169 matches. Frozen results were 27/45, 34/45 and 34/45. Multi-turn results reached 48/51. Local synthetic negative-document recordings matched 7/8 after Roman conversion. See [methods, results, latency and limitations](CONTEXTUAL_INTELLIGENCE.md) and [browser evidence](step19-7c/).

829 backend tests, including real local E5, and 53 frontend tests passed. Production build, lint, pip check, npm dependency checks, Chrome and Edge A/B reports, nine print examples, speech lab and dashboard passed. Currency 150/150, multilingual 120/120, semantic 85/90, policy 54/54, documents 48/48 and reports 40/40. Original journeys matched 15/21 strict and 21/21 consistency, revised journeys 21/21. No model downloads, paid usage, external audio uploads or live Groq requests. Physical microphone testing remains with the user.

## Step 19.7D · Short-answer recovery

Added localized, server-validated suggestions, selective manual English retry, enrollment clarification, document recovery and dashboard evidence. The 150 text checks improved from 61 to 121 matches, with 16/45 held out. Synthetic RNN-T gave 8/20 direct answers and scripted buttons raised that to 18/20. All 855 backend and 58 frontend tests passed, including local E5. Lint, build, dependency checks and nine print samples passed. Historical checks matched 85/90 semantic, 120/120 multilingual, 150/150 currency, 54/54 policy, 48/48 document, 40/40 report and 169/180 contextual cases. Original strict journeys remain 15/21, consistency and revised expectations 21/21. Cached 19.7B paired results matched all 71 groups. Rescoring 19.6 with the current scorer changed some normalized character and entity rates. Historical artifacts are unchanged. No paid inference, live Groq calls, model downloads or physical microphone use. See [methods, results and limitations](CONVERSATION_RECOVERY.md).

## Step 19.7E · Citizen preparation

The original transcript showed seven report fields before integration and eight afterward. The citizen benchmark matched 111/120, including 30/36 frozen cases. The demo matched 114/120 with 117 pairs agreeing. All 36 citizen integration journeys passed. Chrome and Edge verified correction to ₹4,20,000, persistence and print. All 885 backend and 63 frontend tests passed, with zero failures or skips. Build, lint and dependency checks passed. Historical checks matched 85/90 semantic, 120/120 multilingual, 150/150 currency, 54/54 policy, 48/48 document and 40/40 report cases, plus nine print examples. Strict journeys remained 15/21 and revised journeys 21/21. Context remained 169/180. Recovery remained 121/150 and 16/45 frozen with 36/36 journeys. Cached speech rescoring matched 71/71 Step 19.7B groups. Fourteen of 122 older 19.6 groups differed with the current scorer. No historical artifacts changed. No paid services or live Groq calls. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).

## Step 19.7F · Verified public scholarship preparation

Replayed the reported Hinglish follow-up on the original site. Chrome repeated the initial summary at the baseline. In the explicit public mode, the site recognizes the discovery intent and asks about West Bengal domicile and academic year. A reviewed SVMCM record covers the published 2025–26 higher-secondary fresh route. The current window is unverified. The original comparison, document observation and corrected annual family income appear in the case file with official links. Separate competition and fictional authorization remain in place.

The numeric matrix passed 150/150 comparisons. The candidate workflow passed 40/40 scripted five-turn journeys across 200 turns. Follow-up classification passed 30/30 frozen synthetic prompts. This falls below the requested 60 frozen utterances and does not establish performance on independent recordings. The new feature does not implement national candidate matching, multi-scheme ranking or the full applicable public document requirements engine. The organizer pack is still absent.

All 888 backend and 63 frontend tests passed. Lint, build and dependency checks passed. Chrome and Edge produced two-page corrected PDFs and opened the demo, speech test and evaluation routes. A separate Chrome fake-device check decoded three cached synthetic clips locally. No live Groq requests or model downloads. See [walkthrough and commands](SERVICE_DISCOVERY.md), [official sources](OFFICIAL_KNOWLEDGE_SOURCES.md), [audit](PRODUCT_PROMISE_AUDIT.md) and [browser results](../evaluation/step19_7f_browser_results.json).

## Step 19.7F.1 · Safe scholarship follow-ups and citizen case file

Started at 9dadce0 on main. Reproduced incorrect possession, certainty routing, beneficiary carryover and ignored receipt and renewal reports. Prioritized clarification, status changes and refusal. Added versioned source-backed conditions and observations shared by the citizen card, validated report, speech and print. Isolated owner-bound saved records by service mode. Public catalog .2 records the past fresh student deadline. The current window remains unverified.

A full rerun caught a regression in the existing optional enrollment confirmation. Restricting the new handler to active discovery restored the Yes option. Final results were 910 backend and 64 frontend tests passing, including cached E5, plus dependency checks, lint and build. Public regression replay passed 40/40 journeys. The first frozen English run missed 3/20 and the final replay passed 20/20 after fixes. The no-pack checks measure isolation. All inputs were synthetic. No independent labeling or official evaluation occurred.

Chrome and Edge retained the missing proof through correction and generated linked reports in three languages. The guarded demo switched A to B. The public server remained on disposable storage. No spend, model downloads or live Groq requests. See [walkthrough, limitations and reproduction](step19-7f1/README.md) and [source inventory](OFFICIAL_KNOWLEDGE_SOURCES.md).

## Step 19.7F.2 · Contextual understanding and document reliability

Started at decb8a0. Five failing HTTP tests reproduced future expiry reversal, renewal negation, two proof reports, a sibling inquiry and an incorrect authority refusal. Added clause-scoped observations, self-reported validity, student clarification and catalog-derived deadline text. The .4 release withholds an unconfirmed closing date. The original source record and benchmarks remain available.

The final suite passed 926 backend and 64 frontend tests with lint, build and dependency checks. First results were 116/120 development, 60/60 held and 38/40 journey endpoints. The final replay passed all endpoints after correcting ISO date handling. An additional helper-reference check exposed a profile interruption, now covered by a regression. No independent human review. Both browsers printed linked reports in three languages. [Detailed evidence and limitations](step19-7f2/README.md).

## 2026-12-24 · Pre-19.8 live citizen repair

Replayed the [recorded audit](pre19-8-audit/README.md) from 55e7c4d. Added explicit pauses for ambiguous recipients and academic-year inquiries, India-calendar expiry checks, scoped document interpretation, route explanations and practical referrals. Preserved reply language separately from the interface. Suppressed historical cards during pending turns and stopped active playback on submit. Rebuilt Vite's development optimizer cache without dependency changes. Step 19.8 remains pending.

## Step 19.8 · Reliability and generalization

Started at 27ba7d2. Froze the same-author evaluation, repaired applicant and cycle handling and improved mobile action navigation. Both versions passed 90/90 held messages. See the [walkthrough](step19-8/README.md) and [failed turns](step19-8/failures.md).

## Step 19.8.1 · Student records and interrupted journeys

On 24 December 2026 the baseline was 483cafdd. Added a pending public marks correction, localized choices, saved-state restoration and suppression of affected report and spoken comparisons. Hindi alternatives now give a historical-scope referral. Skipped application routes can be revisited explicitly.

The original scorer moved from 32 to 36 complete journeys out of 51. It still records 27 failed turns. The same-author supplemental rubric reached 24/24 with no independent reviewers. Backend 981/981 and frontend 64/64 passed. Chrome and Edge covered save, restart, correction, stale choices, cancellation, separate applicants, expiry and printing. Hindi PDF extraction varies by reader. Keep supervised testing status. See the [evidence and limitations](step19-8-1/README.md), [failure ledger](step19-8-1/ledger.md) and [commands](step19-8-1/reproduce.md).

## Step 19.8.2 · Hypothetical scores and interruptions

Started from 53bf30f. Reproduced changes to a daughter's result on both the public site and local HTTP. The backend now checks whether the user asserted an actual result, requires a contextual ownership answer, accepts polite cancellation and processes document observations without resolving the score proposal. Added coverage for mixed document observations, saved restart, keyboard selection and independent review tasks.

The frozen 40-case matrix moved from 16 to 40 complete conversations and from 41 to 65 successful turns. The earlier 36/51 complete journeys and 393/420 turns were unchanged. No independent reviews were performed. Continue supervised testing. See [measurements](step19-8-2/README.md), [exceptions](step19-8-2/ledger.md) and [reproduction](step19-8-2/reproduce.md).

## Step 19.9 · Public certificate clarification

Started from d6944fa. Reproduced substring matches and stale route choices on the original citizen site in Chrome and Edge. Added token boundaries, a minimal saved clarification stage, explicit missing-proof confirmation and separate status selection after identity-only confirmation. The editable transcript and historical speech runner are unchanged.

The same-author typed matrix improved from 28/66 to 66/66 complete. Eight unintended first-turn assignments fell to zero. The sequential synthetic voice attempt remained 0/1 complete. A separate typed setup followed by unedited hi05 and one confirmation reached the specific missing-certificate referral. No independent reviewer took part. Keep supervised testing. See the [report](step19-9/README.md), [ledger](step19-9/ledger.md), [reproduction guide](step19-9/reproduce.md) and [review tasks](step19-9/review.md).

## Step 19.9.1 · Spoken income and interrupted answers

Started from c9a47ff on main. Reproduced a repeated request for digits on the citizen site and through the public workflow. Scoped a possible income homophone to a separate, consent-resumable draft. Added explicit confirmation, component questions, revision-bound options and a return path from proof clarification. The original recognition models, public catalog, competition pack rules and frontend input remain unchanged.

The [paired evidence](step19-9-1/README.md) records 18/36 → 35/36 same-author cases, 1,037 backend tests and 64 frontend tests. The five-clip stream remains incomplete. The [ledger](step19-9-1/ledger.md) retains disagreement on the scholarship-amount card and earlier journey failures. No independent review or deployment. Supervised testing only.

## Step 19.9.2 · Multilingual citizen review with optional Groq interpretation

Started at ff9a250. Reproduced the punctuation-free synthetic paragraph on the original site and preserved local behavior. Added a separate public interpretation branch before short-answer routing. The provider contract supplies proposed intents, values, evidence and operations. Confirmation, provenance, sources, advice and report rendering remain local. A persistent attempt ledger, independent server and session controls, and a reviewed synthetic inventory restrict access.

The [paired evaluation](step19-9-2/README.md) measured 15/48 exact fields locally and 48/48 proposed and confirmed with controlled fake responses. No live requests were authorized by the available plan evidence. The archived trace-stage integration failure and the first two frontend label failures are recorded in the [ledger](step19-9-2/ledger.md). Final offline suites passed 1,085 backend and 66 frontend checks. No independent participants. Continue supervised testing only.

## Step 19.9.2 · Supervised live follow-up

Closed the legacy HTTP inference branch. Tested the original Hinglish case through the citizen site on the owner-confirmed Groq Free plan. Two rejected profiles stayed out of the report. After adding local numeric readings, the third proposal confirmed all eight facts plus missing proof. The fourth correctly extracted replacement income but mislabeled the intent. The local confirmation and before/after PDF checks passed. Four attempts used 4,446 tokens with zero automatic retries and ₹0 added cost. [Results, scope and limitations](step19-9-2/README.md#live-follow-up-on-the-original-website).

## Step 19.9.3 · Supervised transfer trial

Three frozen live paragraphs matched all profile values. Incomplete evidence rejected English and Hinglish safely. Hindi reached confirmation and school guidance. Seven cumulative reservations used, one reserved for the owner. Added a browser-bound pilot launcher, status, consent and an editable approved example. [Results](step19-9-3/README.md) · [Manual workflow](step19-9-3/manual.md).

## Step 19.10 · Supervised voice and reviewed synthetic drafts

Forced Hindi Whisper fallback for Hinglish, enabled the cached Indic route at startup and retained raw recognition alongside retry results. Added expiring owner approval and bounded same-clause evidence checks. The fixed clip stream remains incomplete. The assisted rerun confirmed eight facts. Two of four typed Groq inputs completed, with both English outputs rejected by the provider. Eleven cumulative reservations remain recorded and eight are available for the owner at launch. [Evidence](step19-10/README.md) · [Failures and limits](step19-10/ledger.md) · [Manual trial](step19-10/manual.md).
