# Step 13 — one controlled turn at a time

LangGraph 1.3.5 coordinates existing functions, not a team of autonomous agents.
A node is a processing step. An edge says which step runs next; conditional
edges select one destination based on the shared state. The same compiled
StateGraph is reused. There are eight processing nodes, START and END, and 18
edges. A turn has at most seven processing steps. No edge returns to a question
without a new request. The recursion limit is 12 as an additional guard.

```mermaid
flowchart TD
  S([START]) --> I[initialize]
  I -->|new input| E[extract]
  I -->|context answer| M[merge]
  I -->|repeat or unclear| R[respond]
  I -->|boundary or summary| F[finalize]
  E --> M
  E -->|greeting or refusal| F
  M -->|conflict| F
  M --> K[knowledge]
  M --> R
  K -->|inquiry| T[retrieve]
  K --> Q[question]
  K -->|choose service or unavailable| F
  T -->|collection| Q
  T -->|document or fallback| F
  Q --> F
  R --> F
  F --> Z([END])
```

## State and conversation

[Workflow](../backend/workflow/service.py) opens an owner-bound transaction,
constructs a fresh Pydantic Turn from a detached Session snapshot, runs the graph
and saves only Session fields on success. [State](../backend/workflow/state.py)
separates UUID, turn number, language, stages, intents, service selection, facts,
confirmation/uncertainty sets, per-field turn provenance, conflicts, corrections,
document states, pending prompt, field queues, compact references, version and
workflow status from temporary input, response, classification route and diagnostics.
The latest focused prompt may include structured values; no message history,
audio, credentials, provider reasoning or full source passages are saved.
The internal trace records only node names, branches, stages, field names,
source IDs, methods, duration and error category. LangSmith tracing is disabled
around execution. Never log raw turns or browser bindings.

```mermaid
sequenceDiagram
  participant U as Synthetic user
  participant W as Workflow
  participant S as Session
  U->>W: My son studies in Class 11.
  W->>S: Save class and pending annual family income
  W->>U: What is the approximate annual family income?
  U->>W: ढाई लाख
  W->>S: Save 250000, family, annual
  W->>U: विद्यार्थी ने पिछली परीक्षा में कितने प्रतिशत अंक प्राप्त किए?
  U->>W: 78
  W->>S: Save 78 percent, retain prior facts
  W->>U: Student enrolled hai, apply kar raha hai ya guardian ki care mein hai?
```

The diagram omits the visible fictional demo prefix. A bare number with no
field is not income. Short replies use the existing Indian-number normalizer;
a document question accepts yes/no, whereas a conflict confirmation applies
only its pending proposal. A changed amount without explicit correction stays
pending; an explicit correction replaces that field, keeps unrelated facts
and drops dependent rule references. Income scope is checked separately.
A different beneficiary requires confirmation to start fresh; other details
from that switch request must then be restated. Unknown or skipped fields are
deferred rather than treated as satisfied. Explicit repeat replays the prompt.
Language choice affects the next reply, not the fact store.

## Safety and knowledge

The existing authority check precedes extraction. The existing hybrid extractor
and templates handle full messages. Public ambiguous input can use one Groq
intent call with retries disabled, never one call per node. The local runner
disables provider access even if credentials are configured. The response route
distinguishes provider inference, deterministic processing, contextual processing,
technical fallback and development demo. The public API retains is_mock for
compatibility: only genuine semantic provider inference is marked non-mock.

Normal chat cannot select the demo. It can confirm, correct or summarize
volunteered facts (try “summary”), and states the approved-information boundary.
The first public greeting retains the existing exact localized template.
Service-specific collection requires an explicitly constructed development
workflow with the bundled demo, or a validated non-fictional approved pack
in normal mode. No public flag enables development. Missing approved packs
fail closed. Pack identity/version changes discard stale scoped state.
No approved pack has been supplied; future approved terminology and field
mappings need review before deployment.

The shared Step 11 graph is read only. Active service choices are explicit;
neither a service choice nor a graph edge is an eligibility result. Mandatory
unconditional requirements drive one question at a time using localized pack
prompts and Hinglish wording. Conditional fields are deferred. A summary is
not a decision. Document inquiries use scoped graph candidates with linked
sources, not a mandatory checklist. Step 12 retrieval runs off the event loop
for inquiries, with configured top K, intent and facts. Compact citations are
checked for service, version, pack and mode. Mismatch requests review; failure
does not invent a response. Insufficient evidence does not authorize advice;
an education intake can still ask a directly sourced requirement question.
This is not a semantic contradiction detector or a policy engine.

## HTTP and memory

POST /api/v1/chat keeps the original body and response fields and adds
processing_route, response_type and clarification_required. A null ID creates
a UUID. For legacy clients an unused supplied UUID can start an empty session.
The React client supplies a separate random per-page binding via Authorization:
Session followed by a UUIDv4. Cookie-capable clients without the header receive
an HttpOnly, SameSite=Strict session cookie. The repository stores a digest,
not the binding. Use HTTPS outside local development. Possession of the session
UUID alone does not grant access. These are local bearer credentials, not
production authentication or protection against a compromised browser.

POST /api/v1/chat/reset takes a session_id; null clears the caller's sessions
(including an initial request before the UUID returns). Restart rotates the
binding, aborts the active request, ignores stale UI completions and requests
server deletion. If offline, abandoned state expires. Per-session asyncio locks
serialize writers. Reset removes the entry even during inference; both queued
and finishing writers verify identity. Retired IDs are bounded to twice capacity.
Expired, retired or foreign sessions return 409; restart to obtain a fresh ID.
No old facts can be restored from a retired ID.

Defaults: SESSION_MAX_COUNT=256, SESSION_TIMEOUT_SECONDS=1800,
WORKFLOW_TOP_K=3. Idle expiry is checked on access and swept at most every
60 seconds. Capacity evicts the least recently touched idle entry, never a
busy one. The latest 16 field changes are retained, not a transcript. A
single process and event loop are required; workers do not share locks or RAM.
Restarting the server loses memory. No SQLite or external checkpointer.

## Offline evaluation

Run `python -m evaluation.run_step13_workflow_demo` from the root in bundled
demo mode. The [sanitized traces](../evaluation/step13_workflow_results.json)
contain 25 turns across 12 scripted conversations (25/12 = 2.08 turns each).
The collection conversation explicitly selects Pathway A; other targeted cases
preselect it. The classifier is deterministic offline. Real local E5, BM25 and
graph retrieval ran on the document inquiry. Separate pytest cases mock provider
success and timeout; neither counts toward these synthetic checks.

| Observation | Count |
|---|---:|
| Pathway selection | 1/1 |
| Prior facts retained | 7/7 |
| Context answers | 4/4 |
| Correction | 1/1 |
| Language transitions | 2/2 |
| Missing-field checks | 6/6 |
| Conflict clarification and resolution | 2/2 |
| Missing document | 1/1 |
| Isolation and reset | 3/3 |
| Appropriate refusal | 1/1 |
| Completed targeted intake | 1/1 |
| Same pending field after an answer or deferral | 0/8 |

Repetition counts only the eight designated question-answer transitions, not
off-topic interruptions or corrections that leave the previous question open.
The small, authored scenarios cannot establish production accuracy.

Mean 329.42 ms, median 2.785 ms, maximum 8146.18 ms including the first CPU
embedding load. The other 24 turns averaged 3.73 ms. Only one retrieval turn
was measured, so this is not a warm semantic latency benchmark. See
[Step 12](HYBRID_RETRIEVAL.md) for the separate warm-cost study.

## Complexity and limits

Workflow construction including compilation measured 2.095 ms (median of five
batches of ten). Graph wiring scales with nodes plus edges, excluding framework
validation. A sample multi-fact session serialized to 1,320 UTF-8 bytes in
memory; Python objects and locks add overhead. No snapshot file is written.
UUID dictionary lookup is expected O(1); expiry and eviction scan O(S) sessions.
Snapshot copying is linear in retained state; merging F incoming fields is
expected O(F) with bounded correction history. Selection scans R requirements
plus referenced sources. Per turn add the executed node costs, text extraction,
any graph queries, optional provider latency and optional retrieval. Semantic
inference adds encoder cost plus vector scoring; no embeddings for simple
confirmations. Overall session storage scales with S times bounded per-session
facts, prompts, references, documents and corrections.

Step 14 could consume confirmed, correctly scoped facts and versioned rule
definitions after collection, return unresolved dependencies for clarification
and attach citations to deterministic outcomes. This step executes no policy,
readiness scoring, PDF generation or official decisions.

## Step 19.7C

A confirmed income can select a candidate only after direct evidence checks. The assessment from that comparison can be reused for that turn. It never enters the session snapshot. On correction, the report is rebuilt from the new state. See [method, measurements and limitations](CONTEXTUAL_INTELLIGENCE.md).

## Step 19.7D · Short-answer recovery

The workflow validates structured selections against the latest turn before parsing canonical text. A temporary transaction or stored revision check protects against replay. Clarifications retain the pending question, and unresolved enrollment can be deferred. See [methods, results and limitations](CONVERSATION_RECOVERY.md).

## Step 19.7E · Citizen preparation

The citizen knowledge gate can return a personal fact review without service discovery or policy evaluation. A separate preparation handler accepts validated choices and preserves contextual confirmations. The interactive workflow keeps its fictional retrieval and assessment branches. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).
