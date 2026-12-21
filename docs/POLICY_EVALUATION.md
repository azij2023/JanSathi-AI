# Step 14 — deterministic requirement assessment

This engine compares information against individual, versioned rules. It has
no authority to determine eligibility, approve, reject or score a person.
The only installed pack is fictional. Normal chat cannot opt into that pack;
approved mode without reviewed data remains unavailable.

## Architecture

Neuro-symbolic here means a statistical model may classify ambiguous language,
while explicit Python functions do the comparisons. A retrieval rank is never
a policy threshold. The engine imports no provider, embedding or speech model.
The workflow uses the validated Step 11 graph, not a second rule table.

```mermaid
flowchart LR
  U[User turn] --> M[Extract and merge]
  M -->|conflict| C[Clarify and end]
  M --> K[Check mode and selected service]
  K --> A[Assess]
  P[Validated graph] --> A
  A -->|inquiry| R[Scoped retrieval]
  R --> Q[Adaptive question or summary]
  A --> Q
  A -->|unavailable| F[Finalize]
  R --> F
  Q --> F
```

The compiled workflow adds one assess node to Step 13 (nine processing nodes,
20 transitions including START/END). Each turn still ends in at most eight
processing steps. The node populates requirement assessments, missing policy
fields, unresolved requirement IDs, applicable exceptions, assessed version,
status counts and evidence IDs. Conflict proposals invalidate stale results
until the user resolves them. The existing information_collected status means
intake is complete, not that a service decision has been reached.

## Comparison semantics

[Operators](../backend/policy/operators.py) implement eq, ne, lt, lte, gt, gte,
in, between and exists with explicit dispatch only. Equality is exact; between
includes both ends. Membership requires a nonempty compatible list. Strict
booleans cannot masquerade as integers. Dates use calendar-valid YYYY-MM-DD.
Null and blank answers remain unknown, including when testing existence:
an omitted answer does not establish absence. Zero is present. Unsupported
semantics are not negative evidence.

Use Decimal for monetary comparisons, retaining the input and normalized amount.
An annual_family_income value is explicitly scoped by that name. Extracted
income_amount needs family ownership and annual period; personal income is not
household income. Only a confirmed monthly family amount for an INR_per_year
rule can use 12 × original. Conversion leaves the original month and amount
intact. Changing income invalidates conversion consent. Approximate amounts
require clarification rather than a tolerance band. The engine cannot restore
precision already lost upstream in a float.

For ordered comparisons the signed gap is actual minus bound. For intervals
report the violated endpoint or an exact endpoint, not an arbitrary distance
inside the interval. For a strict inequality equality has zero gap but fails.
Marks gaps are percentage points. No gap is emitted on unknown comparisons.

## Applicability, rules and exceptions

```mermaid
flowchart TD
  A[Applicable when] -->|false| N[Not applicable]
  A -->|unknown| U[Missing, clarify or review]
  A -->|true| B[Base rule or requirement condition]
  B --> E[Evaluate linked exceptions separately]
  E --> V[Verify direct citations]
  N --> V
  U --> V
  V -->|inconsistent| H[Human review]
  V -->|consistent| S[Provisional result]
```

Nested all/any conditions use strong three-valued logic, bounded to 12 levels.
A false AND operand dominates unknown; a true OR operand dominates unknown.
Otherwise an unresolved child keeps the group unresolved. Child diagnostics
retain missing fields, conflicts and invalid input or policy reasons. A false
applicability gate skips the requirement test entirely; an unknown gate must
not turn into a demand for the gated field. Multiple tests require an explicit
rule_combination of all or any. Missing composition or supplied facts with no
executable criterion need review, never an inferred pass.

| Status | Interpretation |
|---|---|
| APPEARS_SATISFIED | Comparable supplied fact matches an evidenced test |
| APPEARS_UNSATISFIED | Comparable supplied fact does not match |
| INFORMATION_MISSING | A necessary input is absent |
| CLARIFICATION_REQUIRED | Input conflicts, is invalid, approximate or has unsuitable scope |
| NOT_APPLICABLE | Gate is false or explicit exemption applies |
| HUMAN_REVIEW | No executable criterion, unclear semantics, review exception or citation problem |

Exception results preserve the condition, affected records and alternative IDs.
An explicitly structured exempt effect may remove a requirement. An alternative
document does not waive a requirement. Alternative requirements are recorded
for review rather than silently substituted. Overlapping active exceptions
without priority go to review. Missing exception facts remain unresolved.
Each requirement retains its original and effective statuses. The six effective
counts partition all requirements; applicable excludes unknown gates and waivers.

## Evidence, language and corrections

Trace direct sources with the Step 11 trace_evidence interface. For example,
fictional req-a-marks cites src-facts, while rule-a-marks-floor directly cites
src-rule-a, page 4, section pathway-a-values. Related citations include the
record they support. Original wording stays in the authorized internal trace,
not the public response. The engine checks record identity and linked sources;
this cannot prove that reviewed text was transcribed correctly.

Example: 65 against the fictional inclusive minimum 70 gives −5 percentage
points. Correcting to 70 changes the provisional result without altering the
student's class. In Pathway A a minor can have a guardian bank-proof alternative;
this is not a requirement exemption. In B an ambiguous academic record requires
human review even when marks meet the numerical rule. Education and student
status have no pass criteria in this pack. They remain review items after intake.
English, Hindi and Hinglish templates describe the individual outcomes and
reserve verification for the authorized institution. No LLM paraphrases results.

[Dependencies](../backend/policy/dependencies.py) maps facts and income metadata
to affected rules, conditions, exceptions and future documents. The workflow
recalculates the whole small service after changes instead of caching decisions.
Only graph-specific citation metadata is cached. A pack/version change resets
stale scoped state. No thresholds or policy passages are added to normal chat.

## Reproduce and interpret

From the repository root, in the existing virtual environment and bundled demo mode:

```text
python -m evaluation.run_step14_policy_demo
python -m evaluation.run_step14_evaluation
```

[Predefined cases](../evaluation/step14_policy_cases.json) were labeled before
implementation; [results](../evaluation/step14_policy_results.json) contain
outcomes and aggregate timings. This author-created regression set is not an
external audit or proof of real policy validity. Of 54 cases, 48 use pack
records directly. Three conditional fixtures attach the admission gate to
a detached requirement; three exemption fixtures test isolated exception logic.
Neither is represented as canonical policy or counted toward citation coverage.

| Check | Observed |
|---|---:|
| All expected outcomes | 54/54 |
| Canonical cases | 48/48 |
| Boundaries | 21/21 |
| Invalid inputs | 4/4 |
| Missing information | 5/5 |
| Applicability | 3/3 |
| Exceptions including fixtures | 9/9 |
| Workflow corrections | 4/4 |
| Income scope | 5/5 |
| Conflicts | 2/2 |
| No executable criterion | 1/1 |
| Canonical cases with checked source/page/section | 48/48 |
| Unsupported positive results | 0/16 positives |
| Approval wording matches | 0/144 rendered summaries |

No failed case IDs. The wording check is a limited pattern scan across three
languages, not a guarantee about all possible responses.

Warm local CPU timings, median of five batches of 50 calls, milliseconds:
one rule 0.1015, full service 2.3715, one exception 0.1000, full reassessment
3.6658. Median of eight actual LangGraph correction-scenario turns: 23.8265 ms.
Machine load materially affected timings. No live Groq, speech or embedding
inference is needed for this benchmark.

For R rules, C visited condition nodes, E exceptions, F facts and H requirements,
indexed lookups average O(1). Core comparisons are O(R+C+E) for bounded scalar
sizes, plus membership list lengths. The current service loop scans exceptions
per requirement, adding O(H×E); graph lookups, copying and cold evidence BFS
are separate costs. Fact snapshots need O(F); recursive stack depth is bounded.
Results retain O(H+R+C+E) records plus citations and linked IDs. A larger pack
could index exceptions by requirement and use dependency-based invalidation.
This small demonstration does not measure production scale.

Step 15 can consume applicability, unresolved facts and explicit alternative
document links to prepare checklists. No document readiness score, OCR, case
generation, permanent database or final decision is implemented here.
