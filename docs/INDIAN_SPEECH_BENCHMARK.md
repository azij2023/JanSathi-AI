# Indian speech comparison · Step 19.7B

**Partial benchmark.** Whisper Base, Small and the optional Vosk Hindi model ran locally. Neither official IndicConformer checkpoint was accessible. No ranking includes an untested model. No production routing change.

## Try one recording

Open [Speech test](http://127.0.0.1:5173/speech-test). Choose Hindi as the test set and recognition language. Choose **Base, Small & Vosk Hindi**. Advance to test 2, press **Start recording**, allow microphone access if desired and read **Mere parivaar ki saalana aay dedh lakh rupaye hai.** Stop, play back, then run the comparison. Look for 150000, family and annual. Try test 5 to check missing income proof. The checkbox opens 20 additional prompts. **Delete clip** releases the current recording. Only explicitly submitted audio goes to the loopback backend. No lab recording is saved or posted to chat.

[Three models](step19-7b/trio.png) · [Mobile comparison](step19-7b/trio-mobile.png) · [Chrome analytics](step19-7b/dashboard.png) · [Mobile analytics](step19-7b/mobile.png) · [Reviewed draft](step19-7b/review.png)

In [Benchmark Analytics](http://127.0.0.1:5173/evaluation), select **Indian speech · 19.7B**. Choose Hindi decoding for Vosk. The earlier tab still shows the original measurements.

## Model access and local dependencies

| Provider | Published files and access | Compatibility |
| --- | --- | --- |
| [AI4Bharat Hindi](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large) | MIT, revision `deada84ce880997c56ee933aa21571d768264700`, 523,192,320-byte NeMo checkpoint | Card describes CPU, CTC and RNNT using AI4Bharat NeMo and mono 16 kHz WAV. No native ONNX file in this snapshot. Their Bash installer was not run. Windows Python 3.11 and memory requirements remain unverified. |
| [AI4Bharat multilingual](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual) | MIT, revision `2a77d305038dfc502fd9464e7d028b90381976cb`, 2,556,502,929 bytes across repository files | ONNX assets, CTC and RNNT with Hindi language code. The card uses custom Python, TorchAudio and ONNX Runtime 1.20.1. CPU provider, quantization, Windows compatibility and peak RAM remain untested. |
| [Vosk small Hindi 0.22](https://alphacephei.com/vosk/models) | Apache 2.0, 44,458,845-byte archive, 82,084,166 bytes unpacked | Windows x64 CPU, Vosk 0.3.45 in a separate local directory. Hindi only. |
| Whisper Base / Small | Cached snapshots 147,882,941 / 486,212,372 bytes, no downloads this step | Faster-Whisper 1.2.1, CTranslate2 4.9.4, PyAV 18.1.1. CPU INT8. |

Both Hugging Face repositories returned HTTP 401 for anonymous asset probes. Both require a signed-in user to authorize sharing account information. Review and accept the respective conditions only if you agree. Cache the approved snapshots locally. Do not send tokens. The model cards' MIT labels do not grant account access. Retain applicable licenses and notices when redistributing permitted files. No weights are included. No remote model code was executed. Access would still require code review, isolated dependency checks and actual inference before enabling either provider. This machine lacks NeMo and TorchAudio. Its ONNX Runtime 1.32.0, Torch 2.16.0+cpu and Transformers 5.27.1 were left unchanged.

## Architecture and safeguards

The lab uses a fixed registry in `backend/voice/providers.py`. The shared interface consumes validated 16 kHz mono samples and returns a transcription result. Whisper adapters use the existing bounded singleton. Gated entries always report unavailable. For Vosk, the lab releases Whisper and starts a short-lived Python worker with the fixed model path. It sends float32 PCM over stdin. Vosk converts to signed 16-bit PCM. Private recordings never become evaluation fixtures. The worker has a 40-second timeout. The lab refuses concurrent comparisons, checks available memory and bounds HTTP waits at 175 seconds. Native Whisper work can continue holding the lock until it returns. A benchmark watchdog records timed-out Whisper attempts before stopping that process. Resume the same command to continue.

The lab never substitutes models. Assistant retry and fallback retain requested and effective model names with initialization and fallback diagnostics. Forced language and transcript confidence are distinct. Vosk provides no detection probability here. Model disagreement triggers a clarification warning without merging guesses. The lab checks differences against synthetic expected fields. A missing field on one model also counts as disagreement. In chat the original reviewed draft, independent language controls and explicit Send remain authoritative. Vosk is confined to the optional development lab.

## Material and scoring

The [original dataset, license attribution and preparation](SPEECH_BENCHMARK.md) apply. We used 20 more [fixed prompts](../evaluation/step19_7b_references.json), synthesized locally with the same voices. The 90 source WAVs comprise 25 synthetic Hindi, 30 synthetic Hinglish, 25 synthetic English, five Google FLEURS Hindi and five FLEURS US English test clips. Duration totals are 115.47, 74.61 and 117.04 seconds respectively. A separate joined Hindi passage reuses four clips. No new speaker is counted for a transformation. Pratham reads Hindi and phonetic Hinglish, Microsoft David reads English. FLEURS is CC BY 4.0. Pratham's source dataset specifies CC BY-NC-SA 4.0. Synthetic audio remains local for noncommercial evaluation. [Svarah](https://huggingface.co/datasets/ai4bharat/Svarah) and [IndicVoices](https://huggingface.co/datasets/ai4bharat/IndicVoices) were gated. No human Hinglish, Indian-accented English, physical microphone or spontaneous conversation accuracy estimate is available.

The predeclared held-out subsets contain seven Hindi, nine mixed and seven English synthetic utterances. The two single voices necessarily occur across splits. Human voices are separate from development and their distinct count is unknown. These small samples cannot establish population accuracy.

Each primary Whisper comparison uses identical decoded sample hashes. Of 90 clips, 26 per model were freshly decoded in the primary mode and 64 used retained real decodes with matching audio fingerprints. The fresh runs include A–H. Additional runs cover the paragraph, English and auto routes on the ten new mixed clips, noise comparisons and two-thread probes. The remaining mixed routes use matching retained decodes. There were 56 fresh trials per Whisper size and 61 fresh Vosk trials including the paragraph. No previous transcript was used as Vosk input. No reference facts entered a decoder. The historical speed, gain, padding, VAD, beam, vocabulary and temperature experiments are preserved. Stress variants are separate from clean results.

[Whisper metrics](../evaluation/step19_7b_results.json) and [Vosk metrics](../evaluation/step19_7b_vosk.json) include numerator, denominator and percentage. Raw WER and CER count whitespace-word and Unicode-character edit distance. Insertions can exceed 100%. Normalized scores use the same [currency and spoken-number handling](CURRENCY_NORMALIZATION.md), punctuation rules, narrow word aliases and approximate Devanagari-to-Roman rendering. They can conceal differences in wording. Unsupported scripts are not translated. Critical precision and recall use exact predicted and labeled field-value pairs on synthetic cases. F1 combines them. Human recordings have no case labels. Numeric accuracy includes grade, marks, amounts and numeric answers. Currency is the share of income targets parsed as INR, including implicit rupees. False fact counts clips with at least one wrong or extra prediction. Review counts script, signal, decoder or income interpretation flags without consulting the answers. It is not a count of actual user clarifications. Lab feedback additionally uses expected fields. Empty results count as misses. Failure is a runtime error or timeout.

## Results

| Source language and route | Raw WER / CER % | Normalized WER / CER % | Critical F1 % | Numeric | Warm median / p95 ms | Median RTF |
| --- | --- | --- | --- | --- | --- | --- |
| Hindi · Base hi | 105.23 / 87.33 | 103.60 / 70.29 | 4.26 | 0/16 | 783 / 5852 | 0.314 |
| Hindi · Small hi | 59.58 / 20.91 | 51.80 / 24.17 | 19.61 | 0/16 | 2729 / 18361 | 1.198 |
| Hindi · Vosk hi | 22.65 / 6.95 | 9.71 / 5.03 | 87.06 | 15/16 | 467 / 2198 | 0.184 |
| Mixed · Base hi | 97.42 / 75.65 | 88.46 / 67.91 | 27.59 | 5/17 | 803 / 2552 | 0.375 |
| Mixed · Small hi | 99.48 / 85.39 | 52.20 / 30.47 | 15.09 | 2/17 | 3224.5 / 9159 | 1.117 |
| Mixed · Base en | 95.36 / 60.52 | 88.46 / 55.06 | 60.27 | 7/17 | 757.5 / 3441 | 0.357 |
| Mixed · Small en | 89.69 / 57.57 | 84.62 / 52.43 | 83.15 | 12/17 | 2699 / 6907 | 1.004 |
| Mixed · Vosk hi | 101.55 / 87.48 | 27.47 / 17.51 | 45.45 | 3/17 | 501 / 825 | 0.219 |
| English · Base en | 21.51 / 16.02 | 8.70 / 3.40 | 88.61 | 13/16 | 788.5 / 1886 | 0.275 |
| English · Small en | 21.13 / 15.23 | 8.70 / 2.72 | 92.68 | 14/16 | 6009 / 7242 | 1.627 |

Automatic mixed decoding scored 27.59% F1 on Base and 18.52% on Small. Small English recovered 5/6 income amounts and 5/5 negative documents on mixed clips but produced extra or wrong facts on 3/30. Held-out F1 was 85.71% for Small English on nine mixed clips and 96.30% for Vosk on seven Hindi clips. On five human Hindi clips, raw WER was 102.44% Base, 56.91% Small and 20.33% Vosk. Human US English WER was 17.48% and 16.50% respectively. The Hindi Vosk results included one empty clip, two false-fact clips, 4/5 incomes, 6/6 classes and 4/4 marks. It recovered just 1/6 document states and 0/3 negations. All three had zero incorrect Hindi zero-income extractions.

### Failure review and routing

Vosk matched all labeled facts in A–F separately, including the available Hindi and missing mixed-language certificates. It missed the correction in G and lost class and score details on the combined paragraph. Both Whisper models missed at least one expected fact in every A–H case under forced Hindi for A–G and English for H. Base returned Arabic script in A–G. Small recovered the beneficiary in D and E. H had no safe income extraction. Vosk is Hindi only and was excluded from H. The [Edge journey](../evaluation/step19_7b_browser.json) checked the existing assistant, independent of the lab. Edits to turns 1 and 5 corrected the student narrative and document list. All eight reviewed turns matched typed state. The corrected income moved the fictional report from Pathway A at 4/5 to B at 3/5, refreshed the PDF, preserved human review and refused guaranteed approval. No raw recognition credit is given for edits. Save, resume and deletion are separate SQLite tests with isolated data.

Keep Base as default for responsiveness. For Hindi numbers compare with Vosk in development. Verify negative statements manually. For mixed speech compare Small English when extracting facts, especially when Hindi decoding loses numbers. Preserve the original wording. Keep English on Base unless a deliberate retry is needed. No automatic routing rule is justified by this sample.

### Performance

Windows, Python 3.11.9, Core i5-13420H, 12 logical CPUs, 16 GB installed, 2,761 MiB initially available, 5.8% initial CPU sample and 26 GiB free. All 173 fresh benchmark calls completed without runtime failure. Initialization and first call include one cold observation per model, measured with a monotonic clock. CPU is median process utilization divided by logical CPU count. Memory is peak working set including Python. Preprocessing includes local I/O and decode. Mixed historical and fresh latency measurements depend on laptop load and utterance duration.

| Provider | Load / first call ms | Peak MiB | CPU % | Median prep ms |
| --- | --- | --- | --- | --- |
| Base | 1292 / 3530 | 456.26 | 29.58 | 27.30 |
| Small | 2946 / 11438 | 713.31 | 33.16 | 13.49 |
| Vosk | 584 / 1071 | 339.91 | 8.33 | 9.88 |

The in-browser switch from Base to Small is recorded separately in the browser artifact. Worker launch and model reload add to Vosk lab time. The warm benchmark reused one model. A three-clip probe compared four threads to two. Warm medians were 553 vs 2835 ms Base and 2133 vs 2601 ms Small. On the same noisy clips the three-tap smoothing filter left Base normalized WER at 80% and increased Small from 55% to 60%. Do not adopt the filter. No new noise or thread probe establishes general robustness. No historical benchmark has been overwritten.

## Reproduction on this laptop

Start with the [Step 19.6 cache and setup](SPEECH_BENCHMARK.md#local-reproduction). Use the same retained Base and Small JSONL files. Run from the repository root. The optional preparation script downloads SHA-256 pinned Windows wheels, the isolated SRT module and model archive to `%USERPROFILE%\.cache\jansathi-speech\vosk-b`. It installs nothing into the app environment. Vosk uses the project's existing requests and tqdm libraries.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
& $py evaluation/prepare_step19_7b_vosk.py
& $py -c "from evaluation.prepare_step19_6 import synthetic; synthetic('step19_7b_references.json')"
foreach ($model in 'base','small') {
    foreach ($threads in 4,2) {
        & $py evaluation/run_step19_7b_audio.py $model $threads
    }
}
& $py evaluation/score_step19_7b.py
& $py evaluation/run_step19_7b_vosk.py
```

The Whisper runner resumes local records and checks audio hashes. Use a fresh evaluation cache with the original material for independent reruns. Set `VOSK_HINDI_LAB=true` alongside the [development lab flags](SPEECH_BENCHMARK.md#local-reproduction) before backend startup. Restart after updating artifacts. With local Edge, Chrome, Playwright and pypdf, run `python evaluation/verify_step19_7b.py`. It uses a fake audio device, a local synthetic file and isolated sessions.
