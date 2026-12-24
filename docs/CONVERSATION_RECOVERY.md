# Step 19.7D · Recovering short answers

The student-support demo uses fictional rules. It cannot decide official eligibility, authorize payments or connect a human agent.

## Reproducing the failure

In the pre-change Chrome replay, the paragraph in [the typed trace](../evaluation/step19_7d_typed.json) and two “Ji haan” replies reached a multi-choice student status question. “Stoodent olaredi enarold hai” repeated it. “Stoodent an hain. Stoodent olaredi inad hain” led to referral and cleared the pending field. See [the original replay](step19-7d/before.png). The enrollment matcher relied on conventional spellings. A bare affirmation could not identify a choice. The generic two-attempt exit treated a recognition problem as missing information.

The original microphone signal, duration, microphone selection, decoder logs and edits were unavailable. The user's text is regression input. In a separate offline test, the synthetic 1.93 s enrollment clip produced **स्टूडेंट ऑलरेडी एनरोल्ड है** from IndicConformer 600M Hindi RNN-T. Roman display produced **Stoodent olaredi enarold hai**. This isolates a transliteration and interpretation problem even when the Hindi sounds survive decoding. Noise and acoustic errors remain possible in the original incident. [Edge replay](../evaluation/step19_7d_voice.json) uses synthetic audio, an editable paragraph reviewed against the fixture, the short recording, a local English retry and user confirmation. The chosen text is checked against the outgoing payload.

## Interaction and boundaries

- After confirming income and marks, the demo asks if the student is currently attending school. It uses the known relationship. Direct statements and explicit confirmation remain distinct.
- The recovery handler checks the active question, conflicts, negation, subject and language before matching short status replies. A bounded consonant and spelling comparison can propose enrollment. Only the user's answer establishes it. Severe damage keeps status choices available. “Not sure” allows a partial journey. Previous attendance and pending admission carry context without creating policy categories.
- Short document replies apply to the current proof. A possibly misheard proof name is checked separately from possession. Missing, expired, applied for and unknown remain distinct. Always review negative words, especially across decoders. Missing negation cannot be reconstructed reliably.
- The server returns expected field, question kind, choices, attempt count, pending confirmations and revision when available. It derives the question identifier from the session and turn. Selection is validated against current state inside the temporary transaction or against restored state with a revision check on write. A label cannot override its canonical answer. The existing owner check remains required. Stale selections return HTTP 409. Free-text questions can have no choices.
- The newest question has localized buttons with visible keyboard focus and 44 px minimum height. Sending retires the controls. Typed corrections, review, speech and language selection remain available. Saved citizen sessions restore a new question identifier. The fictional demo remains temporary.
- Hindi and Hinglish retain the local RNN-T route. For a pending status, confirmation or document question and a successful Hindi or Hinglish clip up to 12 s, English retry uses Whisper Base on this development configuration. The in-memory recording expires after 60 s or is consumed on retry. Keep the draft or replace it after checking the alternative. No automatic resend, merge, approval or background model ensemble. Empty input requires recording again. Existing Hindi retry remains available when offered.

## Text results

The [150 cases](../evaluation/step19_7d_cases.json) have a runner-checked digest. The 45 frozen items were separated before development and scored after development. All are authored fixtures with shared conversation prefixes. No independent human speech corpus was collected.

| Expected state after reply | Before | After |
|---|---:|---:|
| All | 61/150 | 121/150 |
| Development | 46/105 | 105/105 |
| Held out | 15/45 | 16/45 |
| English | 20/50 | 39/50 |
| Hindi | 22/50 | 41/50 |
| Hinglish | 19/50 | 41/50 |
| Enrollment | 33/96 | 77/96 |
| Proposal expected | 0/12 | 10/12 |
| Document | 8/27 | 20/27 |
| Incorrect enrolled, available or yes | 5 | 0 |
| Same question repeated | 32 | 6 |
| Clarification flag | 9 | 62 |

All 29 remaining mismatches stayed unresolved. The narrow rules generalize poorly to unseen wording, particularly pending states, changes over time and implicit periods. A correct clarification or abstention counts only if expected. A negative numeric confirmation is scored by the uncertain field. These are state checks, not word accuracy. Median and p95 turn latency on the recorded runs were 28.17/37.02 ms before and 28.95/36.05 ms after with lexical and graph retrieval. Timing depends on concurrent CPU load. See [before](../evaluation/step19_7d_before.json) and [after](../evaluation/step19_7d_results.json).

## Synthetic speech on local Windows CPU

Twenty short SAPI and Piper samples use the [same references](../evaluation/step19_7d_audio_cases.json) for each clean comparison. Raw and normalized word error rates aggregate edits over reference words. Script and spelling differences incur errors. Single-answer F1 counts each resolved expected value as one label, with open answers and pending proposals treated as abstentions. Status includes 13 questions and proof negation includes only two. Timings are recognition wall time in milliseconds, excluding input preparation and model loading. Peak is process working set in MiB. [Measurements and per-item outcomes](../evaluation/step19_7d_audio.json)

| Decoder | Raw / normalized WER % | Answer | F1 | Status | Negation | Median / p95 ms | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Indic multi RNN-T | 70.4 / 52.6 | 8/20 | .571 | 4 | 2 | 907 / 1936 | 2594 |
| Indic Hindi CTC | 76.5 / 57.7 | 6/20 | .462 | 3 | 2 | 498 / 914 | 817 |
| Vosk Hindi | 72.8 / 55.1 | 7/20 | .519 | 4 | 1 | 1719 / 3150 | 326 |
| Whisper Base English | 71.6 / 57.7 | 9/20 | .621 | 6 | 0 | 1624 / 5403 | 457 |
| Whisper Base auto | 69.1 / 65.4 | 9/20 | .621 | 6 | 0 | 3068 / 3807 | 457 |
| Whisper Small English | 69.1 / 51.3 | 9/20 | .621 | 6 | 0 | 1802 / 5425 | 992 |
| Whisper Small auto | 53.1 / 29.5 | 8/20 | .571 | 5 | 0 | 3374 / 10491 | 992 |

The partial Small Hindi trial stopped after seven completed clips, zero correct, median 12.53 s and maximum 136.48 s. It is excluded from matched comparisons. RNN-T startup took 7.41 s and first recognition took 6.09 s. Base startup took 1.17 s. RNN-T also matched 8/20 at 1.14× speed and 8/20 with seeded 10 dB noise. Silence produced no answer. No incorrect positive or incorrect yes confirmation was observed on the matched audio set.

Voice alone resolved 8/20 clean RNN-T replies. Simulating English Base retry only on the remaining 12 recovered 8/12, for 16/20 total. Auto Base and English Small each recovered 7/12. A separate scripted user selecting the known intended option recovered 10/12 after RNN-T, for 18/20. The remaining two need another response or editing. These are alternative replay strategies. The user must choose a retry in the interface. No real editing frequency or hands-free conversation success rate has been established.

Instrumented median status matching took 0.008 ms, extraction 0.357 ms, question handling 0.376 ms and finalization 0.018 ms. Node timings cover different subsets. Chrome send-to-visible checks include transport, workflow and rendering. One cold typed run took 25.13 s on the first turn and 47–82 ms subsequently. The final warm Chrome trace took 175 ms initially and 40–66 ms subsequently.

## Workflow verification

[36 scripted journeys](../evaluation/step19_7d_journeys.json) reached their target states, including 18 using validated buttons. They exercise the workflow, with separate browser coverage for audio, persistence, duplicate submission and PDF printing. Reaching an expected safe clarification counts as a successful journey target.

Chrome and Edge demonstrated Class 11, Class 10 exam, 78%, son, annual family income ₹1,50,000 and education support. Missing income proof plus four supplied proofs gave Pathway A 4/5. The confirmed change to ₹4,20,000 triggered Pathway B, 3/5, one missing proof and one requiring human review. Both three-page PDFs had fictional warnings, bookmarks, linked evidence and six sources. The corrected PDF excluded the old amount. Nine historical print examples also passed.

The citizen browser check saved fictional data with consent, reloaded, resumed a marks question, double-clicked and verified a single request, then deleted that session. The persistence suite covers backend reconstruction and owner and revision isolation. The lab simulated a recording, comparison, deletion and mobile file selection. Append, undo, keep, replace and manual submission were verified separately. [Screenshots](step19-7d/) include the original problem, enrollment, retry, small screen, both reports and dashboard.

## Reproduction

Use the existing backend virtual environment with local models, speech fixtures, offline Hugging Face settings and Groq disabled. The browser runner uses the local system Python with Playwright and pypdf against the development servers.

```powershell
$py = 'backend/.venv/Scripts/python.exe'
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:RUN_E5_INTEGRATION = '1'
& $py -m pytest -q
npm.cmd --prefix frontend test
& $py evaluation/run_step19_7d.py check
& $py evaluation/run_step19_7d_journeys.py
& $py evaluation/score_step19_7d.py
foreach ($mode in 'typed','voice','extras','lab') {
  python evaluation/verify_step19_7d_browser.py $mode
}
```

On a machine with the preinstalled synthetic voices and models, run `evaluation/decode_step19_7d.py prepare` then the decoder script with one of `indic_multi_rnnt`, `indic_hi`, `vosk_hi`, `base` or `small` to populate its private resumable cache. Small Hindi may take minutes per clip. Scoring and browser runs refresh their corresponding D artifacts. The text check leaves the recorded baseline and results unchanged. Historical audio checks rescore cached decodes without new downloads.

## Step 19.7E · Citizen preparation

Citizen users can confirm, review, edit or print their information. Choosing the optional school attendance edit enables the same scoped phonetic proposals used in the demo. Without that question, a damaged reply asks for clarification. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).

## Step 19.8 · Reliability and generalization

Applicant actions and third-party ownership can pause personalized advice. An unsupported academic-year inquiry preserves the underlying case and offers explicit return. [Transfer checks](step19-8/README.md#regression-evidence) show where demo short-answer prompts differ from public preparation.
