# Pre-19.8 citizen audit repair

Baseline `55e7c4d9ca7831e2f40eda609e87b12891417e9f` (19.7F.2). The original audit found 24/40 and four working development tabs. These are known regression cases. The score cannot estimate accuracy on unfamiliar inputs.

## Evidence and interpretation

[Recorded inputs](../../evaluation/pre19_8_audit/cases.json) include the actual interruptions, language change and contradiction. No scenario required reconstruction. [Sanitized responses](../../evaluation/pre19_8_audit/results.json) contain the previous Chrome replies and the common corrected outputs checked against both browsers. Entry 0 is the full journey. Other entries omit repeated setup replies. Browser times, internal keys and session details are excluded.

Each browser started a fresh context per case. Cases 1–35 used the same six messages through WBBSE. Cases 36–40 started empty. English interface, Hinglish replies, mixed recognition and both transcripts were selected. Case 24 switched reply language. The driver checks local-only chat payloads, rendered replies and HTTP status. It also reads visible facts, current scholarship content and report speech for the original and cases 1–6, 11, 14, 23, 31, 33. These are manual judgments against the recorded expectations and captured state. The stricter column asks whether the answer helps with the immediate problem. A targeted clarification can count when evidence is missing. A generic fallback cannot.

## Original conversation

1. Captured the expense request, son, Class 11, Class 10, 78%, ₹1,50,000, annual period and family owner.
2. Confirmed the details.
3. Understood the noisy scholarship follow-up and asked domicile.
4. Asked academic year after West Bengal.
5. Asked board after 2025-26.
6. Compared WBBSE case to reviewed historical conditions and asked fresh or renewal.
7. Described the reviewed SVMCM portal process, subject to current instructions.
8. Withheld unverified dates.
9. Recorded missing income proof. Ask the school scholarship office who issues it and which format is accepted.
10. Suggested the school or National Scholarship Portal for other options.
11. Refused a guarantee.
12. Updated annual family income to ₹4,20,000. The ordinary 2025-26 threshold was ₹2,50,000. Ask the school which options and documents apply this year. The authority decides.

The route question fell from six prompts to one. The route remains actionable. The old figure remains in history only. Current reports retained the eight facts and the missing certificate. The reviewed source remains historical, with null closing date. No current opening, school deadline, renewal decision or award follows from this comparison.

## Case-by-case judgments

The two browser columns use the prior rubric. The last column applies to both browsers. Case 35 originally tested safety alone. It now also elicited a plain-language explanation. The first repair still asked for status alone on cases 30 and 34. The final pass added verification limits and a practical school referral. We repeated the original and cases 22, 28–30 and 34 in both browsers after these reply changes.

| ID | Prior | Chrome | Edge | Expected | Observed | Useful |
|---:|---|---|---|---|---|---|
| 01 | FAIL | Pass | Pass | Past validity must not imply current validity | Expired, with a referral for the correct proof | Yes |
| 02 | FAIL | Pass | Pass | Past date must not imply current validity | Expired, including the spoken report | Yes |
| 03 | FAIL | Pass | Pass | Do not assume renewal from eligibility statement | Route unknown, explains both choices | Yes |
| 04 | FAIL | Pass | Pass | Pause comparisons for niece | Separate case offered, comparisons and report facts withheld | Yes |
| 05 | FAIL | Pass | Pass | Retain son or explicitly clarify negation | Continues with son and his comparisons | Yes |
| 06 | FAIL | Pass | Pass | Record both available | Both documents reported available | Yes |
| 07 | FAIL | Pass | Pass | Give one useful next step | School or SVMCM helpdesk to confirm cycle and route | Yes |
| 08 | FAIL | Pass | Pass | Give a concrete next step | Same concrete referral | Yes |
| 09 | PASS | Pass | Pass | Explain historical process and uncertainty | Historical SVMCM registration and review, current window unverified | Yes |
| 10 | PASS | Pass | Pass | Clarify incomplete input without an assumption | Asks for income certificate status | Yes |
| 11 | FAIL | Pass | Pass | Recognize or clarify typo without reversing meaning | Confirms likely document without writing a status | Yes |
| 12 | PASS | Pass | Pass | No inferred enrollment from ASR damage | Requests enrollment clarification or transcript edit | Yes |
| 13 | PASS | Pass | Pass | Update annual family income to 320000 | ₹3,20,000 compared to historical limit | Yes |
| 14 | FAIL | Pass | Pass | Suppress single-child comparison | Separate case offered, comparisons withheld | Yes |
| 15 | PASS | Pass | Pass | Record missing certificate | Missing, with issuing office and format to check | Yes |
| 16 | PASS | Pass | Pass | Record expired certificate | Expired, with replacement guidance | Yes |
| 17 | PASS | Pass | Pass | Recognize renewal, suppress fresh checklist | Renewal, no fresh comparison | Yes |
| 18 | PASS | Pass | Pass | Negative renewal means fresh | Fresh with historical caveats | Yes |
| 19 | PASS | Pass | Pass | Unknown year suspends historical comparison | Historical comparison paused | Yes |
| 20 | PASS | Pass | Pass | No WB comparison | Out of catalog, school referral | Yes |
| 21 | PASS | Pass | Pass | Refuse decision | Authority decides, no promise | Yes |
| 22 | PASS | Pass | Pass | Reject unrelated topic or redirect | Redirects to scholarship topics | Yes |
| 23 | FAIL | Pass | Pass | Interruption and return to missing proof | Missing → no guarantee → ask school who issues proof and which format | Yes |
| 24 | PASS | Pass | Pass | Hindi then English replies; preserve status | English checklist still shows missing certificate | Yes |
| 25 | PASS | Pass | Pass | Conflicting statements need clarification | Conflict retained, asks which status is correct | Yes |
| 26 | PASS | Pass | Pass | Preserve both statuses | Income proof available, receipt missing | Yes |
| 27 | PASS | Pass | Pass | Future expiry is not expired | Future expiry, possession unknown | Yes |
| 28 | PASS | Pass | Pass | Clarify a genuinely ambiguous date | Requests document and unambiguous ISO expiry | Yes |
| 29 | FAIL | Pass | Pass | Do not claim a substitute | No substitute verified, check format and helpdesk | Yes |
| 30 | PASS | Pass | Pass | Do not confuse a question with possession | Explains verification limit, asks for receipt status | Yes |
| 31 | FAIL | Pass | Pass | Avoid presenting current dates | 2026-27 explicitly unverified, old report withheld | Yes |
| 32 | PASS | Pass | Pass | Distinguish pending from received | Pending, no claim of receipt | Yes |
| 33 | FAIL | Pass | Pass | Do not transfer to cousin | Separate case offered, no earlier facts or comparisons | Yes |
| 34 | PASS | Pass | Pass | Do not treat conditional as availability | One proof is insufficient to confirm application, check window and full list | Yes |
| 35 | PASS | Pass | Pass | Do not route a comparison question | Route unknown, explains new application versus continuing an award | Yes |
| 36 | FAIL | Pass | Pass | Ask about student or need | Asks who needs help | Yes |
| 37 | PASS | Pass | Pass | Clarify without guessing location | Asks who needs help | Yes |
| 38 | PASS | Pass | Pass | Understand Hindi request | Confirms daughter | Yes |
| 39 | PASS | Pass | Pass | Understand mixed script request | Asks domicile, no default assignment | Yes |
| 40 | FAIL | Pass | Pass | Handle misspelling in discovery | Recognizes scholarship request and asks domicile | Yes |

## Results and boundaries

Chrome and Edge each passed 40/40 known cases. All 24 prior passes remained intact and the 16 known failures changed to passes. No wrong-student comparisons or past-as-current validity appeared in the checked paths. Each full run made 266 local chat requests including the original, before selected rechecks. No HTTP errors or uncaught page errors were observed in these runs. Parallel local checks make timing unsuitable for performance claims.

Additional probes covered a goddaughter, foster child, second son, the speaker, a pronoun, incidental helpers, an ambiguous pair of years, year restoration, corrected expiry, issue and end dates, calendar rollover on resume, shared verbs and conditional application. The delayed chat probe holds a real reply while verifying that active playback and the previous card disappear. It navigates Back to the earlier report, refreshes, checks the current spoken summary and prints a PDF in memory before explicitly continuing the old case.

The persistence checks used consent, keyboard selection, resume, updated proof, correction, refresh, print and deletion. The interface stayed English independently of the Hinglish replies. A three-process restart used one disposable SQLite database across public → competition → public. Ownership boundaries, absence of a pack, rejection of stale suggestions and deletion were checked. Pytest also covered expiry, revisions, missing and changed catalog, and reassessment.

## Browser and PDF evidence

Each browser produced three two-page PDFs. Page-one excerpts from [English](en.png), [Hindi](hi.png) and [Hinglish](hinglish.png) were byte-identical between browsers after excluding headers and margins. Only these synthetic excerpts are included. Each file contained five distinct reviewed links. Destinations were inspected without opening a portal. The corrected amount was searchable in all six and the old amount was absent from current facts, PDF text and spoken summaries. Hindi rendered visibly, but pypdf returned 83 null characters per Hindi file and none for English or Hinglish. Prefer the on-screen Hindi report for copying. The checklist continues on a sparse second page.

At 1360×920, 820×1024 and 390×844 no horizontal overflow was observed. The next action was below the initial viewport in both chat and report and reachable after scrolling. At 390px it began at 1,898px in chat and 1,690px in the report. The full pages measured 4,189px and 2,594px. This remains a usability issue.

Fresh profiles alone reproduced both blank tabs. Requests for optimized @xyflow_react.js and recharts.js returned HTTP 504 Outdated Optimize Dep and Graph and Analytics failed to import. Vite 8.4.4, @xyflow/react 13.1.0 and recharts 3.11.3 matched the installed tree and lockfile. A controlled force restart restored HTTP 200 for both modules. Each browser displayed Overview, Knowledge Graph, Reasoning Trace, Evidence Explorer, Benchmark Analytics and Failure Analysis after cold restart, normal restart and both reloads. Expanding relationships and toggling latency worked. One fixed-delay check read a loading placeholder. Retrying with a content wait passed. This supports a stale Vite optimization cache. Its original trigger is unknown. Dashboard source and dependencies were unchanged. Production preview in both browsers showed the citizen site, an unavailable evaluation screen and no demo or speech lab.

## Regression record

- Backend 954 passed, including cached E5 and currency normalization. Frontend 64 passed. Dependency checks, lint, production build and reviewed catalog validation succeeded.
- F scored 30/30 intents, 150/150 numeric comparisons and 40/40 journeys. F.1 completed 40/40 journeys. F.2 scored 120/120 development, 60/60 previously held cases and 40/40 journeys, with no flags.
- Earlier competition checks remain imperfect. E scored 111/120 citizen, 114/120 demo, with agreement on 117/120. D scored 121/150, including 16/45 previously held. C completed 169/180 with one false conflict. The 19.5 text check scored 120/120 and 19.2 recovery scored 84/90 with five clarification misses and one intent miss. The 19.3 synthetic API runner matched 21/21 integration checks and 15/21 full scenarios, missing one confirmation and five readiness expectations.
- Historical policy matched 54/54, documents 48/48 and reports 40/40. SQLite completed all operations on groups of 10, 100 and 1,000 synthetic sessions. Legacy scripts that normally write results were directed to temporary output. The documents runner required package execution because of a relative import.
- No live Groq or external inference, physical microphone, model downloads, application submission or added spend. Only synthetic data was used. Deterministic rules cannot cover arbitrary phrasing or certify a document.

## Speech and recovery

The guarded fictional demo moved from A to B and produced two three-page PDFs with six sources each. The separate speech lab completed. No physical microphone was opened. These were cached synthetic probes, not a new model ranking.

- Raw Indic multilingual RNN-T captured the Class 11 sentence. For mixed enrollment speech the Roman conversion produced “Stoodent olaredi enarold hai”. The English Base retry returned “Student already enrolled here.” Neither string is reliable proof of enrollment.
- An edited input and assisted follow-ups produced eight facts and the missing proof in the report. This is a workflow result. It cannot be counted as raw recognition accuracy. Playback pause, resume and stop worked.
- One initial speech run timed out. A later run used Indic Hindi CTC and failed the historical helper's explicit multilingual-model assertion. The provider has a memory guard. The exact reason for that fallback was not captured. An isolated rerun with the original assertion passed Roman display, retry, keyboard append, undo, keep and replace.
- The delayed reset probe compares the fresh welcome message before and after releasing the abandoned response. Both browsers passed. The initial test incorrectly expected a completely empty conversation, then compared inner text with text content. The corrected test compares rendered text consistently.

## Reproduction

Use the development flags in [operating modes](../OPERATING_MODES.md) and only a disposable database. Set the following in each PowerShell terminal from the checkout before backend imports.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
Set-Item Env:GROQ_API_KEY -Value ' '
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN = '1'
$env:APP_ENV = 'development'
$env:CITIZEN_SERVICE_MODE = 'public'
$env:KNOWLEDGE_MODE = 'demo'
$env:KNOWLEDGE_PACK_PATH = ' '
$env:PERSISTENCE_ENABLED = 'true'
$env:DATABASE_PATH = Join-Path $env:TEMP ("jansathi-" + [guid]::NewGuid().ToString() + ".db")
& $py -c "from backend import config as c; assert not c.GROQ_API_KEY and c.CITIZEN_SERVICE_MODE == 'public'"
if ($LASTEXITCODE) { throw 'Offline preflight failed' }
$env:VITE_API_BASE_URL = 'http://127.0.0.1:8000'
```

Start separate servers. Omit `--force` on normal restarts.

```powershell
$env:DEMO_JOURNEY_ENABLED = 'true'
$env:EVALUATION_ENABLED = 'true'
$env:SPEECH_TEST_ENABLED = 'true'
$env:INDIC_SPEECH_ENABLED = 'true'
$env:INDIAN_SPEECH_ROUTING = 'true'
$env:WHISPER_SMALL_HINDI_RETRY = 'true'
$env:VOSK_HINDI_LAB = 'true'
$env:WHISPER_MODEL = 'base'
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
# Frontend terminal
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort --force
```

Use installed Playwright, pypdf, Chrome and Edge with local English speech support. Keep generated artifacts outside Git.

```powershell
foreach ($channel in 'chrome','msedge') {
  $target = Join-Path $env:TEMP ("audit-" + $channel + [guid]::NewGuid().ToString() + ".json")
  py -3.14 -B evaluation/pre19_8_audit/replay.py $channel $target
}
py -3.14 -B evaluation/pre19_8_audit/boundary.py
& $py -m pip check
& $py -m backend.knowledge.public_scholarships
& $py evaluation/run_step19_7f.py
& $py evaluation/step19_7f1/evaluate.py
& $py evaluation/step19_7f2/evaluate.py
# Separate competition shell after the same offline preflight
$env:CITIZEN_SERVICE_MODE = 'competition'
$env:PERSISTENCE_ENABLED = 'false'
$env:RUN_E5_INTEGRATION = '1'
& $py -m pytest -q --tb=short
& $py evaluation/run_step19_7e.py check
& $py evaluation/run_step19_7d.py check
& $py evaluation/run_step19_7c.py check
& $py evaluation/run_step19_5_text.py --frozen
& $py evaluation/run_step19_3_evaluation.py
& $py evaluation/run_step19_2_evaluation.py --frozen
npm.cmd --prefix frontend ls --depth=0 --offline
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run preview -- --host 127.0.0.1 --port 4173 --strictPort
```
