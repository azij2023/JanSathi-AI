# Step 16 — Opt-in application progress

A temporary conversation stays in the existing in-memory session store. **Save progress** asks for consent to keep structured information on the local FastAPI server. After the first successful save, SQLite owns the session. A return visit starts with an empty conversation. **Saved applications** lists the same browser profile's active saves. Resume shows a fresh summary and a question. Chat history and recordings are never replayed.

The default saved lifetime is seven days from the initial save. This is a configurable prototype choice. The project has no organizer-approved policy pack. The normal workflow cannot resume fictional applications.

## Running locally

Run from the repository root in PowerShell with the existing Python 3.11 environment and frontend dependencies. These commands disable provider access and use only cached models for the checks.

```powershell
$py = ".\backend\.venv\Scripts\python.exe"
$env:GROQ_API_KEY = " "
$env:HF_HUB_OFFLINE = "1"
& $py -m backend.database.migrations
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal, use the configured loopback origin.

```powershell
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Visit `http://127.0.0.1:5173`. Send a synthetic fact, choose Save progress and accept the explanation. Start another conversation or restart both processes. Use the same browser profile and hostname, open Saved applications, resume, correct a fact and then delete the test application. Development-only fictional assessment exercises belong in the offline demo.

### Configuration

[Settings](../backend/config.py) read the environment and local ignored `backend/.env`. Relative database paths resolve against the project root. The frontend directory is rejected. Keep the database outside all served or synchronized directories.

| Setting | Default | Behavior |
|---|---|---|
| DATABASE_PATH | backend/data/jansathi.db | Parent directory created on initialization |
| PERSISTENCE_ENABLED | true | Enables saved workflows. Temporary remains the default |
| SAVED_SESSION_RETENTION_DAYS | 7 | Fixed from the initial save, in UTC |
| TEMP_SESSION_TIMEOUT_MINUTES | 30 | Overrides legacy SESSION_TIMEOUT_SECONDS when explicitly set |
| DATABASE_BUSY_TIMEOUT_MS | 5000 | Connection wait for SQLite locks |

The existing temporary maximum remains 256 sessions. Changing configuration requires restarting the server. Disabling persistence leaves existing files untouched and suspends saved-session cleanup. Reenable it to resume cleanup.

## Storage model

```mermaid
erDiagram
  SESSIONS ||--o{ CITIZEN_FACTS : owns
  SESSIONS ||--o{ DOCUMENT_OBSERVATIONS : owns
  SESSIONS ||--o{ REQUIREMENT_ASSESSMENTS : owns
  SESSIONS ||--o{ READINESS_SNAPSHOTS : owns
  SESSIONS ||--o{ WORKFLOW_EVENTS : owns
  SESSIONS {
    text session_id PK
    text owner_reference
    text scope
    integer revision
    text expires_at
  }
  CITIZEN_FACTS {
    text session_id PK,FK
    text field PK
    text value_json
  }
  DOCUMENT_OBSERVATIONS {
    text session_id PK,FK
    text document_id PK
    text status
  }
  REQUIREMENT_ASSESSMENTS {
    text session_id PK,FK
    text requirement_id PK
    text status
  }
  READINESS_SNAPSHOTS {
    text session_id PK,FK
    text metric PK
    integer numerator
    integer denominator
  }
  WORKFLOW_EVENTS {
    text session_id PK,FK
    integer revision PK
    text event_type
  }
  SCHEMA_MIGRATIONS {
    integer version PK
    text applied_at
  }
```

[The two migrations](../backend/database/migrations.py) are the authoritative SQL. All five child tables reference `sessions.session_id` with `ON DELETE CASCADE`. Names below match the stored columns.

| Table | Primary key | Remaining columns |
|---|---|---|
| sessions | session_id | owner_reference, scope, consent, preferred_language, selected_service_id, current_stage, previous_stage, workflow_status, pending_field, knowledge_pack_id, knowledge_version, knowledge_mode, workflow_schema_version, revision, created_at, updated_at, expires_at, context_json |
| citizen_facts | session_id, field | value_json, confirmed, source_turn |
| document_observations | session_id, document_id | name, status, conflicting_status, confirmed, updated_at |
| requirement_assessments | session_id, requirement_id | applicability, status, rule_ids, exception_ids, source_ids, assessed_at |
| readiness_snapshots | session_id, metric | numerator, denominator, unresolved, status, assessed_at |
| workflow_events | session_id, revision | event_type, occurred_at, stage, changed_fields, knowledge_version, route, outcome |
| schema_migrations | version | applied_at |

**Indexes.** `owned_recent(owner_reference, scope, updated_at DESC)` supports each owner's list. `expiry(expires_at)` supports cleanup. SQLite indexes primary keys and the document uniqueness constraint on `(session_id, name)`. Child keys begin with the session ID for focused reads and cascading deletes.

**Normalization.** Each fact, observation, requirement and metric has one current row for its parent. The parent carries shared knowledge metadata. Independent updates cannot accidentally create duplicate task counts. Nested confirmation fields, conflicts, uncertainty, deferrals, current and previous intent, and turn number use compact validated JSON. Missing facts use absent rows. Integer zero, floating point values, booleans, Unicode and tagged decimal strings retain their types. Invalid nulls, unsupported workflow versions and malformed continuation data fail closed.

**Observation and assessment boundaries.** Service-scoped documents use the validated document ID. General mentions without a pack use the deterministic canonical name as their key. The confirmation flag describes the self-report only. Unchanged reports retain their prior update time. Derived rows contain identifiers, statuses, counts and timestamps. The four metrics remain separate. The repository discards stored conclusions when reading a session. No citations' source wording, historic correction values or full checklist objects are serialized.

## Transactions and lifecycle

```mermaid
sequenceDiagram
  participant B as Authorized browser
  participant W as Workflow service
  participant M as Temporary memory
  participant D as SQLite repository
  B->>W: Ordinary chat
  W->>M: Commit temporary turn
  B->>W: Save with explicit consent
  W->>M: Lock current entry and check owner
  W->>D: Insert parent, children and event atomically
  W->>M: Retire entry on success
  B->>W: Resume after restart
  W->>D: Read owned unexpired state
  W->>W: Validate scope and recalculate from observations
  W->>D: Replace derived rows if revision matches
  W-->>B: Summary, question, language and revision
  B->>W: Answer with expected revision
  W->>W: Run bounded LangGraph turn
  W->>D: Commit completed turn if still current
  B->>W: Delete saved application
  W->>D: Delete owned parent and cascade
```

* [Connections](../backend/database/connection.py) open per operation on the calling worker. The API uses `asyncio.to_thread` for blocking repository work. Each connection enables foreign keys. WAL permits readers during writes. SQLite still serializes writers. A read transaction sees one consistent snapshot. Writes start with `BEGIN IMMEDIATE`, use bound parameters, commit together or roll back, and close the connection.
* [Workflow](../backend/workflow/service.py) holds the temporary session's existing lock through initial save. The database transaction writes the latest completed state once. A failure leaves the temporary conversation intact. Saved turns use detached validated snapshots, with no cached saved copy or lock held across inference. Saving again requires a revision-checked update. A stale, expired or deleted session cannot be recreated by an update. No workflow node performs database I/O.
* [Restoration](../backend/workflow/restoration.py) regenerates prompts from the pending field and current context. Direct citizen confirmations, conflict questions and active document questions can resume. A public conversation with no pending prompt asks what to add or correct. Summaries are labelled as saved progress and are excluded from automatic speech. A different valid pack version triggers fresh assessment. Only compatible report IDs carry over. If the pack or selected service is unavailable, derived rows are cleared and structured information retained. A new contextual answer against changed policy requires resuming first.
* A reset discards a temporary conversation. A saved reset detaches the browser's active view and increments the matching revision to invalidate delayed writes. The application remains available. Concurrent tabs must resume again after a conflicting update. The frontend aborts pending requests and checks a generation counter to ignore delayed responses. Legacy clients may start an empty temporary conversation with an unused supplied UUID. Doing so cannot retrieve stored data or automatically save progress.
* The latest four readiness rows and requirement rows replace the previous snapshot. A minimal event records a save, resume or completed turn, stage, changed field names, UTC time, route, knowledge version and outcome. The event history is scoped to the session. It has no income values, credentials, raw messages, audio, reasoning or prompts. It is not a complete immutable audit trail.

### API and browser ownership

| Method and path | Behavior |
|---|---|
| POST /api/v1/chat | Existing response body. Saved requests include integer `revision` and receive `X-Session-Revision` |
| POST /api/v1/sessions/{session_id}/save | Requires JSON `{"consent":true}` and ownership of a completed temporary session |
| GET /api/v1/sessions | Enabled flag, configured retention and own active saves only. Each entry includes ID, language, update time, expiry and revision |
| POST /api/v1/sessions/{session_id}/resume | Regenerate a continuation summary and question. Return the next revision |
| DELETE /api/v1/sessions/{session_id} | Owner-scoped idempotent removal, 204 even when absent or foreign |
| POST /api/v1/chat/reset | Clear temporary state or detach the supplied saved revision |

The server issues a random UUIDv4 bearer cookie on chat. Only its SHA-256 digest reaches the repository. The cookie is HttpOnly and SameSite Strict, with Secure on HTTPS. A successful save sets a persistent lifetime covering the configured retention. A new save can extend the cookie lifetime while earlier applications retain their original database deadlines. Existing clients can still send `Authorization: Session <uuid4>` instead. Credentials never appear in application URLs. State-changing browser requests reject foreign origins and cross-site fetches. CORS permits credentialed requests from the two configured development origins. The React client matches loopback hostnames so the cookie remains same-site across ports.

A session UUID is a lookup key. Reading or writing requires the matching owner and workflow scope. Public and fictional repositories use separate scopes. Neither the chat body nor a resume request can select demo mode. Missing, expired and foreign saves produce the same 404 on resume. Stale revisions and unreadable state return 409. Invalid UUIDs or consent return 422. Storage errors use generic responses.

**Shared-device warning.** Anyone able to use the same authorized browser profile may access its saved applications. Clearing cookies, switching profiles or changing hostnames can lose access. This prototype has no account recovery, production identity verification or encryption at rest. Use synthetic data locally. Explicitly labelled document and account numbers are screened before extraction. Unlabelled numbers can be ambiguous, so never enter identifiers. There are no fields for identity numbers, account numbers, uploads, transcripts or recordings. Avoid access logs containing session paths and keep server files private.

### Retention, deletion and migration safety

Every owned load, list and update enforces `expires_at > now`. A background sweep normally checks at most a minute apart while FastAPI runs. Manual deletion cascades to all five dependent tables. The UI clears expired or deleted active state. Another tab may still display previously rendered content until its next request, expiry check or reload. SQLite pages, WAL, journals, OS snapshots and backups can retain bytes after logical deletion. Physical erasure is not guaranteed.

Initialization is lazy on first repository access or explicit via the migration command. Version 1 creates sessions, facts and observations. Version 2 adds derived rows and audit events. The ledger records each applied migration once. Initialization validates the version sequence and rejects unknown existing databases or future versions. Migration failures roll back. Never delete a populated database as an upgrade strategy. Backups require separate private handling and retention.

## Verification and benchmark

```powershell
$py = ".\backend\.venv\Scripts\python.exe"
$env:GROQ_API_KEY = " "
$env:HF_HUB_OFFLINE = "1"
$env:RUN_E5_INTEGRATION = "1"
& $py -m pytest backend/tests -q
& $py -m pip check
& $py -m evaluation.run_step16_persistence_demo
& $py -m evaluation.run_step16_evaluation
Set-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

The complete test run requires the previously provisioned local E5 model. The [demo](../evaluation/run_step16_persistence_demo.py) uses a disposable directory and synthetic data. It restores an enrolled student's four covered proofs out of five, accepts a reported income certificate and saves five out of five. It also checks expiry before cleanup, unauthorized access, deletion, and a change to an isolated pack version. No fictional rules changed in the repository.

The [benchmark](../evaluation/run_step16_evaluation.py) creates disposable groups of synthetic sessions without AI calls. Each has five facts and two reported documents. Create measures UUID and state construction in memory. Save includes the database insert. Load validates a snapshot. Resume includes load, public summary regeneration and a revision write. Update changes one report. Each operation samples every session once, except listing which reads the entire group 20 times. Size includes database sidecars present before deletion. Results reflect one local Windows machine and sequential operations.

Initialization over 20 new files took 31.1394 / 43.4846 ms (median / p95).

| Operation in ms, median / p95 | 10 sessions | 100 sessions | 1,000 sessions |
|---|---:|---:|---:|
| Create state | 0.5158 / 0.7140 | 0.4576 / 0.7149 | 0.4349 / 0.9293 |
| First save | 22.6559 / 24.4246 | 22.3453 / 26.8061 | 20.3591 / 27.6857 |
| List all | 9.7818 / 11.3616 | 12.6177 / 14.9140 | 30.5615 / 59.7988 |
| Validated read | 15.2442 / 18.0326 | 12.5115 / 16.6259 | 13.4367 / 16.3073 |
| Resume | 35.1150 / 53.9504 | 33.7054 / 39.8954 | 33.9119 / 39.8871 |
| Update | 23.0953 / 26.4917 | 20.9123 / 27.2938 | 21.7174 / 26.2357 |
| Delete | 20.2497 / 24.0304 | 17.3803 / 24.2836 | 21.8848 / 26.0217 |
| Bytes before deletion | 77,824 | 327,680 | 2,539,520 |

[Sanitized aggregated results](../evaluation/step16_persistence_results.json) contain timings and sizes only. These measurements do not predict production throughput or multi-user contention.

## Future integration

A PostgreSQL adapter can implement the [repository protocol](../backend/database/repository.py) with pooled connections, native typed columns, versioned migrations and the same owner, expiry and revision predicates. The workflow can retain its validation and consent behavior. SQLite remains suitable for this single-server prototype. It has no distributed locking strategy across application hosts, account recovery or managed backup service.

The [Step 17 report reader](CASE_FILE_GENERATION.md) loads owned, unexpired structured progress and checks the revision again before returning a report. The browser handles PDF printing. The database stores no PDF or case file.

## Step 19.7E · Citizen preparation

Backward-compatible context keys retain the education goal, its confirmation and the names of corrected fields. The save response refreshes question metadata for the new revision. Session listings remain metadata-only. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).
