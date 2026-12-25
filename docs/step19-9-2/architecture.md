# How a citizen turn is handled

```mermaid
flowchart TD
  UI[Original site and editable transcript] --> API[Chat request and owner checks]
  API --> TX[Memory lock or saved revision check]
  TX --> Start[LangGraph initialization and privacy checks]
  Start --> Local[Existing local workflow]
  Start --> Check[Active review or opt-in experiment]
  Check -->|Choice or confirmation| Review[Scoped draft review]
  Check -->|Unlisted text| Local
  Check -->|Exact synthetic text| Gate[Development and Free authorization]
  Gate --> Reserve[SQLite atomic attempt reservation]
  Reserve --> Provider[One strict Groq request]
  Provider --> Validate[Types, evidence, subject and conflict checks]
  Validate --> Review
  Review -->|Explicit agreement| Merge[Existing context merge and provenance]
  Merge --> Public[Public catalog questions and comparisons]
  Public --> Report[Citizen report, speech and print]
  Gate -->|Blocked| Safe[Local explanation]
  Validate -->|Rejected| Safe
```

The UI choice lives in ChatProvider and starts off. Reset, resume and reload clear it. VoiceAssistant never sends audio to the model. The API independently checks the consent flag, local-only flag and revision-bound selections. The default classifier is retained for explicit library clients. Both HTTP classifier branches set `allow_provider=False`, even with credentials present and local-only omitted or false. The separate SDK client guard remains in place.

The interpret branch runs inside the same graph and transaction as normal chat. It precedes the public scholarship, preparation and short-answer handlers. A context variable carries per-request permission. The model sees only an approved synthetic utterance, up to four local percent or rupee readings from that utterance, a restricted question field and names of relevant confirmed fields. No values from stored sessions, prior messages, file contents or identifiers are attached. The reviewed synthetic inventory is an exact outbound allowlist. Unlisted paraphrases stay local. This is a constrained experiment, not a general anonymization system.

The provider proposes multilingual intents and evidence-bearing claims. Strict schema parsing forbids extra properties. No provider text is rendered. The local validator checks exact spans, normalized numeric evidence, subject, status polarity and deterministic conflicts. Two ambiguous current classes can be separated only if both levels are grounded, adjacent, and accompanied by an actual previous result. Group validation fails closed. The model cannot choose the official service, enter a board or state, set a deadline, authorize an award or provide citations. Service-context answers continue through the deterministic catalog handlers.

Review stores only typed candidate values and two purpose flags. Its default is absent for earlier saved sessions. Preparation renders a preview against a temporary copy. The draft is excluded from report facts and comparison. Confirmation is bound to the active question and the existing turn, session, language and saved revision. Button identity also includes the reviewed values. A short unrelated answer leaves the review open. No or cancellation discards the group. A time period or owner answer fills only that component. Agreement uses the established merge and history logic. Certificate status is a citizen report. The established public catalog and document guidance supply the next action and sources.

## Experiment accounting

One ledger is shared across this OS account's session databases and restarts. A database write lock covers checking limits and inserting a reservation. The reservation commits before dispatch. An unfinished reservation or a change of credential scope stops further dispatch. The ledger retains local timestamps, a one-way configuration fingerprint, sanitized result, elapsed milliseconds and available input, output and reasoning counts. No key, prompt, chain of thought or response is logged there. A malformed reply consumes a reservation too. There is no automatic retry, redirect or alternate model. The limit is local to this account and machine. Never copy the experiment to a second account or delete its ledger to resume testing.
