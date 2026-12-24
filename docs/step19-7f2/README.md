# Step 19.7F.2 · Contextual follow-ups

Verified on Windows on 24 December 2026 starting from clean main at `decb8a0e3850f86e88b7eaef0e82908867234466`. [Official source review](../OFFICIAL_KNOWLEDGE_SOURCES.md) · [Operating boundaries](../OPERATING_MODES.md) · [Fixtures and results](../../evaluation/step19_7f2/)

## Original site

Use the [F.1 opening and first six turns](../step19-7f1/README.md) on the [citizen site](http://127.0.0.1:5173/) with English UI, Hinglish replies and Both transcript. Try each example from that synthetic son's case. The test starts with education expenses, son, Class 11 now, Class 10 previously, 78%, ₹1,50,000, annual and family. The [baseline](../../evaluation/step19_7f2/baseline.json) captures the old rendered workflow's HTTP responses and report fields. Five new API regressions failed before implementation.

| Example | F.1 observed | F.2 |
|---|---|---|
| My income certificate expires next month | Expired | Future expiry with possession unknown |
| I am not applying for renewal, this is fresh | Renewal | Fresh |
| I have my admission receipt but my income certificate is missing | Asked for one document | Receipt reported available, certificate missing |
| Is there a scholarship for my sister? | Son's comparisons remained | Comparison hidden, continue or start separately |
| I am certain my income certificate is missing | Refused guarantee | Missing |

A single document status used to carry expiry and possession. The public parser now attaches a validity label to the self-report. A reported expiry today does not imply past expiry. An explicit ISO date is compared with an injectable local date. Ambiguous numeric dates prompt review. Relative statements describe the time of reporting and are not recalculated on resume. No validity period or authenticity is inferred. Observations travel in the existing SQLite context and item projections. A conflicting status preserves the prior observation. Some complex clauses and corrections require manual clarification.

Application terms and certainty used to match without considering the subject. Contrast and negation are now scoped before route selection. Renewal removes fresh evidence. Asking about the difference between routes requests clarification. A sibling, a second child or a request for oneself pauses personal comparisons. A helper can mention the existing student without changing that case. A separate case uses the existing restart confirmation. Save the original first. There are no named profiles. The parser is conservative about ambiguous pronouns and cannot resolve arbitrary family narratives.

The historical .2 close could not be independently substantiated on this pass. The .4 release leaves the fresh student close, institutional deadline and current opening unconfirmed. The indexed schedule was older than the previously recorded notice. The app does not assert that the earlier notice was wrong. An isolated test varies the catalog date and checks chat, case JSON and spoken output. Print uses that same card. The rendered PDFs were checked with the actual unconfirmed release.

## Synthetic replay

One coding agent wrote the expectations and prompts including requested examples. No independent human reviewers participated. The dev and held files were frozen before the parser change. Each language has 60 distinct normalized strings with no exact normalized overlap against the two F.1 text files. Translations share scenarios. The 40 [journeys](../../evaluation/step19_7f2/journeys.txt) vary intermediate actions after a common six-turn setup, then reuse a development follow-up. Each row supplies one or two interruptions. The scorer checks final state and projection, not every intermediate response.

| Reply language | Initial development | Initial held | Final development | Final held |
|---|---:|---:|---:|---:|
| English | 40/40 | 20/20 | 40/40 | 20/20 |
| Hindi | 38/40 | 20/20 | 40/40 | 20/20 |
| Hinglish | 38/40 | 20/20 | 40/40 | 20/20 |

[First run](../../evaluation/step19_7f2/initial.json) retained ISO date misses at indices 2 and 5. The identifier guard rejected a date after a certificate label. The exception now requires a bounded ISO pattern immediately followed by date or expiry language. [Regression run](../../evaluation/step19_7f2/final.json) improved journey endpoints from 38/40 to 40/40. An extra HTTP check subsequently caught incidental helper text falling through to generic profile clarification. The final code replayed the same outcomes after that fix.

Across 180 single follow-ups the targeted checks found 87/87 document outcomes including 24/24 two-document combinations, 15/15 future and 12/12 past expiry, 30/30 route outcomes including 12 unknowns, 33/33 beneficiary pauses, 12/12 authority refusals and 0/12 incorrect refusals on safe statements. Six other-year probes withheld checklist rows. No false income-proof availability in 54 negative, uncertain or validity-only cases. No forbidden dated or out-of-scope structured evidence in 180 checks. All 220 endpoint cards matched the report projection. These checks use response type, fields and selected text. They do not detect all possible unsupported prose or prove real-world accuracy. There is no independent universal negation score.

## Browser and timing evidence

[Chrome results](../../evaluation/step19_7f2/chrome.json) · [Edge results](../../evaluation/step19_7f2/msedge.json) · [Case before correction](chrome-before.png) · [Hindi report](msedge-hindi.png) · [Mobile](chrome-mobile.png) · [Student controls](chrome-student.png)

Both desktop browsers verified the exact opening, expiry, negated renewal, missing proof and receipt, certainty refusal, correction to ₹4,20,000, save, resume, deletion, keyboard selection and language changes. The 390 × 844 viewport was emulated. Each corrected English, Hindi and Hinglish PDF had two nonempty pages and seven link annotations. Checks included the guidelines URI, Devanagari extraction, no prior amount and no demo pathway. Rendered Hindi and controls were visually inspected. No page or console errors or monitored non-aborted request failures were observed. Native printer behavior, every glyph, all possible clipping and every external destination remain unverified.

| Timing in ms | Chrome | Edge |
|---|---:|---:|
| First chat | 737.5 | 473.1 |
| Expiry turn | 340.3 | 303.6 |
| Report EN / HI / Hinglish | 456 / 773 / 477 | 544 / 826 / 449 |
| PDF EN / HI / Hinglish | 286 / 543 / 273 | 345 / 715 / 449 |

[Process restarts](../../evaluation/step19_7f2/restart.json) took 7,624 / 5,180 / 5,200 ms across public, no-pack competition and public. One owner and disposable database were reused. Cross-mode report, resume, save, next turn and stale actions were rejected. This is one restart sequence. Browser scope invalidation was simulated separately.

The saved F.2 replay covered 529 workflow turns including seeds, 180 probes and 343 journey turns. First 101.403 ms, warm median/p95 7.85/21.84 ms, 220 report builds 3.77/5.89 ms. On the unchanged F.1 script the last run was 40/40 journeys at 11.503 ms first and 5.434/15.596 ms warm versus historical 30.262 and 11.206/33.22. Concurrent checks and cache state varied, so no speedup claim is warranted.

Chrome injected authorized cached synthetic hi01 into a fake input. Hindi decoding via Indic multilingual RNNT took 4,276 ms. The harness replaced the draft, typed the missing proof and switched to Hindi for the case file. Keyboard selections were separate. This is an edited workflow, with no claim of raw recognition accuracy or physical microphone performance.

## Other checks

926 backend tests passed with cached E5 and competition defaults. Frontend passed 64/64, lint and production build. Python and npm dependency checks passed. All 15 additional loopback probes passed against the final server. The dashboard summarizes the recorded snapshot.

Historical results included F 30/30 intents, 150/150 comparisons and 40/40 journeys, E 111/120 citizen and 117/120 paired, D 121/150 recovery, C 169/180 context, 19.5 120/120 exact, 7A currency amounts 111/111 and Step 17 40/40 reports. The 19.2 evaluator retained diagnostic misses. Legacy policy, document and report writers used temporary output. The guarded A-to-B demo exported three-page reports. The speech lab ran a guided comparison. The three fake-device retry checks cleared drafts after English Base 835 ms, Hindi RNNT 4,966 ms and Hinglish RNNT 1,718 ms. These times measure separate samples.

## Reproduction

Use the [F.1 shell safeguards and server switches](../step19-7f1/README.md) with the disposable database prefix changed to jansathi-f2-. Repeat the guard block in each shell before importing the app. Use the project Python 3.11.9 and existing browser-only Python 3.14 environment. Run the following from the repository root. Use a disposable checkout for browser and restart writers. The initial fixture result is exclusive-create and the baseline option belongs only on the original revision. Running the evaluator without arguments prints fresh results without changing files.

```powershell
& $py -m pip check
& $py -m backend.knowledge.public_scholarships
& $py evaluation/step19_7f2/evaluate.py
& $py evaluation/step19_7f2/probes.py
& $py evaluation/step19_7f2/restart.py
py -3.14 evaluation/step19_7f2/browser.py chrome
py -3.14 evaluation/step19_7f2/browser.py msedge
py -3.14 evaluation/step19_7f2/browser.py chrome voice
& $py evaluation/run_step19_7f.py
& $py evaluation/step19_7f1/evaluate.py
$env:CITIZEN_SERVICE_MODE='competition'
$env:RUN_E5_INTEGRATION='1'
& $py -m pytest -q --tb=short
& $py evaluation/run_step19_7e.py check
& $py evaluation/run_step19_7d.py check
& $py evaluation/run_step19_7c.py check
& $py evaluation/run_step19_5_text.py --frozen
npm.cmd --prefix frontend ls --depth=0 --offline
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

The historical F.1 walkthrough also shows how to redirect older browser output. Preserve old fixtures and aggregate files. No paid inference, live Groq, audio upload, model download or government submission was used.
