# Context and reviewed speech · Step 19.7C

The student guide is fictional. A pathway is an example for preparing information. It grants no assistance and submits nothing. Use [the local demo](http://127.0.0.1:5173/demo) to exercise it. The ordinary assistant does not have access to these fictional rules.

## The reported failure

The following typed replay is identical to the supplied editor text, including the missing punctuation.

> Mera beta gyarahvin kaksha mein padhta hai mere parivaar ki saalana aay dedh lakh rupaye hai mere bete ko dasvin mein athattar pratishat ank milaa hai mujhe uski padhai ke liye aarthik sahayata chahiye

At b3dc2dd Chrome replied “Abhi kaunsi class mein hain?” and showed four known details, a class conflict, no exam or marks and no checklist. See [before](step19-7c/before.png), [after](step19-7c/after.png) and case d91 in the [baseline trace](../evaluation/step19_7c_before_trace.jsonl). The user supplied a transcript, not audio. The original microphone waveform, native-script decode and the original network request cannot be reconstructed.

| Stage | Diagnosis and verification |
|---|---|
| Recording, recognition and review | Hindi uses the local multilingual RNN-T when available. Roman display derives from the original. Both displays the original alongside the Roman editor. Playwright checked the actual POST against the unedited paragraph. A separate fake-device run used local synthetic WAVs. |
| Language, preprocessing and numbers | Hinglish was detected correctly. The original percentage span at offsets [118,136) yielded 78. Dedh lakh independently yielded 150000, INR, annual, family. No numerical overwrite occurred. |
| Intent and scope | The deterministic classifier found an education assistance request. The conflict merger then exposed clarification. An 80-character lookaround crossed a predicate boundary and read “chahiye” as a target for the marks. The earlier “padhta” also reached the Class 10 mention. |
| Roles | The slots were already separate. Without a result cue both classes entered the current slot. The extractor rejected both competing classes. The result filter excluded the target. Now predicate boundaries isolate the help request and historical result. “milaa” is also an achievement cue. |
| Merge and LangGraph | Previously the conflict branch stopped before discovery. Memory retained son and the three income fields. The revised result has seven factual fields plus previous-result context. Completion aliases remain tentative and do not imply graduation. No enrollment or age was inferred. |
| Retrieval and assessment | In the isolated demo, lexical, E5 and graph retrieval identify fictional candidates. Direct source checks and the existing income condition select A only after confirmation. The next confirmation is the previous result, then the missing student status. No LLM compares rules. |
| Responses and reports | The class conflict and missing rows originated upstream. The case builder faithfully projected them. It now also shows the requested support in interactive mode. The browser rebuilt the report and printed fresh evidence after switching to B. No stale income appeared in the revised PDF. |

The first answer in the browser was “Aapka beta abhi Class 11 mein hai. Class 10 mein 78% marks mile. Kya family ki income ₹150000 saalana hai?” Saying “Ji haan” selects Pathway A. Saying “Haan sahi hai” confirms 78%. The next question is “Student enrolled hai, apply kar raha hai ya guardian ki care mein hai?” Give only the status you intend to test.

## State and safety

- Predicate-aware splitting uses bounded slices of the original string. It retains decimal punctuation, source expressions and numeric offsets. It distinguishes ongoing study, past classes, completed studies, exam results and intended classes. It cannot resolve every pronoun or time expression.
- Age, CGPA, past class and intended class are optional fields in the structured and saved JSON contracts. Old rows need no schema rewrite. Unrelated speaker age is excluded from student memory. No CGPA conversion is assumed. Valid obtained/total ratios are calculated before percentage classification. A bare ratio can require clarification. Invalid denominators cannot supply marks.
- A fact remains self-reported until confirmed. Conflicts hold separate proposed values. An explicit correction invalidates previous confirmation and derived assessment. The existing provenance, correction history, revision check and owner isolation remain in place. A different child requires selection. The demo stays temporary. Consented SQLite restart tests use the separate persistent workflow.
- A currency-specific confirmation is accepted only for an open currency proposal. An ambiguous capital L requires confirmation. Income alone opens a question about school support. If a needed amount remains unanswered, the user can type digits or skip. Repeated unresolved answers still reach the existing incomplete-report option.
- Proof names use bounded aliases, shared with the graph-scoped lookup only for the matching proof. “Mere paas aae pramaan patra nahi hain.” now means missing income certificate. No global spelling substitution occurs. A single explicit later receipt can supersede an earlier absence. Uncertain, pending, expired and contradictory observations remain separate.
- Deterministic processing runs first. Interactive demos force offline extraction. The optional provider takes only an unresolved intent, with a closed schema. Unsupported specific service, correction or authority guesses require clarification. A mock with fabricated income failed validation. No provider can supply values for a threshold or change a policy.
- Append joins reviewed text with punctuation and spacing. Duplicate suffixes and additions beyond 2,000 characters are blocked with a message. Undo restores the exact prior text until the next edit, replacement, reset or submission. Existing cancellation invalidates old requests. Submitting during a recording cancels it. Nothing is sent automatically. See [append](step19-7c/append.png) and [mobile review](step19-7c/review-mobile.png).

## Measured outcomes

Cases and expectations were fixed before changing the backend. The runner checks a SHA-256 digest after newline normalization. Each split uses separate sessions. There are 60 cases per language, 135 development cases, 45 separately constructed held-out cases and 240 messages in 180 sessions. Some development cases are controlled variants. These are targeted scripted checks, not population accuracy estimates.

| Measure | b3dc2dd | First implementation | Revised |
|---|---:|---:|---:|
| Complete case | 105/180 | 167/180 | 169/180 |
| Development | 78/135 | 133/135 | 135/135 |
| Independent frozen | 27/45 | 34/45 | 34/45 |
| English | 37/60 | 57/60 | 57/60 |
| Hindi | 34/60 | 54/60 | 55/60 |
| Roman Hindi or Hinglish | 34/60 | 56/60 | 57/60 |
| Intent, explicitly labeled | 8/15 | 14/15 | 14/15 |
| Entity precision | 95.97% | 99.14% | 99.36% |
| Entity recall | 79.71% | 96.86% | 97.70% |
| Entity F1 | 87.09% | 97.99% | 98.52% |
| Exact final fact set | 109/180 | 168/180 | 170/180 |
| Three or more expected facts | 37/88 | 80/88 | 81/88 |
| Current class | 86/99 | 98/99 | 98/99 |
| Exam class | 21/27 | 27/27 | 27/27 |
| Percentage | 29/48 | 47/48 | 47/48 |
| Income amount | 29/36 | 35/36 | 36/36 |
| Missing income certificate | 7/9 | 9/9 | 9/9 |
| Correction cases | 10/15 | 13/15 | 14/15 |
| Retained previously correct values | 47/47 | 47/47 | 47/47 |
| Unexpected conflict | 16/180 | 1/180 | 1/180 |
| Redundant final question | 10/180 | 1/180 | 1/180 |
| Identical consecutive prompt | 20/60 | 20/60 | 0/60 |
| Unsupported claim pattern | 0/240 | 0/240 | 0/240 |
| Multi-turn task | 37/51 | 47/51 | 48/51 |

Complete means an exact final fact set and conflict keys, applicable labeled intent and pathway checks, no detected positive claim and no redundant final prompt. The first pathway check expects a financial confirmation. Multi-turn pathway checks require selection and a checklist. Replays score the conversational goal, not completion of every possible document. Field scores use cases where the field is expected. Precision and recall compare final key/value pairs excluding internal marks context. F1 uses twice the matched pair count divided by actual plus expected. Retention only tests facts captured correctly on turn one and still expected. Redundancy is a proxy for a prompt about an expected, certain field without required confirmation. Identical wording is a separate proxy. Alternative input instructions can still concern an unanswered question. Pattern checks cannot prove absence of every possible unsafe claim.

Development review after the first run addressed a Hindi receipt, a job statement incorrectly treated as a job request, and repeated wording. No held-out sentence was used to tune the rules. The 11 remaining IDs are listed in the [revised results](../evaluation/step19_7c_revised.json). The frozen multi-turn score was 9/12, with one unexpected conflict and one redundant final prompt. Use the [per-turn evidence](../evaluation/step19_7c_revised_trace.jsonl) to inspect failures. The [dashboard](step19-7c/dashboard.png) reads fixed aggregate files only, behind the existing local demo gate. Recorded workflow traces compare stage outputs and show evidence and policy reasons.

The frozen mismatches involve age wording (f3, f18, f33), income period or ownership (f5, f27), an approval intent (f13), marks (f23), beneficiary resolution and class correction (f24, f38), intended versus current study (f26) and CGPA (f45). One case also differed on student status. No automatic decision should be based on these fields.

## Local speech and browser evidence

The [first eight synthetic negative-document decodes](../evaluation/step19_7c_audio.json) matched 7/8 original-script and 6/8 Roman document sets. The historical key `reviewed_fields` in this first run denotes machine transliteration with no human edits. After extending a contrastive possession rule to Roman Hindi, the [revised run](../evaluation/step19_7c_audio_revised.json) matched 7/8 in both scripts. This is a development replay of earlier recordings. It is not independent evidence. The remaining hi05 decode produced “haaee pramaan patra”, which is unresolved. Do not rely on similar-sounding words for official proof identification.

For those two sequential CPU runs, median WAV preparation was 51.1 and 32.6 ms, decoder initialization 15.89 and 9.11 s, first inference 8.56 and 3.03 s, warm median inference 1.72 and 1.47 s. Weights and routing were unchanged. The variation cannot be attributed to an ASR optimization. Isolated browser workers incur cold costs repeatedly.

Edge used the [real local IndicConformer route on synthetic audio](../evaluation/step19_7c_msedge_speech.json). It rendered the original and Roman scripts, exercised replace, keep, keyboard append, undo and multiple appends, then submitted the reviewed editor text. The unreviewed income segment contained “aae” instead of “aay”. A review edit restored the supplied paragraph including the support request. Do not assume the combined raw audio would have produced the same facts. The browser did not access a physical microphone.

Chrome's first cold demo submission took 35.07 seconds including model load. Edge's later run against the warm server took 437 ms for the same paragraph. The twelve follow-ups took 107–199 ms from editor submission to rendered answer. Edge also tested an empty form, loading state, an injected invalid response, successful retry, keyboard trace expansion, [speech comparison](step19-7c/comparison.png), deletion and mobile layout. No unexpected page errors or HTTP failures were observed. The harness ignores intentional aborted requests.

## Checklist and PDF verification

The first finance confirmation produces five displayed checklist rows, three applicable obligations and two unresolved conditional items. After confirming the score, information completeness is 3/4. For testing only, explicitly answering “enrolled” makes both conditional items applicable. After the missing proof statement, information completeness is 4/4, document readiness 0/5, evidence coverage 5/5 and document status completeness 1/5. Admission certificate, bank account proof, identity proof and marksheet remain unknown. These are different measures.

“Actually it is ₹4,20,000.” clears the prior assessment. Confirming selects B and opens a question about academic record clarity. The [A report](step19-7c/pathway-a.png) has six evidence sources and the [B report](step19-7c/pathway-b.png) has five. Chrome and Edge each printed three pages per report and checked amounts, both classes, marks, links and fictional notices. See [Chrome](../evaluation/step19_7c_chrome_exact.json) and [Edge](../evaluation/step19_7c_msedge_exact.json). The existing nine print examples also passed, including Hindi, English, Hinglish, alternative and exempt proofs, manual review and a four-page long report. The samples have 12–18 bookmarks.

## Latency

Wall-clock milliseconds on the local Windows CPU. The matched profile uses a punctuated, supported four-turn journey, one cold pass and six warm passes. Nested measurements overlap. Full workflow timing includes LangGraph. Combined timing includes building the report but excludes browser rendering.

| Warm median per call | Before | Updated |
|---|---:|---:|
| Numeric mention lookup | 0.376 | 0.549 |
| Deterministic extraction | 1.612 | 1.931 |
| Context merge | 0.015 | 0.016 |
| Graph search | 0.859 | 0.899 |
| Semantic search | 73.438 | 74.218 |
| Hybrid retrieval | 77.513 | 78.579 |
| Policy call | 1.519 | 1.567 |
| Document assessment | 4.812 | 5.018 |
| Response finalization | 0.097 | 0.102 |
| Workflow | 26.216 | 24.354 |
| Report projection | 22.501 | 12.853 |
| Workflow plus report | 50.088 | 37.155 |

The graph now precomputes permitted relationship sequences and stops after finding the first usable non-rule evidence path. Rule evidence still requires the governing requirement. A matched policy assessment is reused only within the same turn. Complete candidate sets in the same demo pack avoid unnecessary discovery on document follow-ups. No cross-session user data or query vectors are cached.

Cold journey time increased from 19.51 to 26.80 seconds, mostly E5 initialization. Across all 240 turns the historical, first and revised runs had warm medians of 23.026, 20.480 and 27.437 ms and warm p95 values of 159.129, 88.072 and 192.347 ms. Runs shared the laptop with other work. The baseline first message exited on a conflict in 107 ms. The repaired first message ran retrieval and took 29.04 seconds cold in the revised run. The all-case comparison shows no consistent end-to-end speedup. Warm profile improvements do not eliminate model startup cost.

## Reproduction

Use the existing offline environment and installed local models. Keep demo mode and the local speech flags enabled. Commands use PowerShell in the repository root. The browser scripts require the existing system Python with Playwright and pypdf.

```powershell
$py = 'backend/.venv/Scripts/python.exe'
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:RUN_E5_INTEGRATION = '1'
& $py -m pytest -q
& $py evaluation/run_step19_7c.py check
& $py evaluation/profile_step19_7c.py
& $py evaluation/audio_step19_7c.py
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
python evaluation/verify_step19_7c_browser.py exact
python evaluation/verify_step19_7c_browser.py speech
python evaluation/verify_step19_7c_browser.py controls
python evaluation/verify_step19_7c_browser.py lab
```

The check mode prints scores without writing benchmark files. The before, results and revised modes create new files exclusively. For baseline reproduction copy the runner, cases and profiler to a separate b3dc2dd checkout with the same local resources. Browser and audio scripts regenerate their own Step 19.7C evidence. No original speech recording is stored.

## Step 19.7D · Short-answer recovery

Enrollment proposals are scoped to school attendance. Short replies are resolved against the pending field. A negative answer to a proposed interpretation reopens the choices. A proof identity check cannot establish possession. See [methods, results and limitations](CONVERSATION_RECOVERY.md).

## Step 19.7E · Citizen preparation

The citizen preparation summary combines the seven personal fields and the requested education goal. An unexplained number after a class question remains ambiguous. It cannot establish annual family income. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).
