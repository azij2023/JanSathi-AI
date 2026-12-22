# Step 19.3 — Interactive student support demo

**Fictional demonstration only. This experience uses synthetic service information and cannot determine official eligibility or approval. Use fictional details.**

The application starts with a blank conversation. Each reply updates the current student's details. A checklist compares what the user says they have with the proofs the selected fictional pathway requires. A missing certificate can reduce readiness even when we know the status of every document. No document is authenticated.

## Step 19.5 correction check

In a fresh demo enter “My son is in Class 11 and scored 78% in Class 10. Our annual family income is ₹1,50,000. I need financial assistance for his education.” Confirm income and marks separately with **Yes**. While enrollment is pending, enter “Correction: our annual family income is ₹4,20,000 instead of ₹1,50,000.” The old selection drops immediately. Confirm the new income. Enrollment resumes on Pathway B. Open [the revised report](step19-5/C.png).

The fictional [rules](../backend/knowledge/demo/rules.json) use annual family income of ₹0–3,00,000 for A and ₹3,00,001–5,00,000 for B. The workflow compares policy assessments, refreshes evidence and recalculates the checklist. Pathway B has three confirmed mandatory obligations and two unresolved before enrollment in this example. No final percentage appears. On A, an enrolled student reporting four proofs and a missing income certificate has [4/5 readiness](step19-5/D.png).

### Interpreting the historical journey benchmark

The original strict result remains 15/21 on 112 turns. Separate consistency checks passed 21/21. [Version 2](../evaluation/step19_3_v2_expectations.json) changes six expectations only. It reuses the same turns and strict checks, including evidence, revision and provisional safeguards. Both versions run on the same responses in [the comparison script](../evaluation/run_step19_5_journeys.py). [Revised strict result](../evaluation/step19_5_journey_results.json) was 21/21. These changes explain existing outcomes and contribute no new independent cases.

| Case | Classification | Reason |
| --- | --- | --- |
| 1 English support | Legitimate additional information | Confirming annual family income covers owner and period as well as amount. Marks were separately confirmed. |
| 4 Language switch | Legitimate provisional readiness | Three mandatory proofs apply, two remain unresolved. No final percentage. |
| 6 Missing marks | Legitimate provisional readiness | The same three proofs are known despite incomplete information. Two remain unresolved. |
| 12 Income correction | Incorrect expectation | Five applicable proofs with zero fulfilled produce 0/5 after reassessment. |
| 13 Marks correction | Incorrect expectation | Changing marks leaves five proofs applicable and none fulfilled. |
| 20 Income scope | Incorrect expectation | Resolved scope allows assessment of five obligations. Unknown possession contributes zero fulfilled. |

## Local startup

Use the existing Python 3.11 environment, installed frontend dependencies and local models. From the repository root, run the following in a dedicated PowerShell terminal. The space values override local dotenv entries for this process. Settings trim them to empty. No credentials or environment files need editing.

```powershell
$env:APP_ENV = 'development'
$env:DEMO_JOURNEY_ENABLED = 'true'
$env:KNOWLEDGE_MODE = 'demo'
$env:KNOWLEDGE_PACK_PATH = ' '
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
$env:EVALUATION_ENABLED = 'true'
$py = '.\backend\.venv\Scripts\python.exe'
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In another PowerShell terminal at the repository root run `npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173`. Use the same hostname for both servers to keep browser cookies bound. Visit [the assistant](http://127.0.0.1:5173/) and click **Try interactive demo**, or visit [the demo](http://127.0.0.1:5173/demo). The [dashboard](http://127.0.0.1:5173/evaluation) uses its own optional evaluation flag and retains the predefined examples.

1. Choose a language. Enter the first message from a transcript below, or allow microphone access, record and edit the local transcript. Send only fictional details. The first model load may take several seconds.
2. Answer the displayed question. The user can change language, give multiple details at once or correct an earlier reply. Check **Sources** for original passages.
3. Open the readiness report even if the case is incomplete. Follow a source link or select **Print / Save as PDF**. Return to the assistant, correct a fact or a document, then reopen the report to see the new revision.
4. **Restart demo** clears this conversation. **Exit demo** returns to the normal assistant. Closing the dedicated terminal after stopping the server discards its process settings. The defaults are `APP_ENV=production` and `DEMO_JOURNEY_ENABLED=false`.

## Architecture and boundaries

```mermaid
flowchart TD
    A[Typed input or editable local voice transcript] --> B[Demo ChatProvider and API client]
    B --> C[FastAPI development and ownership checks]
    C --> D[Separate in-memory LangGraph session]
    D --> E[Short answer or multilingual intent and fact extraction]
    E --> F[Merge corrections and clarify conflicts]
    F --> G[Check scope and discover candidates]
    G --> H[BM25, local E5 and NetworkX with reciprocal rank fusion]
    H --> I[Validate sources and compare policy rules]
    I --> J[Selected pathway, requirements and document obligations]
    J --> K[Next question or action]
    F --> K
    I --> K
    K --> L[Typed journey and current case report]
    L --> M[React report, evidence and PDF print view]
    L --> B
```

Each submission runs one bounded turn. Contextual answers can skip extraction. A supported education request starts discovery using the active service vocabulary. The workflow reuses candidates for follow-ups and checks their graph-linked requirements. Ranking identifies source passages. Only the existing deterministic evaluator compares facts with rules. Missing or inconsistent evidence withholds the assessment. A missing semantic model permits a labelled local fallback when the other methods still supply valid evidence.

The demo uses the bundled `jansathi-demo-education-v1` guide, version 1.0.0. The two fictional pathways share information needs. The income comparison narrows the candidates after confirming the amount, owner and period. If no unique range matches, the workflow retains uncertainty. Explicit exploration is possible by naming a pathway. A score needs previous-exam context and confirmation. Unknowns and conflicting replies can produce a partial report. Repeated unclear replies end with a review message.

| Fictional pathway | Annual family income rule | Previous marks rule | Source |
| --- | --- | --- | --- |
| Demo Student Support Pathway A | ₹0–₹3,00,000 | At least 70% | `src-rule-a`, page 4 |
| Demo Student Support Pathway B | ₹3,00,001–₹5,00,000 | At least 65% | `src-rule-b`, page 5 |

These values come from the guide. They are absent from routing code. Both education level and student status require authorized review. A college scholarship request has no supported pathway. The guide cannot grant approval, make decisions or submit applications.

### API and isolation

| Request | Purpose |
| --- | --- |
| GET `/api/v1/features` | Returns the interactive demo availability boolean. |
| POST `/api/v1/demo/start` | Allocates empty temporary state and a random session reference. The UI calls this on first send. |
| POST `/api/v1/demo/chat` | Accepts the reference, language and message. Returns the reply and validated journey. |
| POST `/api/v1/demo/report` | Accepts the reference and language. Rebuilds the latest case from an owned snapshot. |
| POST `/api/v1/demo/reset` | Revokes the owned session reference. |

The backend checks the development flag, environment, bundled demo mode, loopback client and host, browser origin and fictional guide metadata. Disabled, production, custom and approved-pack configurations deny the demo routes. Vite excludes the demo module from production builds. The normal assistant retains its own provider, ownership and approved-knowledge boundary.

The separate workflow has no SQLite repository and always disables provider inference. Its path-scoped HttpOnly, SameSite Strict owner cookie is independent of citizen ownership. Browser state holds an opaque reference in memory. A reference alone cannot retrieve a report. Expiry defaults to 30 minutes of inactivity with a 256-session limit per process. Restart and exit request revocation. Abandoned sessions expire. A backend restart loses all demo sessions. This design targets a single local worker. Use fictional data throughout, including printouts.

The Pydantic `Journey` contains stage, completed stages, processing route, candidate services, source passages, linked rules, pending confirmations, question and report availability. Its `report` is the Step 17 `CaseFile` containing the selected service, facts and their status, gaps, requirements, checklist, exceptions, four indicators, actions, evidence and any mock or referral summary. The browser clears stale results on submission and checks language, revision and fictional metadata before displaying a refreshed report. No owner secret, raw graph state or internal reasoning is part of the journey.

### Evidence and readiness

Graph traces preserve the source ID, title, original text, section, page, version and fictional status. The report links requirements and proofs to the relevant sources. The original passages remain in their source language. In the English Chrome run, the user later said “Actually I lost my income certificate.” The following report came from turn 13.

| Indicator | Result | Meaning |
| --- | --- | --- |
| Information completeness | 4/4 | Four applicable required facts were supplied. |
| Document readiness | 4/5, 80% | Admission, bank and identity proofs and the marksheet were available. The income certificate was missing. |
| Document status completeness | 5/5 | The user had reported all five statuses. |
| Evidence coverage | 5/5 | Every assessed proof had a supporting source. |

The next action highlighted the missing certificate. The proof list is in `src-documents`, section `documents`, page 3. Exceptions are on page 6 and follow-up actions on page 7. A school letter can cover the admission obligation. Under the minor exception a guardian's account proof can cover bank proof. The bundled guide implements this as an alternative, with no unconditional full exemption. An unclear academic record in B preserved human review and yielded 4/5. Correcting income to ₹4,20,000 cleared the previous selection. Confirming in Hindi selected B. Correcting 78% to 68% in A changed the marks assessment to appears unsatisfied after confirmation.

An unresolved obligation keeps the indicator provisional without a final percentage. A report before selection has no readiness assessment. See [document calculations](DOCUMENT_INTELLIGENCE.md) for the denominators and [policy evaluation](POLICY_EVALUATION.md) for three-valued conditions. A full proof count still leaves questions for human review.

## Conversations

The following replies are the saved API outputs. Each table starts a fresh session.

### English

| User | Assistant |
| --- | --- |
| I need financial assistance for my son's education. | The pathways use different income ranges. What is the approximate annual family income? |
| 1.5 lakh | Is the family income ₹150000 a year? |
| Yes | Demo Student Support Pathway A · Which class or education level is the student currently in? |
| Class 11 | Demo Student Support Pathway A · What percentage did the student score in the previous examination? |
| 78% | Demo Student Support Pathway A · I heard 78% in the previous exam. Is that right? |
| Yes | Demo Student Support Pathway A · Is the student currently enrolled, applying, or under a guardian's care? |
| enrolled | Demo Student Support Pathway A · Do you have admission certificate? |
| Yes | Demo Student Support Pathway A · Do you have bank proof? |
| Yes | Demo Student Support Pathway A · Do you have identity card? |
| Yes | Demo Student Support Pathway A · Do you have income certificate? |
| Yes | Demo Student Support Pathway A · Do you have marksheet? |
| Yes | Demo Student Support Pathway A · Self-reported documents 5/5. Review the document summary. Some requirements need human review. See the report. |

### Hindi

| User | Assistant |
| --- | --- |
| मुझे अपने बेटे की पढ़ाई के लिए आर्थिक सहायता चाहिए। | दोनों मार्गों की आय सीमाएँ अलग हैं। परिवार की लगभग वार्षिक आय कितनी है? |
| डेढ़ लाख | क्या परिवार की आय ₹150000 सालाना है? |
| हाँ | डेमो विद्यार्थी सहायता मार्ग A · विद्यार्थी अभी किस कक्षा या शिक्षा स्तर में है? |
| ग्यारहवीं | डेमो विद्यार्थी सहायता मार्ग A · विद्यार्थी ने पिछली परीक्षा में कितने प्रतिशत अंक प्राप्त किए? |
| ७८ प्रतिशत | डेमो विद्यार्थी सहायता मार्ग A · मैंने समझा कि पिछली परीक्षा में 78 प्रतिशत अंक मिले। क्या यह सही है? |
| हाँ | डेमो विद्यार्थी सहायता मार्ग A · क्या विद्यार्थी अभी पढ़ रहा है, आवेदन कर रहा है या अभिभावक की देखरेख में है? |
| नामांकित | डेमो विद्यार्थी सहायता मार्ग A · क्या आपके पास प्रवेश प्रमाण पत्र है? |
| मेरे पास प्रवेश प्रमाण पत्र और बैंक पासबुक और पहचान पत्र और आय प्रमाण पत्र और मार्कशीट है। | डेमो विद्यार्थी सहायता मार्ग A · बताए गए दस्तावेज़ 5/5। दस्तावेज़ सारांश देखें. कुछ शर्तों की मानव समीक्षा ज़रूरी है। रिपोर्ट देखें। |

### Hinglish

| User | Assistant |
| --- | --- |
| Mujhe scholarship ke liye help chahiye. | Dono pathways ki income ranges alag hain. Parivaar ki saalana income kitni hai? |
| 4.2 lakh | Kya family ki income ₹420000 saalana hai? |
| Haan | Demo Student Support Pathway B · Student abhi kis class mein hai? |
| Class 11 | Demo Student Support Pathway B · Pichhli exam mein kitne percent marks aaye? |
| 78% | Demo Student Support Pathway B · Maine samjha ki pichhli exam mein 78 percent marks aaye. Kya yeh sahi hai? |
| Haan | Demo Student Support Pathway B · Student enrolled hai, apply kar raha hai ya guardian ki care mein hai? |
| enrolled | Demo Student Support Pathway B · Kya academic record unclear hai? |
| Nahi | Demo Student Support Pathway B · Kya aapke paas admission certificate hai? |
| Mere paas hai | Demo Student Support Pathway B · Kya aapke paas bank proof hai? |
| Mere paas hai | Demo Student Support Pathway B · Kya aapke paas identity card hai? |
| Mere paas hai | Demo Student Support Pathway B · Kya aapke paas income certificate hai? |
| Mere paas hai | Demo Student Support Pathway B · Kya aapke paas marksheet hai? |
| Mere paas hai | Demo Student Support Pathway B · Bataye gaye documents 5/5. Document summary dekhein. Kuch requirements ko human review chahiye. Report dekhein. |

## Verification

[Predeclared cases](../evaluation/step19_3_cases.json) · [Initial failures](../evaluation/step19_3_initial.json) · [Full results](../evaluation/step19_3_results.json)

All 21 scenarios use the bundled fictional pack. No synthetic policy overrides or fixture-only rules were used. The initial lexical and graph run matched 12/21. Correcting document list handling resolved cases 11, 14 and 19. The final run matched **15/21 (71.43%)** under the original expectations. All six remaining mismatches are recorded as failures.

| Case | Original expectation | Actual result |
| --- | --- | --- |
| 1 | Only amount and marks in the confirmation list | The confirmation also explicitly covered family ownership and annual period. |
| 4 and 6 | Null readiness | A selected pathway had 0/3 known applicable obligations fulfilled, with two unresolved and no percentage. |
| 12, 13 and 20 | Null readiness | After selection, 0/5 applicable obligations had reported fulfilment. All five statuses were unknown. |

A separate **post-hoc** diagnostic reconciled the confirmation scope and recomputed the three document counts from the checklist for those null expectations. All 21 passed that diagnostic. It does not replace the predeclared score. Timing covers 112 in-process HTTP chat requests with fresh sessions, including report projection. First request with local model initialization took 7.90 s. Median was 21.13 ms and p95 was 45.70 ms. There were 44 deterministic and 68 contextual replies. Nineteen scenarios recorded lexical, semantic and graph retrieval. These measurements exclude recording, network transit, printing and speech playback.

From the backend terminal environment in a separate process run `& $py evaluation/run_step19_3_evaluation.py --strict` to reproduce the original comparisons. Strict mode returns a nonzero exit for the preserved mismatches. Omit `--save` to keep the recorded timings unchanged. The API tests also exercise unavailable evidence and local fallback with semantic search disabled. Run `python evaluation/verify_step19_3_browser.py` with both servers running and an existing Python installation with Playwright, pypdf and Chrome available. It refreshes the screenshots below.

Chrome verified three fresh sessions, a simulated audio draft edited before submission, multilingual questions, report changes, source links, restart, exit and a mobile-width check. The three print exports had three pages each, linked annotations and a fictional warning on each page. No browser console errors were observed in the successful run. Real microphone accuracy, actual spoken output, the operating system print dialog and other browsers remain unverified. Coverage is synthetic and limited to the guide and supported phrasing.

[Landing](interactive-demo/01-landing.png) · [Conversation](interactive-demo/02-conversation.png) · [Pathway](interactive-demo/03-pathway.png) · [Documents](interactive-demo/04-documents.png) · [Report](interactive-demo/05-report.png) · [Evidence](interactive-demo/06-evidence.png)
