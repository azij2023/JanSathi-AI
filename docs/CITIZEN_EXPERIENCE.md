# Step 19.7E · Citizen preparation

This document records the Step 19.7E baseline. Public scholarship preparation was added under an explicit backend mode in Step 19.7F. See [public service discovery](SERVICE_DISCOVERY.md) and [operating modes](OPERATING_MODES.md).

The original [assistant](http://127.0.0.1:5173/) helps people organize their own information. The [report](http://127.0.0.1:5173/report) uses the active conversation or a saved conversation resumed by its owner. No approved service pack is connected. The user can print a personal summary without saving it. It cannot be used as an application, proof of eligibility or approval.

## Diagnosis at 3055393

Chrome used English interface, Hinglish microphone, both transcript displays and Hinglish answers. The original text was submitted without editing, including “mere parivaar ke saalana aay”. The browser runner checks the outgoing message. The previous response recognized education support but mentioned none of the seven personal details. The citizen graph had extracted and merged them. The knowledge gate kept the generic unavailable template. Only the interactive graph promoted the education request into a durable goal and only interactive reports projected it. The initial overview was static. The browser used the demo journey route for labels and fell back to the legacy is_mock boolean on citizen replies, even though the API returned deterministic.

[Before response](step19-7e/before.png) · [Before report](step19-7e/before-report.png) · [Before measurements](../evaluation/step19_7e_before.json) · [After response](step19-7e/chrome.png) · [After report](step19-7e/chrome-report.png)

| Field | Before chat | Before report, PDF and resume | After chat, report, PDF and resume |
|---|---|---|---|
| Assistance | Intent only | Missing | Education expenses |
| Beneficiary | Hidden | Son | Son |
| Current education | Hidden | Class 11 | Class 11 |
| Previous examination | Hidden | Class 10 | Class 10 |
| Previous result | Hidden | 78% | 78% |
| Income | Hidden | ₹1,50,000 | ₹1,50,000 |
| Period | Hidden | Annual | Annual |
| Owner | Hidden | Family | Family |

The eight fields are seven extracted values plus the requested goal. Currency is a property of the amount. The [node trace](../evaluation/step19_7e_trace.json) records validation, INR normalization, incoming values, the education intent, empty conflicts and merged state. The profile checks the stored snapshot and confirmation list. The baseline field reconstruction uses the original report, save and resume, paired run and source inspection.

## Capability and authorization matrix

| Capability | Citizen before | Citizen now | Demo | Reason and evidence |
|---|---|---|---|---|
| Speech and editing | Shared recorder | Verified on home page | Same audio API | Independent settings, local synthetic [speech run](../evaluation/step19_7e_speech.json) |
| Extraction | Seven personal facts | Same extraction plus durable goal | Shared general facts | [Paired comparison](../evaluation/step19_7e_results.json) |
| Workflow | Generic unavailable reply | Personalized review and optional edits | Fictional service selection | Common graph with distinct authorization in nodes and separate stores |
| Confirmation | Individual field prompts | Confirm displayed details, edit, review, prepare or continue | Service-directed prompts | [API journeys](../evaluation/step19_7e_journeys.json) and browser runs |
| Enrollment | Limited direct replies | Optional attendance edit with scoped recovery | May ask as a service follow-up | Citizen flow never needs attendance for eligibility. See test_citizen_preparation.py |
| Income | Existing normalization | Scoped changes, ownership and period choices | Fictional reassessment | Citizen correction replaces the current amount without selecting a service |
| Documents | Volunteered observations | Retained, including missing and later received | Pack-specific checklist | No unsupported citizen obligations |
| Persistence | Opt-in, missing support goal | Goal, pending choices, confirmed fields and correction flags survive restart | Temporary only | [Restart evidence](../evaluation/step19_7e_restart.json) |
| Overview | Static placeholder | Reads active report and shows preparation steps | Demo journey state | Shared report hook and [mobile screenshot](step19-7e/chrome-mobile.png) |
| Reports and print | Seven facts | Eight facts with source, correction and confirmation indicators | Can include evidence and readiness | Shared sheet, server-owned projection and [corrected print](step19-7e/corrected-print.png) |
| Response label | Generic mock fallback | Actual processing route or saved information | Dedicated demo labels | Browser traces and responseSource tests |
| Knowledge | No approved pack | Remains unavailable | Dedicated loopback development entry point | No citizen retrieval or policy evaluation for this preparation route |
| Evaluation | Historical metrics | Aggregate parity panel | Historical and demo metrics preserved | [Dashboard](step19-7e/dashboard.png), development check and local access guard |

## Request and storage boundaries

React sends reviewed text to /api/v1/chat. Pydantic validates language, length, optional selection and revision. The citizen website sends local_only for every turn. The request-scoped backend switch bypasses provider calls even for ambiguous browser text. General API clients retain the existing optional classifier when they omit that flag. For such clients, an unknown intent without deterministic conflicts and with a configured provider can send the current message to Groq. No complete history or audio is part of that prompt. Keep local_only enabled for private input. The HTTP route disables transient retries. The default provider timeout is 20 seconds. Schema validation and local templates constrain the result. A successful semantic classification is labelled as intent analysis with a local reply. A timeout uses the fallback route. Provider availability, failure and success were tested with mocks. No live provider status was checked.

Both workflows use the same parser, number handling, merge logic, confirmation helpers and session-bound selection validation. The question identifier includes the interactive scope, session, turn, field, choices, language and revision. The owner cookie or session header and revision check remain mandatory where applicable. A save returns the new question for the updated revision. The list endpoint continues to expose only metadata. SQLite stores validated context flags and current facts, excluding raw recordings, transcripts and superseded monetary values.

Unknown request fields are rejected. Two historical clients send a boolean development hint, sometimes with a service ID. The public validator discards those hints before constructing the request model, preserving their existing HTTP contract. They cannot enable another workflow. Public clients may choose a UUID. Even identical UUIDs across the two experiences refer to separate state. The regression suite checks this with different people and grades. The demo, lab and evaluation have separate development entry points. Production startup was tested with those features disabled.

## Measured results

The [paired fixtures](../evaluation/step19_7e_cases.json) include 84 development scenarios adapted from Step 19.7C, including the exact paragraph and damaged replies, and 36 separately authored frozen scenarios. There are 40 per language and 186 turns per mode. The runner validates a digest. Expected facts were frozen before implementation. These are scripted cases with shared templates, not independent citizen recordings. The demo comparison limits retrieval to lexical and graph methods for repeatability. The real browser demo uses its normal configuration.

| Measurement | Citizen before | Citizen after | Demo after |
|---|---:|---:|---:|
| Exact projected facts | 98/120 | 111/120 | 114/120 |
| Frozen | 26/36 | 30/36 | 30/36 |
| Eight-field cases | 0/9 | 7/9 | 7/9 |
| Corrections | 7/9 | 7/9 | 7/9 |
| Precision | 303/305 | 316/318 | 325/327 |
| Recall | 303/336 | 316/336 | 325/336 |
| Entity F1 | .9454 | .9664 | .9804 |
| Expected conflicts | 118/120 | 118/120 | 118/120 |
| Identical question repeats | 3 | 0 | 3 |
| Median / p95 workflow ms | 2.54 / 3.86 | 2.95 / 5.04 | 4.35 / 8.36 |

[Before](../evaluation/step19_7e_baseline.json) and [after](../evaluation/step19_7e_results.json) include per-case failures. Exact scoring compares the targeted field dictionary, including known document states. Conflict agreement is a limited clarification measure. The report check measures retention of present non-document values, so 120/120 does not mean every expected fact was extracted. No incorrect enrolled or available positive and no citizen service-data exposure were observed. Fact agreement rose from 104 to 117 pairs. In three cases the demo asked for annual family income and the citizen assistant asked about class. The same bare number was left unassigned by the citizen site. The frozen failures include two mixed education paragraphs, an age expression, a document negation and two income corrections that retained the prior amount. Check ambiguous corrections in the report.

All 36 HTTP journeys met their declared targets and rejected another owner's report request. The suite checks local routing on every journey. It uses FastAPI TestClient and isolated temporary SQLite. Separate real browser checks exercised [Chrome](../evaluation/step19_7e_chrome.json) and [Edge](../evaluation/step19_7e_edge.json) including keyboard selection, reload, a fresh Edge process with the same consent cookie, restored fields and deletion of the test session. A separate two-process test measured startup at 4.46 s and restart at 3.37 s. All eight pending fields were confirmed after restart. One early baseline automation attempt lost access to its disposable profile after saving. Its synthetic record may remain until normal expiry. No unrelated owner records were inspected.

Chrome and Edge printed all eight English values. After the correction, Chrome also printed Hindi and Hinglish summaries. The tests verified all eight rendered rows, numeric content, case reference, tags, fictional-service exclusion and absence of the old amount. Localized text extraction checks are narrower than the English checks. The corrected English PDF was one page and the Hindi and Hinglish PDFs were two pages. Print times include PDF parsing. Accessibility tags and keyboard actions do not establish full screen-reader conformance.

The original Chrome reply took 55 ms before and 53 ms in the recorded final run. Edge took 126 ms. These are individual observations. A 21-run exact-input profile measured a 4.05 ms warm workflow median, including 1.56 ms median extraction, 0.020 ms merge and 0.047 ms knowledge-gate handling. It never entered semantic retrieval. The [real demo](../evaluation/step19_7e_regression.json) took 12.95 s on the first turn and 36–63 ms thereafter. The previous 25–37 s observation concerned cold demo work. Local embedding/model loading and machine load can dominate cold requests. These runs establish no guaranteed startup improvement.

The synthetic browser run used Whisper Base for English and Auto and IndicConformer multilingual RNN-T for Hindi and Hinglish. The Hindi fallback configuration remains available. A primary-model outage was not forced. The English retry retains the original draft. Check names, negations and currency before submission. No physical microphone was activated. The measured clips do not address the Step 19.7D generalization gap.

## Reproduction

Use the existing environment, local speech models and cached synthetic fixtures. Start the development servers with the documented demo, speech and evaluation settings. Run from the repository root. The offline test switch is process-local.

```powershell
$py = 'backend/.venv/Scripts/python.exe'
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:RUN_E5_INTEGRATION = '1'
& $py -m pytest -q
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
& $py evaluation/run_step19_7e.py check
& $py evaluation/run_step19_7e.py profile
& $py evaluation/run_step19_7e_journeys.py
& $py evaluation/verify_step19_7e_restart.py
foreach ($mode in 'chrome','edge','speech','regression','dashboard') {
  python evaluation/verify_step19_7e_browser.py $mode
}
```

Browser runs use system Python with Playwright, Chrome, Edge and pypdf. They regenerate the corresponding E traces and screenshots. The paired check leaves the frozen baseline and result files untouched. Benchmark artifacts are cached by the backend, so restart it after replacing measurements before capturing the dashboard.

## Step 19.7F.1 · Citizen case file

Follow the [F.1 original-site walkthrough](step19-7f1/README.md). Use reviewed text or keyboard choices. The school and SVMCM helpdesk can resolve missing proof, exceptions and cycle questions. The current case updates on correction. Earlier messages stay in the chat history. No award decision is issued.
