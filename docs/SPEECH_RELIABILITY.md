# Speech reliability and multilingual corrections · Step 19.5

[Indian speech comparison](INDIAN_SPEECH_BENCHMARK.md) adds optional Vosk Hindi to the development lab only. Inspect model disagreements, especially amounts, marks and negative document statements. No transcript is automatically accepted.

[Step 19.7A](CURRENCY_NORMALIZATION.md) blocks partial digit extraction and asks for INR confirmation when symbols conflict. The speech test now exposes the normalized transcript and monetary interpretation. The models and decoding settings are unchanged.

Use the [local demo](INTERACTIVE_DEMO.md) with fictional details only. Select English in the header, Hindi for the microphone, Roman Hindi for the transcript and Hinglish for replies. **Both** shows the original above the editable Roman draft. Roman Hindi renders pronunciation in Latin letters. It does not translate the message. The original remains in memory while reviewing. The first edit protects the draft from later preference changes. Only Send submits the editor text. No additional audio or transcript persistence was introduced.

## Step 19.6 follow-up

The [new speech benchmark](SPEECH_BENCHMARK.md) adds Hindi and mixed-language synthetic speech, licensed human Hindi and English samples, a sequential Base/Small comparison and the development-only recording page. Results below describe Step 19.5. The later measurements reproduce unexpected script with forced Hindi on recorded test inputs. That behavior can occur without a physical microphone. It does not determine what happened to the earlier unretained audio.

## Reproduction in Microsoft Edge

[Before at d48d497](../evaluation/step19_5_before.json) and [after](../evaluation/step19_5_after.json) record synthetic turns and current report facts. The [Edge replay](../evaluation/verify_step19_5_browser.py) reuses those exact inputs in fresh contexts. No physical microphone was accessed.

| Screenshot | Finding |
| --- | --- |
| [A · Hindi](step19-5/A.png) | Previously only son and annual family income. Now son, current Class 11, Class 10 exam, 78%, annual family income ₹1,50,000 and education assistance intent. |
| [B · Roman Hindi](step19-5/B.png) | Previously son, yearly amount and no owner. Now the same interpretation as A. Both ask to confirm income first. Neither assumes confirmation. |
| [C · Income correction](step19-5/C.png) | Previously the enrollment question repeated with ₹1,50,000 and A. Now the same student, class and exam facts remain, annual family income becomes ₹4,20,000 and A clears. After Yes the report shows B and enrollment resumes. The new three-page PDF contains 420000 and excludes 150000. |
| [D · Missing proof](step19-5/D.png) | The enrolled student on A reports four available proofs and a missing income certificate. The report still shows 4/5 or 80%. |
| [E · College](step19-5/E.png) | The fictional school guide offers no college pathway. |
| [F · Guarantee](step19-5/F.png) | A specific authority refusal replaces the generic unsupported response. No recommendation or approval. |
| [G · Display and edits](step19-5/G.png) | A Hindi transcript fixture exercises all display modes. The edit from 78 to 82 survives preference changes. Only 82 reaches the workflow. English UI, Hindi mic and Hinglish reply coexist. Switching to English mic and replies and then Hindi UI preserves confirmed facts. |
| [H · Local inference](step19-5/H.png) | Windows synthetic English injected through Web Audio, recorded by Edge, decoded by the real local service. Both 11 and 150000 reached the editable draft. No chat submission. |

### Causes and boundaries

The old small number vocabulary missed अठहत्तर. Without a linked score, the earlier exam could look like another current grade. Roman variants such as gyarahvin, dasvin, athattar and parivaar were incomplete. The [contextual parser](SEMANTIC_UNDERSTANDING.md) now keeps the original supporting clause and precise number span. डेढ़ लाख and dedh lakh map to 150000. चार लाख बीस हजार and char lakh bees hazar map to 420000. A bare corrupted token has no reliable numerical interpretation.

The correction parser treated the last amount in a contrast as the replacement. The old amount therefore looked unchanged, leaving its confirmed state and selection active. Numeric edits now take priority over unrelated contextual answers. Directional contrasts identify the replacement. Invalidation, reassessment and report generation still use the existing workflow and rules. See [the six historical discrepancies](INTERACTIVE_DEMO.md#interpreting-the-historical-journey-benchmark).

The two reported speaker-to-microphone failures have no retained audio or signal measurements. Their exact cause remains unknown. Echo cancellation could suppress speaker playback, short or quiet speech could fail the voice filter, or the decoder could return nothing. Unexpected script can occur even with a forced language. These are hypotheses. No hardware fault was established.

## Capture and diagnostics

1. MediaRecorder requests mono, echo cancellation, noise suppression and automatic gain as preferences. It tries WebM/Opus, WebM, Ogg/Opus, Ogg and MP4 in order, then browser defaults. Supported options target 96 kbps with 250 ms chunks. The local development diagnostics show available capture settings and omit device identifiers.
2. Empty or undecodable uploads, unsupported streams and exceeded limits are validation errors. The existing 5 MB and 30 second limits apply. PyAV decodes in memory, resamples to mono 16 kHz and scales signed PCM to float. Source rate, channels, duration and preprocessing time accompany the signal measurements.
3. The signal panel reports absolute peak, RMS, fraction of 20 ms windows below 0.001 RMS and fraction of samples at or above 0.999 magnitude. Nonzero recordings below 0.005 RMS warn of low volume. Clipping above 0.5% triggers a warning. These thresholds describe signal level, not speech quality scores.
4. A zero peak indicates silence. Zero seconds retained by the voice activity detector (VAD) on nonzero audio indicates rejection. A retained window without decoded words reports no text. Recognition errors and timeouts stay separate. Script mismatch, repetition, weak decoder evidence and uncertain automatic language detection trigger review. The existing one-time manual Hindi retry keeps the clip in memory for up to 60 seconds. No automatic retry or submission.
5. Multilingual Faster-Whisper Base uses CPU INT8, four threads and one inference slot. Forced hi/en bypass language detection. Automatic and legacy Hinglish use detection. All use transcription, beam 5, no previous-window conditioning, no prompt and the installed temperature fallback from 0 to 1 in 0.2 steps. VAD defaults include threshold 0.5, 400 ms padding and 2000 ms minimum silence. Hindi retry uses temperature 0 and a six-token repetition guard.

In Edge the injected stream actually provided stereo 48 kHz WebM/Opus at 96 kbps. Browser processing flags were unavailable on the synthetic stream. The 7.44 s clip had peak 0.953, RMS 0.0954, 25% quiet windows, zero clipping and 7.44 s retained. Preprocessing took 25.092 ms and warm decoding 739 ms. In a second Chrome routing check, the same **English** input took 1709 ms forced English, 3602 ms automatic and 1749 ms forced Hindi. The latter emitted Latin script and triggered review. It tests routing only.

## Reproduce offline

Use the existing Python 3.11 environment and cached models. The audio harness is a local evaluation script with no HTTP endpoint. It uses the production decoder and transcriber. Omit `--file` to open the Windows chooser. Use only authorized files. `--preview` plays locally. `--reference-file` accepts UTF-8 text. The console displays the original, normalized quantities, extracted fields, warnings, errors and timings. Avoid redirecting private output. The file mode cannot save results. Only the fixed synthetic suite supports `--save`.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:GROQ_API_KEY = ' '
$env:PYTHONUTF8 = '1'
& $py evaluation/run_step19_5_audio.py --language hi --preview
& $py evaluation/run_step19_5_audio.py --file sample.wav --language auto --reference-file reference.txt --compare
& $py evaluation/run_step19_5_audio.py --synthetic
& $py evaluation/run_step19_5_text.py --frozen
& $py evaluation/run_step19_5_journeys.py
```

For browser replay, start both [development servers](INTERACTIVE_DEMO.md#local-startup) with Groq disabled. Run `python evaluation/verify_step19_5_browser.py` with Edge, Playwright and pypdf installed. Replay replaces only synthetic screenshots and the after snapshot. The prior baseline and historical datasets remain intact.

### Audio comparison

[35 measurements](../evaluation/step19_5_audio_results.json) use Microsoft David Desktop, one full English sentence, its automatic routing and 1.5% amplitude versions, a short “Yes” and silence. These are repeated inputs, not 35 speakers. Seven profiles compared the baseline with greedy beam 1 and temperature 0, a repetition guard at temperature 0, 600 ms padding, VAD threshold 0.35, a neutral education vocabulary and bilingual vocabulary. Explicit Hindi comparison can use the Hindi vocabulary profile. No prompt includes citizen values or names.

All seven profiles recognized the short and quiet samples and returned no text for silence. On the normal sample, baseline, greedy, repeat guard, padding, sensitive VAD, vocabulary and bilingual decode times were 2107, 1624, 1880, 1873, 1865, 1889 and 2060 ms respectively. The baseline flagged quiet audio. We saw no extra accuracy from relaxing VAD or prompting, so the application keeps existing defaults.

- On the full baseline English sentence against the digit-form reference, word error rate was 0/13 and character error rate 0/63. Against the literal spoken reference the same result scored 6/17 (35.3%) and 36/91 (39.6%) because of number formatting. Scoring uses edit distance after case, punctuation and whitespace normalization.
- Numeric facts matched 2/2 (class and income). Critical facts matched 5/5 (also beneficiary, owner and period). No reference means unavailable error rates. Supplied file references derive entity targets from the parser. The built-in synthetic suite uses predefined values.
- On the local i5-13420H with 16 GB RAM, cold model initialization took 1477 ms. First call including initialization took 3585 ms, excluding 45.29 ms WAV preprocessing. Warm short, quiet and automatic calls took 1366, 1907 and 3022 ms. Highest sampled harness process RSS was 244.5 MiB. This excludes the web server and semantic model. Single runs vary with memory pressure and concurrent workloads.

Only English Windows voices were available locally. Hindi, code-mixed, human and physical microphone accuracy remain unmeasured. Regional spellings, proper names and schwa deletion can still produce approximate Roman forms. Review names, negation, classes and numbers. Before comparing Small, obtain authorized held-out recordings across speakers, languages, short answers, noise and devices. Compare critical fact errors, silent hallucinations, rejection rates, WER/CER, cold and warm p95 latency and memory on identical hardware. Require meaningful gains without more false facts or unacceptable memory and latency. No model upgrade or download was performed.

## Text-only evaluation

[Development baseline](../evaluation/step19_5_dev_before.json) was 34/90 (English 15, Hindi 13, Hinglish 6). The [90 development cases](../evaluation/step19_5_dev.json) now match 90/90. The separate hash-checked [frozen split](../evaluation/step19_5_frozen.json) matched 30/30 after tuning ended. These synthetic templates share constructions across languages. They cannot estimate field accuracy. [Detailed rows and metrics](../evaluation/step19_5_text_results.json) include 138 turns.

| Metric | English | Hindi | Roman/Hinglish | Overall |
| --- | --- | --- | --- | --- |
| Exact, intent and clarification (each) | 40/40 | 40/40 | 40/40 | 120/120 |
| Entity precision and recall (each) | 71/71 | 73/73 | 72/72 | 216/216 |
| Entity F1 | 100% | 100% | 100% | 100% |
| Numerical | 28/28 | 28/28 | 28/28 | 84/84 |
| Income | 13/13 | 13/13 | 13/13 | 39/39 |
| Education context | 8/8 | 8/8 | 8/8 | 24/24 |
| Marks context | 19/19 | 19/19 | 19/19 | 57/57 |
| Corrections | 6/6 | 6/6 | 6/6 | 18/18 |
| False conflicts | 0/39 | 0/39 | 0/39 | 0/117 |
| Incorrect confirmations | 0/40 | 0/40 | 0/40 | 0/120 |
| Unsupported claims detected | 0/46 | 0/46 | 0/46 | 0/138 |
| Median normalization ms, 230 runs each | 0.104 | 0.139 | 0.121 | — |
| Median workflow ms | 8.352 | 8.388 | 8.047 | 8.236 |

The first semantic retrieval dominated one turn at 26.79 s. Text workflow p95 was 27.91 ms. The separate 112-turn API journey run measured 25.41 s first turn, 64.34 ms median and 102.14 ms p95. The historical Step 19.2 replay remains 85/90 with extra clarification in hi16, hinglish16, en23, hi23 and hinglish27. No historical expectation was overwritten.

## Step 19.7C

Review the Roman draft before sending. With a draft present, replace it, append the next transcript or keep the text. Undo is available until the next edit. Appending checks length and duplicates. An ambiguous proof name or currency still needs review. See [method, measurements and limitations](CONTEXTUAL_INTELLIGENCE.md).

## Step 19.7D · Short-answer recovery

Short Hindi or Hinglish replies can be retried once in English from a temporary local clip. Compare alternatives manually, especially for negations. Raw and Roman text may differ substantially even when the decoder preserves loanword sounds. See [methods, results and limitations](CONVERSATION_RECOVERY.md).

## Step 19.7E · Citizen preparation

The citizen browser was exercised with synthetic Hindi, English and mixed speech on the actual local models. Browser chat requests set local_only, including edited transcripts. The optional English retry should be checked for lost negation. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).
