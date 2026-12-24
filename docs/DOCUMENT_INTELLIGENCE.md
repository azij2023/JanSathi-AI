# Step 15 — Document intelligence and readiness

A checklist answers two questions. Which proofs apply to this pathway, and which of those proofs does the person say they have? For example, someone can lack an admission certificate and still cover that one item with a permitted school letter. Their report about the missing certificate stays intact.

**Fictional demonstration only.** Organizer-approved knowledge is unavailable. Every availability statement is self-reported. A high document count says nothing about authenticity, official eligibility or the likelihood of approval.

## Run offline

From the repository root with the backend environment active, use Python 3.11.

```powershell
python -m evaluation.run_step15_document_demo
python -m evaluation.run_step15_evaluation
python -m evaluation.run_step15_document_demo --preview
```

The first command prints 20 examples. The second writes [results](../evaluation/step15_document_results.json). The last regenerates six fixed, allowlisted examples for the local UI. Run `npm run dev -- --host 127.0.0.1` in `frontend` and open the printed loopback URL with `?documents=fictional` appended. Choose a case or clear it with **Not assessed**. The preview replaces the chat view, has its own language selector and reads no browser sessions. No server route exposes this data. A regression test compares the snapshots to fresh Python output.

Normal chat cannot select demo policies through a message, query string or request field. Preview loading requires Vite development mode, a loopback hostname and the explicit query. The production build excludes the example data. The public chat response schema is unchanged. A future approved integration would need separate authorization and data minimization.

## Architecture

```mermaid
flowchart TD
    M[Message and short lived session] --> X[Deterministic extraction and scoped aliases]
    X --> F[Reported facts and document states]
    F --> P[Step 14 policy assessment]
    G[Validated service graph] --> P
    G --> R[Resolve direct document obligations]
    P --> R
    R --> C[Check applicability and exceptions]
    C --> A[Assess directed alternatives and evidence]
    F --> A
    A --> S[Checklist and four separate indicators]
    S --> Q[One question or next action]
    Q --> M
    S --> V[Fixed synthetic examples for local preview]
```

The [document package](../backend/documents/) uses the existing Pydantic records, NetworkX queries and Step 14 three-valued logic. It has no provider, upload, OCR, database or UI dependencies. The existing LangGraph **assess** and **question** nodes call the [workflow adapter](../backend/workflow/documents.py). Related calculations share a node to keep the existing limit of eight visited nodes per message. No node waits for another message.

* **Resolution.** Start at the selected service's direct `NEEDS_DOCUMENT` edges. The graph scopes requirement and alternative IDs before evaluation. One service/document pair identifies a task in the current schema. Duplicate links collapse. Each requirement retains its ID, condition, applicability and policy assessment. A shared proof can be in scope when any linked branch applies. The document's own condition must also hold. A separately mandatory alternative with distinct requirements retains its own task.
* **Applicability.** False conditions produce `NOT_APPLICABLE`. Unknown conditions expose missing or contested fields. Missing values in the canonical income presence checks stay unknown. Only explicitly confirmed monthly conversions supply normalized annual amounts. A recorded class or student status can complete a fact while Step 14 keeps its criterion under human review. Having the proof never passes a policy rule.
* **Exemptions.** An explicit, supported, true exempt effect can waive a task. The original task, rule ID, condition, evaluation and references remain. An unaffected live requirement keeps shared proof in scope. Pending waivers can make the denominator uncertain. Conflicting active effects require review. A guardian substitution is a conditional alternative, never an automatic waiver.
* **Evidence.** Direct service-scoped graph traces supply the original wording, source ID, title, version, section and page. Pack metadata and sources are compared to the active graph. Traces are cached by graph identity and copied out. Missing or inconsistent support blocks affected credit. See `src-documents`, section `documents`, page 3 of the fictional guide, for the canonical proof list. The assessment also carries requirement and exception evidence. Semantic ranking cannot authorize substitution.

### Observation, task and outcome

The existing citizen states are `available`, `missing`, `expired`, `pending` and `unknown`. Derived outcomes are separate.

```mermaid
flowchart TD
    O[Original obligation] --> C{Conditions and evidence}
    C -->|False or waived| N[NOT_APPLICABLE or EXEMPT]
    C -->|Uncertain or contested| U[CLARIFICATION_REQUIRED or HUMAN_REVIEW]
    C -->|Applicable| D{Original available}
    D -->|Yes| Y[SATISFIED_DIRECTLY]
    D -->|No or unknown| A{Supported permitted substitute available}
    A -->|Yes| B[SATISFIED_BY_ALTERNATIVE]
    A -->|No| R[MISSING EXPIRED PENDING or UNKNOWN]
    A -->|Ambiguous authority| H[HUMAN_REVIEW]
```

Only one-hop, forward substitutions can receive credit. The target must belong to the same service and cover the linked requirements. Its condition and any governing exception must evaluate true. Both the original link and substitute need direct evidence. A shared edge with only another service's exception cannot borrow that authorization. A direct report takes precedence, then the first valid available substitute in stable ID order. Cycles, including those introduced by exception links, fail closed. The checklist nests substitutes under their original obligations. Optional tasks remain separate. The underlying audit list retains exclusions, while active checklist selectors omit them.

### Conversation and next actions

Deterministic clause matching recognizes possession, loss, expiry, applications, uncertainty, corrections and questions. Scoped aliases use the longest match to avoid turning guardian bank proof into personal bank proof. A short yes or no binds to the pending question. Contradictory reports retain both values pending clarification. Explicit corrections and lifecycle updates change the relevant report. A deferred response suppresses that question until new information arrives.

Each assessed turn rebuilds the scoped checklist from the latest Step 14 report and session observations. A service switch or fact correction can remove an item without erasing what was reported. The in-memory owner binding, reset, expiry and knowledge version checks still apply. No transcript is needed.

The document engine ranks contradictions, review, applicability facts, unknown mandatory status, available alternatives, missing proof, expiry, pending status, incomplete reports and summary. The workflow first handles unresolved fact dependencies and targeted document inquiries. It can append one question to a fact summary. A summary of collected facts does not imply the document list is complete. Actions carry labels in English, Hindi and Hinglish, relevant references and a matching source-backed action ID when available. For example, missing income proof in A links to `action-a-obtain`. There is no approved filing procedure to provide.

## Indicators

Each indicator stores an integer numerator, denominator, unresolved count and status. Percentage equals 100 times numerator divided by denominator. Only the display rounds. No weighting or combined score is used.

| Indicator | Numerator | Denominator |
|---|---|---|
| Information completeness | Distinct supplied required fields with sufficiently clear values | Distinct applicable mandatory fact fields |
| Document readiness | Directly fulfilled plus alternative-fulfilled mandatory tasks | Confirmed applicable mandatory tasks |
| Evidence coverage | Tasks with complete direct supporting references, including linked evidence and alternatives | All applicable assessed tasks, including standalone optional tasks |
| Document status completeness | Tasks resolved by a reported available proof or with known, uncontested reports for the original and relevant substitutes | All applicable tasks, including standalone optional tasks |

The fact measure concerns information supplied, even where the policy lacks an executable criterion. Unknown applicability and pending waivers are tracked separately. Missing, expired, pending, unknown, disputed and review outcomes receive no fulfilment credit. A known negative report can still count toward status completeness. Confirmed exemptions and exclusions leave the denominator. Optional tasks do not enter mandatory readiness.

With unresolved scope, the relevant indicator shows counts and a null percentage. Its status is provisional with a positive denominator and not assessed without one. A confirmed empty scope is not applicable and also has a null percentage. No applicable tasks can yield a fabricated 100%.

## Examples from the offline run

| Scenario | Checklist or change | Readiness | Primary action |
|---|---|---|---|
| A, enrolled | Admission, identity, bank and marksheet available, income missing | 4/5 = 80% | Review missing income proof |
| A, enrolled | Admission missing, school letter available, other four available | 5/5 = 100% | Use the school letter |
| A, enrolled | Both admission and letter available | 5/5 = 100% | Review summary |
| A, status omitted | Bank, identity and marksheet covered, admission and income unresolved | 3/3 confirmed, 2 open, no percentage | Ask for student status |
| A, income pending | “Actually, mujhe income certificate mil gaya hai.” | 4/5 → 5/5 | Review summary |
| Switch to B | Ambiguous academic record | 5/5 → 4/5 | Authorized review |
| Isolated waiver | Missing marksheet, waiver confirmed | 4/4 | Review summary |
| Isolated waiver | Waiver fact missing | 4/4 confirmed, 1 open, no percentage | Clarify waiver |
| Isolated threshold | Income corrected from 150000 to 450000, missing proof leaves scope | 4/5 → 4/4 | Review summary |

The canonical income condition checks presence of two facts. It has no amount cutoff. The threshold and waiver examples use separate, revalidated in-memory packs with fictional source wording. No canonical record was edited.

## Independent expected outcomes and measurements

The [48 predefined cases](../evaluation/step15_document_cases.json) contain manually specified expected reports, task outcomes, accepted IDs, mandatory IDs, counts and primary action codes. The runner never derives expected answers from engine output. Two case-definition errors surfaced on the first comparison. A disputed income proof had been omitted from the expected mandatory list despite its inclusion in the denominator. The all-missing input left substitutes unspecified, which warranted a follow-up. The corrected case lists the disputed task and the all-missing case explicitly reports both substitutes missing. No scoring rule was relaxed. This is a developer-labelled synthetic regression set, without an independent external audit.

| Metric | Canonical | Isolated | Combined |
|---|---:|---:|---:|
| Matched cases | 40/40 | 8/8 | 48/48 |
| Mandatory precision | 194/194 | 36/36 | 230/230 |
| Mandatory recall | 194/194 | 36/36 | 230/230 |
| Micro F1 | 388/388 | 72/72 | 460/460 |
| Exact missing task set | 40/40 | 8/8 | 48/48 |
| Reported state classification | 218/218 | 40/40 | 258/258 |
| Accepted alternative map | 14/14 | — | 14/14 |
| Exemption handling | — | 5/5 | 5/5 |
| Readiness counts and percentage | 40/40 | 8/8 | 48/48 |
| Corrections with changed readiness | 6/6 | 2/2 | 8/8 |
| Primary action code | 40/40 | 8/8 | 48/48 |
| Evidence coverage | 194/194 | 36/36 | 230/230 |
| False fulfilments | 0/194 | 0/36 | 0/230 |
| Cases with detected unauthorized claims | 0/40 | 0/8 | 0/48 |

F1 uses twice the true positives divided by predicted plus expected mandatory items. A dash means zero samples. Sixteen cases exercise 19 workflow messages from synthetic starting states. The other cases supply structured observations directly. State comparisons include seeded observations, so they do not measure free-form language accuracy alone. The wording check scans replies and action labels for selected phrases. No final scenario failed. These figures cannot establish real-world verification accuracy.

### Performance and complexity

The [benchmark](../evaluation/run_step15_evaluation.py) times 100 warm sequential samples per operation with Python 3.11.9 and the local fictional A graph. Times vary by machine. The checklist uses a prepared report. Correction includes fresh policy and checklist computation on updated facts and reports. Neither measures speech, transport or model inference.

| Operation | Median ms | p95 ms |
|---|---:|---:|
| Resolve service document obligations | 0.5629 | 0.7448 |
| Look up alternatives across the service | 0.1497 | 0.1635 |
| Calculate indicators | 0.0514 | 0.0626 |
| Build complete checklist | 2.1308 | 10.9877 |
| Reassess after correction | 3.2258 | 5.4608 |

Let D be the number of candidate documents, R the linked requirements, A the directed alternative relationships including exception grants, and E the service exceptions. For bounded record sizes, condition depth, links per record and action count, cycle detection takes O(D + A). The current implementation scans requirements and exceptions per task and checks exception links per alternative. A conservative warm bound is O(D(R + E) + A(E + 1) + (D + A) log(D + A)) plus policy evaluation. Readiness alone takes O(D + R + A + E). Auxiliary storage is O(D + R + A + E) for indexes and sorting, excluding the existing graph, caches and returned records. Output is proportional to tasks, linked requirement and exception references, alternatives, actions and copied citation text. With dense links, account for their full multiplicity and serialized bytes. Cold traces also pay Step 11 bounded path traversal costs. Indexing rules by affected ID, sharing immutable evidence and reevaluating only changed dependencies could reduce work on larger packs.

## Limits

The canonical pack has no genuine standalone optional task or complete waiver. Tests cover those shapes separately. Richer obligation-specific semantics would need explicit knowledge records. Clause matching cannot resolve arbitrary phrasing or ambiguous names. The preview uses fixed examples, with no public session or live application submission. No OCR, uploads, persistent case store, PDF generation, authenticity verification or official decisions were added.

## Step 19.7F.1 · Citizen case file

Public guidance reuses DocumentObservation for six fresh list entries and a conditional school declaration. A citizen may report missing, pending, expired or available, with unknown as default. A conflict keeps the original observation and prompts for clarification. A statement of non-expiry alone proves neither possession nor validity. Never request account details or files. [Review the applicable sections](OFFICIAL_KNOWLEDGE_SOURCES.md).

## Step 19.7F.2 · Contextual follow-ups

Self-reported validity is stored separately from availability. The public parser scopes conjunctions and contrast markers by document. ISO calendar dates use a supplied reference date in unit tests and the local server date in operation. Relative labels describe the report at entry and are not live countdowns. Ambiguous dates prompt clarification. [Evidence](step19-7f2/README.md)

## Public certificate reports

A self-reported expiry describes a date, without authenticating the document or establishing possession. Resolve relative dates using the India calendar and recompute known end dates when projecting the checklist. Ask for clarification on ambiguous formats. A shared possession verb applies only to clearly coordinated document names. A substitution question supplies no evidence of possession or acceptance. See the [audit cases](pre19-8-audit/README.md).
