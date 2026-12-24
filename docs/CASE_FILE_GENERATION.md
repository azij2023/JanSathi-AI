# Step 17 — Service-readiness case files

A case file is a dated snapshot of what a person has shared, what remains unclear and what they can review next. A citizen can print the snapshot without agreeing to save progress. The service never receives the resulting PDF.

**Release boundary.** No organizer-approved information or permission to publish official passages is available. Normal reports show personal preparation details, reported documents and a limitation. Service requirements, evidence and scores remain unassessed. The full examples below use fictional records in a separate development environment. JanSathi AI cannot authenticate a document, submit an application or determine eligibility.

## Architecture

```mermaid
flowchart TD
    A[LangGraph conversation] --> M[Temporary memory]
    A -->|explicit consent| S[SQLite progress]
    M --> G[Browser ownership and expiry checks]
    S --> G
    G --> B[Read-only snapshot builder]
    B --> P[Public preparation report]
    F[Isolated synthetic workflow] --> K[Check graph identity and version]
    K --> R[Step 14 requirement assessments]
    R --> D[Step 15 checklist and four indicators]
    D --> E[Direct graph links and original sources]
    E --> V[Validate localized case file]
    P --> V
    V -->|public only| H[Private JSON API]
    V -->|synthetic only| J[Static development examples]
    H --> U[React report]
    J -->|loopback preview| U
    U --> T[Browser print dialog]
    U --> L[Manual local speech]
```

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Report route
    participant W as Session service
    participant C as Case builder
    B->>A: GET report with browser binding and language
    A->>W: Check owner and load active session
    alt Temporary
        W->>W: Lock and copy existing entry
    else Saved or resumed
        W->>W: Read owned unexpired revision
    end
    W->>C: Project structured facts and observations
    C-->>W: Validated case file with spoken summary
    W->>W: Recheck entry or saved revision
    W-->>A: Current result or unavailable
    A-->>B: Private no-store response
    B->>B: Render, optionally read or print
```

The [report package](../backend/reports/) uses snapshots, templates and existing graph queries. It loads no speech model, performs no retrieval ranking or inference and has no database driver. The [service](../backend/reports/service.py) uses the workflow repository interface. Reading does not insert a session, extend a session lifetime, resume a workflow or update its revision.

### Contract and consistency

[CaseFile v1.0](../backend/reports/schemas.py) is a strict set of named Pydantic records with extra fields forbidden.

| Field | Meaning |
|---|---|
| `metadata` | Schema version, report ID, human case reference, generation time in UTC, output language, service and pack identity, revision, assessment and summary statuses, fictional flag and warning |
| `citizen_information`, `missing_information`, `conflicting_information` | Allowlisted fields with original value, status, approximation flag and competing value where present. Confirmation means confirmation by the citizen. |
| `observations` | General self-reports when no service checklist is authorized |
| `requirements`, `applicable_exceptions` | Requirement ID and localized name, rule conditions, unit, reported and normalized values, original assessment category, localized explanation and applicable exceptions |
| `checklist` | One row per retained obligation with purpose, mandatory flag, applicability, self-report, effective outcome, alternatives, exception IDs, action and citations |
| `readiness` | The four original Step 15 indicators and counts, or null for unavailable assessments |
| `primary_action`, `remaining_actions` | Prioritized next step and other work with evidence links when assessed |
| `mock_application`, `referral` | Non-submittable summary and unresolved review reasons. A mock may still need human review. |
| `evidence`, `authority_disclaimer`, `limitation`, `spoken_summary` | Original numbered sources, authority limits, unavailable information and short speech text |

The reference uses 12 uppercase hexadecimal characters from a domain-separated SHA-256 digest of the session UUID. It is a display label and cannot authorize a read. The report ID incorporates this label, source revision, turn and language. `report_revision` tracks the citizen turn. `source_session_revision` uses the saved revision when available, otherwise the turn number. A resume can change the stored revision without adding a citizen turn. The language parameter changes the view only. Fixed evaluation times make synthetic examples reproducible.

The builder ignores stored evaluations. In an isolated development workflow it checks the service, fictional mode, pack ID and version, then calls [the policy evaluator](../backend/policy/evaluator.py) and [the existing checklist builder](../backend/documents/checklist.py) with scoped observations, conflicts and deferred fields. The alias mapping is shared with LangGraph. A changed version, unknown service or unsupported source produces a limited preparation report. Resume can reassess a compatible changed pack through Step 16. The report reader never repairs the database. A future approved publication path needs explicit source release rules.

[Validation](../backend/reports/validation.py) compares projected assessment statuses, exceptions, reported and effective document states, substitutions, readiness and citation membership with the fresh results. Direct graph traces must match the target's source IDs, active graph metadata and original records. A source reused by multiple rows receives one reference. Sorting source IDs keeps numbering stable for the same source set across languages. References include source title, page, section, original language, passage, version and fictional status. A changed set may renumber references. See the [evidence implementation](../backend/reports/evidence.py).

### Reading a report

Requirements retain all six Step 14 states. They can appear satisfied or unsatisfied, lack information, require clarification, be inapplicable or require human review. A rule with no executable comparison cannot automatically pass. The checklist keeps self-reported availability distinct from fulfilment. Missing, expired, pending, unknown, exempt, human-review and optional rows remain distinguishable. A permitted alternative covers the original obligation once. Confirmed inapplicability removes the row. Confirmed exemptions remain visible.

The [Step 15 definitions](DOCUMENT_INTELLIGENCE.md) apply unchanged. Each indicator preserves its numerator, denominator, unresolved count, status and percentage.

| Indicator | Ratio |
|---|---|
| Information completeness | Known required facts divided by applicable required facts |
| Document readiness | Directly or alternatively covered mandatory obligations divided by applicable mandatory obligations |
| Evidence coverage | Applicable obligations with complete direct evidence divided by applicable obligations |
| Document status completeness | Applicable obligations with resolved citizen information divided by applicable obligations |

Zero denominators show not applicable or not assessed. Unresolved applicability suppresses the percentage and preserves confirmed counts. React formats the supplied percentage to at most one decimal. A provisional report can include individual assessed metrics. There is no composite score or approval probability.

Urgent checklist contradictions and review actions precede policy clarification, missing facts and potentially unsatisfied conditions. Other actions retain the Step 15 order. Deferred questions are respected. A mock requires the explicit applicable summary action, an assessed snapshot and fictional mode. The mock includes collected fields, availability and pending review. No authorized destination is available. Referral text states this instead of guessing contact information.

### API and privacy

Use `GET /api/v1/sessions/{session_id}/report?language=hi` with the same browser session. Supported choices are `en`, `hi` and `hinglish`. Omitting the query uses the stored preference. The existing HttpOnly browser cookie or supported Session authorization binding supplies ownership. The UUID alone grants no access. The response uses `Cache-Control: private, no-store`. No caller flag can enable demonstration mode.

Invalid UUIDs or languages produce 422, untrusted origins or malformed bindings 403, unavailable or foreign sessions 404, revision conflicts or invalid progress 409 and storage outages 503. Missing approved knowledge yields a useful partial 200 response. An active temporary report requires no storage consent. Saved reads check expiry and revision again after construction. The browser cancels old requests and unmounts old speech and report views on session, language, turn, resume, reset, deletion or refresh changes. Reopen or refresh after changes in a different tab. There is no live cross-tab subscription.

Only structured facts and known document labels enter the view. The report excludes transcripts, prompts, credentials, storage identifiers, raw recordings and session UUIDs. Printed copies can contain personal financial or academic details. Save them only on a trusted device. Deleting a saved application cannot remove exported copies.

## Open and print

From the repository root with frontend dependencies installed, run the following PowerShell command.

```powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

1. Open [the fictional preview](http://127.0.0.1:5173/?report=fictional). No backend is required. Select English, हिन्दी, Hinglish or one of the special scenarios in the sample selector.
2. Check the warning **DEMONSTRATION ONLY — FICTIONAL SERVICE** and the case reference. The complete examples include **MOCK APPLICATION — NOT SUBMITTED**, **नमूना आवेदन — जमा नहीं किया गया है** or **Sample Application — Submit nahi kiya gaya hai**.
3. Select **Print / Save as PDF**. In Chrome select Save as PDF, A4 portrait, default margins and 100% scale. Turn browser headers and footers off. Review each page before saving. The button opens the browser print dialog.
4. For the ordinary workflow, start the backend as described in the [README](../README.md). Open the assistant, enter a synthetic fact, select Readiness report, change language and refresh. Save only with explicit consent. Resume from Saved applications or return to the assistant to make a correction.
5. Use Read summary aloud and Stop speaking to test manual playback. The Step 9 hook starts with remote voices disabled. The summary names the service, unresolved requirements, missing mandatory documents, primary action and authority limit. It skips the evidence appendix.

The [React sheet](../frontend/src/components/report/ReportSheet.jsx) uses localized labels, local Segoe UI and Devanagari-capable fonts, Indian currency grouping and IST dates. Hinglish uses English knowledge names where the pack has no Hinglish labels. Original quotations retain their source language. The [print stylesheet](../frontend/src/components/report/report.css) uses selectable HTML, A4 margins, repeating table headers, wrapping cells and controlled breaks. Chrome page margin boxes repeat the case reference, warning and disclaimer. Other browsers may show only the in-flow warning and disclaimer. Installed fonts, browser print settings and local voices affect output.

## Offline verification

```powershell
$py = ".\backend\.venv\Scripts\python.exe"
$env:HF_HUB_OFFLINE = "1"
$env:GROQ_API_KEY = " "
& $py -m evaluation.run_step17_report_demo
& $py -m evaluation.run_step17_evaluation
# Optional local Python with Playwright and installed Chrome
python -m evaluation.verify_step17_print
```

The [20-scenario demonstration](../evaluation/run_step17_report_demo.py) writes eight sanitized [examples](../evaluation/step17_examples/). Only the development-only preview imports them. The SQLite demonstration uses a temporary directory. Original demonstration policies are unchanged.

* [English mock](../evaluation/step17_examples/en.json) uses pathway B, Class 11, ₹3,50,000 annual family income and 78% marks. Information is 4/4, documents 5/5, evidence 5/5 and resolved statuses 5/5. Education and student status still require review. The income comparison cites [S4] and [S6].
* [School letter](../evaluation/step17_examples/alternative.json) shows a missing admission certificate covered by an available permitted school enrollment letter. Document readiness remains 5/5.
* [Incomplete](../evaluation/step17_examples/incomplete.json) has two missing facts, 2/4 information and 3/3 known document obligations with two unresolved. No document percentage is displayed.
* [Review](../evaluation/step17_examples/review.json) retains the unclear academic record exception, 4/5 covered documents and a request for authorized review without a destination. The [isolated waiver](../evaluation/step17_examples/exemption.json) excludes a confirmed marksheet exemption and shows 4/4.

### Structured benchmark

The [predefined cases](../evaluation/step17_report_cases.json) use hand-authored expected outcomes for education, income, marks and student status in that order. Checklist positions are admission, bank, identity, income and marksheet. The [runner](../evaluation/run_step17_evaluation.py) defines the single-letter legend. A dash omits an inapplicable document. Expected readiness stores covered, applicable and unresolved counts. The known count checks document status completeness. The runner compares source metadata and original passages against the source records, checks expected links, and examines generated text for selected approval phrases and sensitive markers.

[Recorded results](../evaluation/step17_report_results.json) matched **40/40** overall, including **39/39** canonical cases and **1/1** isolated waiver. There were no failed cases.

| Check | Result |
|---|---:|
| Required report fields and values | 40/40 |
| Requirement statuses | 40/40 |
| Checklist outcomes and observations | 40/40 |
| Four readiness ratios and percentages | 40/40 |
| Source references and original passages | 40/40 |
| Missing information | 40/40 |
| Primary next action | 40/40 |
| Mock or referral | 40/40 |
| Fictional warning coverage | 40/40 |
| Unauthorized approval phrases detected | 0/40 |
| Stale output detected, including six explicit updates | 0/40 |
| Sensitive metadata markers detected | 0/40 |

These finite checks measure synthetic output consistency. They cannot establish real-world accuracy or guarantee absence of privacy issues.

### Step 17.1 print integration

The current [React print view](../frontend/src/components/report/ReportSheet.jsx) uses a [localized presentation plan](../frontend/src/components/report/plan.js) to group related recommendations, show reported values and link each step to its sources. Assessed bars use the exact percentage supplied with the indicator. Optional and exempt obligations retain the existing assessment outcomes. The fixed footer links to named HTML destinations, and the print margins provide localized page counters. The pilot report remains a preparation summary when approved knowledge is unavailable.

The Chrome generator uses the same view and explicitly requests tagged headings and a PDF outline. It prints all nine choices from the eight synthetic inputs, including a longer version of the English example with an extra cross-reference index. The [output directory](../artifacts/sample_reports/) contains only the nine named synthetic reports. The development preview never accepts arbitrary citizen data. Use the [regeneration commands](../README.md#step-171--interactive-pdf-reports) for reproducible bookmarks. Manual PDF print drivers can vary.

### Original Step 17 PDF quality and interaction

Chrome produced nine A4 PDFs. All 28 rendered pages were visually inspected. The English, Hindi, Hinglish, incomplete, multiple-gap, alternative, waiver and academic-review samples each used three pages. A layout-only stress test repeated a source passage six times and used four pages. Initial fixed-position disclaimers overlapped content. Moving repeated text into page margins corrected this. The final run matched the inspected page pixels. Checks covered boundaries, tables, source sections, warning and disclaimer on each page, selectable text, ₹3,50,000 grouping, percentages and Devanagari shaping. No visible clipping, overlap or blank pages remained. The temporary Step 17 PDFs were removed after Step 17.1 verification. Rendered inspection images remain ignored under `evaluation/exports/`.

At 360 and 1200 CSS pixels the preview fit the screen. A separate 390-pixel Chrome test exercised the normal assistant, Hindi report, saving, reloading, resuming, changing marks from 78% to 88% and deleting the report's source application. Speech start and stop used a mocked local voice. Chrome exposed three local English voices and no local Hindi voice. Audible Hindi was not verified.

### Measurements and complexity

Local Windows measurements use 40 sequential samples after one warm-up. Construction uses a complete synthetic B case. SQLite retrieval includes two ownership-checked reads and regeneration. API time uses the in-process FastAPI TestClient with a partial public session. It excludes network latency.

| Operation | Median ms | p95 ms |
|---|---:|---:|
| Full case construction | 25.463 | 36.947 |
| Evidence assembly alone | 18.331 | 28.018 |
| SQLite-backed case | 38.327 | 47.255 |
| Public report API | 12.067 | 18.747 |

Compact UTF-8 JSON measured 11,117 bytes for the full case and 1,551 bytes for the public case. Chrome PDF rendering across nine samples took 144.2–360.6 ms, median 156.5 ms. These timings vary with hardware and load.

Let F count recorded fields, R requirements and rules, D documents, A alternatives, E exceptions, T direct trace targets, L citation links, S unique sources and B serialized output bytes. The existing policy and checklist costs are described in [policy](POLICY_EVALUATION.md) and [document intelligence](DOCUMENT_INTELLIGENCE.md). Additional projection scans F, R, D, A, E and L. Sorting references and targets costs up to O((T + L + S) log(T + L + S)). Policy action prioritization can scan the action list per unresolved requirement. Each target also invokes a bounded-depth graph trace. With V graph nodes and G edges, a conservative bound for tracing is O(T(V + G)) plus copied passage bytes, since the allowed route set and maximum depth are fixed. Serialization costs O(B). Working memory covers the copied snapshot, links, target and source indexes, one trace queue and the result. Space is O(F + R + D + A + E + L + T + V + G + B) plus any cached workflow snapshot data. Output is O(B). Version-scoped trace caching could reduce repeated work if source validation and invalidation are preserved.

## Step 19.7E · Citizen preparation

The citizen page and report share an owner-checked report loader. The report and print sheet show supplied facts with pending confirmation and correction markers. A corrected income replaces the previous value. No fictional checklist, evidence or score is issued. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).

## Step 19.7F.1 · Citizen case file

The public case includes structured conditions, document observations, source IDs, section labels, version, scope, checks, action and spoken text. Validation rebuilds this projection from current state before return. The chat and report share the projection. The PDF prints the report. The four readiness measures remain unassessed where a complete verified denominator is unavailable. Historical comparisons never imply a decision.

## Step 19.7F.2 · Contextual follow-ups

Public items carry optional self-reported validity, display text and the original observation status. The shared projection derives deadline wording from the pinned catalog. Missing close dates remain unconfirmed. Speech includes available and validity observations as well as unresolved proof actions. [Evidence](step19-7f2/README.md)
