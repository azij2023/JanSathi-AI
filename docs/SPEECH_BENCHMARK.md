# Speech benchmark · Step 19.6

[Step 19.7B measurements and dependencies](INDIAN_SPEECH_BENCHMARK.md) cover a separate 90-recording comparison. The historical Step 19.6 figures below remain unchanged.

[Step 19.7A replay](CURRENCY_NORMALIZATION.md) measures updated extraction on 537 retained transcripts. The original results below are preserved. The new replay shows improved precision and reduced recall with unchanged numerical hit counts.

## Run a guided test

Open [Speech test](http://127.0.0.1:5173/speech-test) on the development machine. Choose Hindi, Hinglish or English. Read the line in Latin letters. Expand **Original Hindi** to compare the script. Use **Start recording** only when ready. Stop, play back locally or record again. A file picker accepts authorized audio. **Run comparison** sends the clip to the loopback server once. The two models receive the same decoded samples in sequence. A missing model is shown as unavailable. Check the output, especially the person, class, amounts, percentages and negative words.

**Delete clip**, navigating to another test and **Reset test** clear the current clip and results, stop capture and revoke the playback URL. A comparison already in progress can finish on the local server. Its late response is ignored. There is no saving to a citizen record. The microphone cannot start on page load. The lab has no path to chat or citizen history. The browser never sends cookies with lab requests. The normal assistant retains independent interface, microphone, transcript display and reply language controls. Selecting Roman Hindi changes how a Devanagari transcript is reviewed. It cannot repair Urdu script or missing words.

![Guided local speech test](step19-6/record.png)

[Model outputs](step19-6/comparison.png) · [Mobile recording](step19-6/record-mobile.png) · [Speech analytics](step19-6/dashboard.png) · [Mobile analytics](step19-6/dashboard-mobile.png)

## Architecture and safeguards

The existing FastAPI service uses lazy Faster-Whisper initialization, a single cached model, one worker, four CPU threads, INT8 and a bounded inference slot by default. The reviewed microphone path still requests mono, echo cancellation, noise suppression and gain control as browser preferences. The decoder uses PyAV to enforce duration and resample to 16 kHz mono. Baseline decoding uses transcription, beam 5, VAD and no previous-window conditioning. Short replies have no added duration cutoff. Signal diagnostics, repetition detection, the one-minute manual Hindi retry and edit protection are described in [speech reliability](SPEECH_RELIABILITY.md).

Normal chat uses the configured model. If Small initialization fails and `WHISPER_FALLBACK_BASE=true`, the service tries cached Base and reports both requested and actual model. Disable fallback to surface a failure. A decoding failure produces a safe error. The lab uses only locally cached models and never substitutes one for another. Development model switches serialize with transcription, release the old model before loading another, and leave just one model cached. The next assistant request restores its configured size if needed. A displayed process measurement includes the server and other loaded components. The isolated benchmark uses fresh processes for comparison.

The lab API requires `APP_ENV=development`, `SPEECH_TEST_ENABLED=true`, loopback peer and host, and an allowed origin. It rejects cross-site requests. The frontend route is development-only. The lab bounds the raw stream at 5 MiB and validates signature, actual decoding, media container and duration (30 s default). It limits concurrent comparisons. It never accepts a model path, server filename, reference transcript or prompt from the client. The dashboard uses the existing separate evaluation gate. Only aggregate data from a fixed artifact is projected into that API.

## Sources and scope

| Group | Material | Limits |
| --- | --- | --- |
| Synthetic Hindi | 20 utterances, one Pratham voice | Hindi TTS and ASR errors can compound |
| Synthetic Hinglish | 20 utterances, same voice reading a phonetic mixed-script rendering | Roman reference, no independent bilingual speaker |
| Synthetic English | 20 utterances, Microsoft David Desktop via local Windows System.Speech | Indian school and currency terminology with a US voice |
| Human Hindi | Five distinct Google FLEURS hi_in test utterances | Read speech outside the application domain |
| Human English | Five distinct Google FLEURS en_us test utterances | US English, no evidence for Indian accents |
| User recordings | None | No physical microphone accuracy claim |

The [60 predefined cases](../evaluation/step19_6_references.json) separate reference wording, spoken form, Roman reading aid, meaning, critical labels and split. The first 15 per language form the development set. The last five per language are held out for decoder comparisons. The label set is visible to engineering, so text extraction checks are regressions, not blind accuracy estimates. There are two synthetic voices. FLEURS provides no reliable distinct speaker count here. Multiple routes, stress conditions and repeated decodes do not increase speaker count.

The [Piper 1.4.2 Windows wheel](https://pypi.org/project/piper-tts/1.4.2/) is GPL-3.0-or-later and supports Python 3.11 via the stable ABI. It runs only in the local evaluation environment using the existing ONNX runtime. [Pratham by PravalX](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/pratham/medium/MODEL_CARD) is a single-speaker 22,050 Hz voice. Its dataset is marked [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Use here is limited to local noncommercial testing. No TTS code, voices, weights or generated recordings are redistributed or deployed. The Windows voice stays on this machine.

Human subset attribution goes to Google and Conneau et al., [FLEURS](https://huggingface.co/datasets/google/fleurs), 2022, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The license allows reuse with credit, a license link and an indication of changes. The preparation script streams a bounded archive prefix at the pinned revision and takes the first five distinct sentence IDs per language with a matching test TSV row and bounded WAV size. It uses the original reference column. The evaluation resamples the recordings. Only source IDs, fingerprints and aggregate errors are published. No raw audio, decoded text or private paths are in the benchmark JSON. The small nonrandom subset cannot establish population accuracy.

## Measurement method

- On this Windows Core i5-13420H, installed RAM was 16 GiB, usable memory 16,107 MiB, available memory 2,437 MiB and disk free 26.08 GiB. There were 12 logical processors and a 9.1% CPU sample. [Baseline process measurements](../evaluation/step19_6_baseline.json) preceded the download. Existing Base results remain in [Step 19.5](../evaluation/step19_5_audio_results.json).
- [Systran multilingual Small](https://huggingface.co/Systran/faster-whisper-small) is Faster-Whisper's supported small model, under MIT. The download resumed after a stalled transfer. The 483,546,902-byte model binary matched SHA-256 `3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671`. The four snapshot files total 486,212,372 bytes. Existing Base stayed cached.
- Each model runs in its own process with identical PCM fingerprints. Both use forced Hindi and automatic on Hindi, forced English and automatic on English, and all three on Hinglish. Each gets 160 clean decodes, three timing repeats, 42 transformed clips, one repeated-word test and two non-speech controls. Warm times exclude the first call. Cold wall time includes initialization and first inference. Peak memory is Windows process peak working set, including Python libraries. Real-time factor is decoder seconds divided by clip seconds. P95 uses nearest rank. Local timings vary with other activity and Windows memory compression.
- Two prompts per language, including one held out, are transformed using seed 196. Variants apply 2% gain, white noise at nominal 20 or 10 dB SNR, resampling at 1.15× or 0.85× speed (also changes pitch), and one second of leading or trailing silence. A short Hindi reply repeats five times. Silence and pure noise are scored separately. Original files remain unchanged.
- Raw WER and CER sum Levenshtein edits divided by reference words or Unicode code points. WER uses whitespace tokens. Case, spelling, punctuation and script differences count. Insertions can drive either rate above 100%. Normalized scoring applies the same case, punctuation, Indian grouping, digit, explicit quantity, school ordinal, narrow loanword and local Roman script rules to both sides. It preserves negation, unsupported scripts and uncertain words. Script conversion is approximate. It never edits what the citizen submits.
- Critical precision counts matching field–value pairs over predicted pairs. Recall uses expected pairs. Micro F1 is twice the number of matching pairs divided by predicted plus expected pairs. Field percentages use labeled targets only. Numbers include classes, marks, income and numeric short replies. Corrections require a correction cue and correct replacement values. Negation checks missing document labels. Only short-answer tasks enable contextual answer interpretation. The deterministic extractor is scored on original text separately from normalized transcript distance. Human recordings have no application entity labels. Missing denominators produce null.
- Each rate in the [results](../evaluation/step19_6_results.json) stores numerator, denominator and percentage. Grouped views can overlap. Failure lists use synthetic or public IDs. The dashboard presents the two source types separately. Its stress reference uses the same two source clips as the noisy condition. The comparison is descriptive and has no eligibility meaning.

## Model decision

**Keep Base as the default.** Small is useful for a deliberate second listen in Hindi. A development process can enable `WHISPER_SMALL_HINDI_RETRY=true` with Base selected. A person can request one Hindi retry on the same in-memory clip. The control identifies Small before use. This loads only the cached model and uses the measured forced-Hindi baseline. The user must approve any replacement for an existing draft. The following ordinary turn loads Base again. The opt-in setting is off by default and inactive in production. A retry after loading failure can fall back to cached Base if enabled. The output identifies that fallback.

The table compares 20 clean synthetic clips per language and five human clips per language. Each cell pair reads Base / Small. Raw WER and CER include case and punctuation. Percentages for entities use the transcript that actually came back from the decoder.

| Source and decoding | WER % | CER % | Normalized WER % | Normalized CER % | Critical F1 % | Numeric hits |
| --- | --- | --- | --- | --- | --- | --- |
| Hindi synthetic, hi | 110.66 / 65.57 | 85.88 / 24.84 | 115.79 / 52.63 | 91.81 / 34.95 | 5.71 / 16.22 | 0 of 12 / 0 of 12 |
| Hinglish synthetic, hi | 100.81 / 99.19 | 76.82 / 85.05 | 92.31 / 51.28 | 70.00 / 27.94 | 23.53 / 18.18 | 3 of 10 / 1 of 10 |
| Hinglish synthetic, auto | 100.81 / 98.37 | 77.64 / 82.58 | 93.16 / 49.57 | 71.59 / 26.83 | 23.53 / 23.53 | 3 of 10 / 2 of 10 |
| Hinglish synthetic, en | 100.00 / 95.12 | 63.10 / 61.18 | 94.02 / 88.89 | 60.16 / 56.19 | 54.55 / 87.72 | 3 of 10 / 9 of 10 |
| English synthetic, en | 25.20 / 25.20 | 23.71 / 22.34 | 6.03 / 11.21 | 2.90 / 3.41 | 91.80 / 91.80 | 9 of 11 / 9 of 11 |
| Human Hindi, hi | 102.44 / 56.91 | 89.94 / 19.04 | 93.50 / 53.66 | 49.21 / 15.58 | — | — |
| Human English, en | 17.48 / 16.50 | 5.17 / 4.48 | 9.62 / 8.65 | 3.52 / 2.82 | — | — |

| Criterion | Base | Small | Implication |
| --- | --- | --- | --- |
| Unexpected script on forced Hindi | 20/20 synthetic, 5/5 human | 0/20 synthetic, 0/5 human | Offer Small as a manual retry. Correct script alone does not guarantee meaning. |
| Hindi synthetic income and marks | 0/4 amounts, 0/3 marks | 0/4 amounts, 0/3 marks | Always review and confirm figures. Never infer a number from damaged words. |
| Negative documents on forced Hindi | 0/2 Hindi and 0/3 mixed | 0/2 Hindi and 0/3 mixed | Missing papers can be lost in transcription. Forced English recovered 1/3 and 3/3 mixed negatives respectively. |
| English synthetic document status | 5/5 | 5/5 | Both recovered both negative documents, but only 1/3 income amounts. |
| Synthetic median / p95 warm ms, Hindi | 783 / 1655 | 2729 / 3151 | Small median real-time factor 1.173 vs Base 0.347 |
| Synthetic median / p95 warm ms, mixed in hi | 807 / 1539 | 6409 / 9159 | Forced English improved entity recovery in this set but changed wording substantially. |
| Synthetic median / p95 warm ms, English | 766.5 / 954 | 6131.5 / 6592 | No critical F1 gain |
| Human Hindi median / p95 warm ms | 1298 / 7990 | 16568 / 27974 | High latency on longer clips |
| Load / first call including load, ms | 594 / 1488 | 1396 / 4144 | Existing cached files, one cold observation each |
| Peak process MiB | 476.43 | 996.73 | Avoid simultaneous models |

The two models each returned empty text for both one-off non-speech controls. Neither transcribed the five repeated Hindi words exactly. In the stress comparison below, each row represents the same two clips per language. Added noise is simulated. The direction of a change on two samples cannot establish general robustness. Measurements reflect sequential runs under varying laptop load and separate checks of the application. They are not a controlled CPU speed ratio.

| Normalized WER % · Base / Small | Clean subset | 20 dB | 10 dB |
| --- | --- | --- | --- |
| Hindi, hi | 106.67 / 46.67 | 106.67 / 60.00 | 113.33 / 60.00 |
| Hinglish, hi | 100.00 / 28.57 | 100.00 / 35.71 | 85.71 / 28.57 |
| English, en | 0 / 0 | 0 / 0 | 0 / 0 |

### Supplementary checks

The 121 extra Base trials include 45 script-prompt comparisons, nine other settings on seven clips each, six quiet gain checks, four non-speech controls and three timing repeats. See `options` in the results for paired baselines by split. The script cue with a repetition guard lowered held-out Hindi normalized WER from 108.82% to 70.59%, but held-out critical F1 stayed at zero. Development Hindi normalized WER rose from 118.75% to 208.75% with invented numbers on hi03. Human Hindi also deteriorated from 93.50% to 147.97%. Vocabulary and bilingual cues on the short hi09 took about 60 and 84 seconds. These prompts are excluded from the live decoder.

Changes to beam and temperature, repetition controls, VAD, padding, prior context and limited gain showed no consistent case for replacing the baseline. Gain left held-out Hindi and mixed critical F1 at zero. One quiet gain trial on hi17 recorded a 1,609,561 ms wall-clock interruption. Its result is retained and flagged in `supplementary_wall_gaps`. Do not use that run for speed comparisons. The earlier paired benchmark was already complete. The same Base timing probes later took 1,922 / 2,398 / 633 ms for Hindi / mixed / English versus 713 / 906 / 753 ms earlier. Compare timing under local load before deploying a different model.

On reference text alone, 59 of 60 cases matched all labels. The extractor missed marks on hi13. Even a perfect transcript would leave this case unresolved. The raw ASR metrics measure transcription separately. Combined critical F1 includes extraction failures.

### Reviewed voice journey

[Edge journey results](../evaluation/step19_6_journey.json) · [Draft review](step19-6/review.png)

Eight synthetic turns went through the browser recorder, real local models and demo workflow. The first combined Hindi sample used an English interface, Hindi microphone mode, Roman display and Hinglish replies. Base returned an unexpected script. A manual Small retry on the same clip produced Devanagari with a Roman view. The script simulated a person editing the student description and the document list to match the known references before submission. The other six English turns needed no text edit under the replay comparison. No speech was auto-submitted.

All eight reviewed turns matched an independent typed replay. The fictional son in Class 11 had 78% in Class 10 and annual household income of ₹1,50,000. The missing income certificate left Pathway A at 4/5. Changing income cleared stale assessment until confirmation of ₹4,20,000, then Pathway B showed 3/5. The updated report and print output used the new amount. Source references, human review and the boundary against approvals remained intact. This measures a reviewed workflow, not unattended recognition.

## Local reproduction

The workspace is `C:\Users\Sohel\Downloads\JanSathi-AI`. Results and scripts are in `C:\Users\Sohel\Downloads\JanSathi-AI\evaluation`. Screenshots are in `C:\Users\Sohel\Downloads\JanSathi-AI\docs\step19-6`. The Small snapshot is in `C:\Users\Sohel\.cache\huggingface\hub\models--Systran--faster-whisper-small\snapshots\536b0662742c02347bc0e980a01041f333bce120`. Test fixtures, evaluation-only tools and intermediate synthetic/public decodes are under `C:\Users\Sohel\.cache\jansathi-speech`. No user recordings belong in this cache.

Run once per fresh setup in PowerShell from the repository root. These explicit preparation commands fetch public assets only. The prepared laptop can skip this block.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$env:GROQ_API_KEY = ' '
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN = '1'
& $py -c "from faster_whisper.utils import download_model; download_model('base'); download_model('small')"
& $py -m pip install --target "$env:USERPROFILE\.cache\jansathi-speech\tools" --only-binary=:all: --no-deps piper-tts==1.4.2
& $py -c "from huggingface_hub import hf_hub_download as get; [get('rhasspy/piper-voices','hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx'+s,revision='97f2183611472245675bc257b5849a85ad0e853e') for s in ['.json','']]"
& $py evaluation/prepare_step19_6.py public
& $py evaluation/prepare_step19_6.py synthetic
```

For offline measurement, use the following commands in order. The runner resumes from local JSONL records. Use a fresh cache for a new independent run. Synthesis and CPU timing can vary across machines. The two model runs must share the same generated files.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:GROQ_API_KEY = ' '
& $py evaluation/run_step19_6_audio.py base
& $py evaluation/run_step19_6_audio.py small
& $py evaluation/run_step19_6_audio.py base --experiment
& $py evaluation/score_step19_6.py
```

Use the [existing demo startup instructions](INTERACTIVE_DEMO.md#local-startup) with these additional process settings before starting FastAPI.

```powershell
$env:SPEECH_TEST_ENABLED = 'true'
$env:WHISPER_MODEL = 'base'
$env:WHISPER_FALLBACK_BASE = 'true'
$env:WHISPER_SMALL_HINDI_RETRY = 'true'
```

Switch `WHISPER_MODEL` to `small` and restart the backend for a Small-only preference. Restart after changing benchmark artifacts to clear the evaluation cache. Run `python evaluation/verify_step19_6_browser.py` with the existing Playwright, Edge and pypdf environment for synthetic browser replay.
