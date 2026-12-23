# Indian speech comparison · Step 19.7B

**Decision.** Use the multilingual IndicConformer 600M RNN-T Hindi head for explicitly selected Hindi and Hinglish on this development machine. It recovered all 16 Hindi numeric targets and 15 of 17 Hinglish targets. Keep English and Automatic on Whisper Base. The optional manual Hindi retry still uses Whisper. The 600M model is expensive in memory and startup time, and the sample is small. Production defaults stay unchanged.

## Try the local interface

In the [speech lab](http://127.0.0.1:5173/speech-test), select the Hindi test set, Hindi recognition and **All 7 Hindi decoders**. Advance to test 2 and record “Mere parivaar ki saalana aay dedh lakh rupaye hai.” Stop, replay, then compare. Check for family, annual and 150000. For mixed speech also run Small with English recognition on the same clip. Delete the clip after review. Only submitted audio goes to the loopback backend. The comparison uses one decoded buffer and never sends text to chat or silently replaces an unavailable decoder.

In [Benchmark Analytics](http://127.0.0.1:5173/evaluation), choose **Indian speech · 19.7B**. Select forced Hindi for all seven columns. The synthetic Hindi view contains 25 clips. The separate human view contains five. Hinglish has no human recordings. Earlier English, automatic and stress measurements remain labeled separately. Scroll the table horizontally on mobile.

[Speech lab](step19-7b/indic.png) · [Mobile lab](step19-7b/indic-mobile.png) · [Dashboard](step19-7b/dashboard.png) · [Mobile dashboard](step19-7b/mobile.png) · [Reviewed draft](step19-7b/review.png)

## Paired measurements

[Aggregate results](../evaluation/step19_7b_paired.json) come from **487 fresh offline CPU runs**. Seven decoders each processed 30 Hindi and 30 Hinglish clips plus a joined Hindi paragraph. Base and Small each also decoded the 30 mixed clips with an English hint. All trials completed. The runner checks decoded PCM against the [original fingerprints](../evaluation/step19_7b_results.json). It provides no labels or reference text to the recognizers. English-only controls remain in the earlier report. The earlier [Vosk artifact](../evaluation/step19_7b_vosk.json) predates the new extraction rules.

Hindi WER and CER include 25 synthetic and five human recordings. Critical facts are labeled on synthetic prompts only. All score columns except counts and times are percentages. Lower word and character error rates are better. Higher F1 and numeric accuracy are better.

| Hindi decoder | Raw WER / CER | Normalized WER / CER | Critical F1 | Numbers | Warm median / p95 ms |
| --- | --- | --- | ---: | ---: | ---: |
| Whisper Base | 108.01 / 87.40 | 107.19 / 73.73 | 0.00 | 0/16 | 1048 / 9430 |
| Whisper Small | 59.58 / 21.87 | 51.08 / 24.75 | 19.61 | 0/16 | 2670 / 9712 |
| Vosk Hindi | 22.65 / 6.95 | 9.71 / 5.03 | 93.18 | 15/16 | 673 / 2427 |
| Indic Hindi CTC | 19.86 / 4.70 | 4.32 / 1.21 | 86.75 | 14/16 | 191 / 908 |
| Indic Hindi RNN-T | 19.51 / 4.43 | 4.68 / 1.21 | 83.95 | 13/16 | 334 / 1432 |
| Indic 600M CTC | 18.82 / 4.29 | 3.24 / 1.21 | 96.63 | 16/16 | 505 / 1758 |
| Indic 600M RNN-T | 18.47 / 4.22 | 3.24 / 1.08 | 96.63 | 16/16 | 497 / 2004 |

| Hinglish decoder and hint | Raw WER / CER | Normalized WER / CER | Critical F1 | Numbers | Warm median / p95 ms |
| --- | --- | --- | ---: | ---: | ---: |
| Whisper Base hi | 99.48 / 78.61 | 92.31 / 71.66 | 21.82 | 3/17 | 957 / 2401 |
| Whisper Small hi | 100 / 87.04 | 52.75 / 32.59 | 15.09 | 3/17 | 3009.5 / 4869 |
| Whisper Base en | 95.36 / 61.48 | 87.36 / 55.26 | 62.16 | 8/17 | 876.5 / 2562 |
| Whisper Small en | 90.72 / 57.57 | 81.32 / 51.32 | 80.46 | 11/17 | 2376 / 3234 |
| Vosk Hindi | 101.55 / 87.48 | 22.53 / 13.36 | 79.52 | 9/17 | 687 / 1047 |
| Indic Hindi CTC | 100 / 88.00 | 19.78 / 15.18 | 81.40 | 11/17 | 167.5 / 425 |
| Indic Hindi RNN-T | 100 / 88.09 | 17.58 / 12.45 | 84.09 | 12/17 | 333.5 / 545 |
| Indic 600M CTC | 100 / 87.83 | 15.38 / 10.12 | 86.36 | 14/17 | 429 / 607 |
| Indic 600M RNN-T | 100 / 87.91 | 14.84 / 10.02 | 88.89 | 15/17 | 485 / 666 |

### What changed and what still fails

- On five FLEURS Hindi recordings, raw WER was 109.76 Base, 54.47 Small, 20.33 Vosk, 14.63 Hindi CTC, **13.82 Hindi RNN-T**, 17.07 multilingual CTC and 16.26 multilingual RNN-T. The best human read-speech score came from the Hindi-only checkpoint. The assistant prioritizes critical facts and numbers across both language settings.
- The 600M RNN-T decoder recovered 43 of 46 Hindi field-value pairs with 43 predictions, including all five amounts. Exact matches were 22/25. It missed one of three document negations. On mixed speech it recovered 40/49 pairs with 41 predictions and matched 25/30 complete prompts. It recovered 5/5 negative documents, 4/6 incomes, **0/3 income periods** and 2/3 corrections. No decoder produced a false zero income. The joined paragraph still lost school and marks fields. Small with English decoding recovered 3/3 mixed periods but produced false facts on 3/30 clips, compared with 1/30 for 600M RNN-T. Check the original and explicitly confirm amounts, periods, documents and corrections.
- We compared the same RNN-T 600M outputs with the extraction code at `43c6759`. Hindi F1 rose from 93.18 to 96.63. Hinglish F1 rose from 50.00 to 88.89, with numeric hits increasing from 5 to 15 of 17. These are extraction gains. No model was fine-tuned. Changes include Devanagari spellings of English words, explicit percent units, scoped document possession, negative documents and approval intent. Reference text never supplies missing facts.
- Seven held Hindi prompts scored 96.30 F1 with 600M RNN-T and 100 with Vosk. On nine held mixed prompts, 600M RNN-T initially scored **78.57** versus 85.71 for Small English. Reviewing a missed approval request revealed that “अप्रूव” needed the approval boundary. The regression fix increased the mixed subset to **85.71** and overall mixed F1 from 86.67 to 88.89. The dashboard includes the fix. Treat these mixed scores as post-review measurements. A new blind test is needed.
- Raw WER compares whitespace tokens and CER compares Unicode characters. Devanagari output compared with Roman Hinglish can yield 100% raw WER even with correct facts. Insertions can exceed 100%. Normalization uses punctuation, spoken quantities, currency handling and approximate Roman rendering. It can mask spelling errors. F1 is twice the exact matched field-value count divided by predictions plus labeled fields. Empty results count as misses. Review flags cannot establish accuracy.

### Corpus and limits

The [original material and license notes](SPEECH_BENCHMARK.md) and [additional prompts](../evaluation/step19_7b_references.json) apply. Pratham reads synthetic Hindi and phonetic Hinglish. Google FLEURS Hindi test audio is CC BY 4.0. Pratham's source dataset specifies CC BY-NC-SA 4.0. Synthetic audio stays local for noncommercial evaluation. The paragraph reuses four clips. The same synthetic voice spans the splits. No representative human Hinglish, physical microphone, spontaneous speech, accent or background-noise estimate is available. Measurements reflect local CPU load and can vary across runs.

## Runtime and access

The installer uses the existing Hugging Face login and checks downloaded bytes against pinned repository metadata, SHA-256 for LFS and Git blob IDs for other files. Both restricted snapshots required authenticated access and were verified. They stay under `%USERPROFILE%\.cache\jansathi-speech`. Do not commit credentials, checkpoints, recordings or local decode caches.

| Model | Revision and verified bytes | Runtime |
| --- | --- | --- |
| [AI4Bharat Hindi](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large) | MIT · `deada84ce880997c56ee933aa21571d768264700` · 523,195,898 | NeMo archive with a separate local tensor cache, read with PyTorch weights-only memory mapping. The frozen 17-layer implementation is specific to this snapshot. |
| [AI4Bharat multilingual](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual) | MIT · `2a77d305038dfc502fd9464e7d028b90381976cb` · 2,556,502,929 | ONNX Runtime CPU. Local preprocessing reads the checked window and mel matrix from the TorchScript archive. Only the Hindi mask and joint head were evaluated. |
| [Vosk small Hindi 0.22](https://alphacephei.com/vosk/models) | Apache 2.0 · 82,084,166 unpacked | Optional isolated Windows Vosk 0.3.45 |
| Whisper Base / Small | Previously cached | Faster-Whisper 1.2.1 CPU INT8, four threads, beam 5 |

Windows, i5-13420H, 16 GB, Python 3.11, CPU Torch and ONNX Runtime. The two local adapters use greedy decoding. They do not execute downloaded Python or install NeMo. Numerical equivalence with the upstream training runtime has not been independently tested.

| Decoder | Load / first call ms | Peak process MiB | Median Hindi RTF |
| --- | ---: | ---: | ---: |
| Base | 950 / 2033 | 496.84 | 0.400 |
| Small | 1538 / 4270 | 979.99 | 1.035 |
| Vosk | 1030 / 1552 | 304.46 | 0.245 |
| Hindi CTC | 1942 / 3168 | 928.08 | 0.074 |
| Hindi RNN-T | 3670 / 4093 | 923.71 | 0.113 |
| 600M CTC | 3284 / 4705 | 2733.18 | 0.174 |
| 600M RNN-T | 3824 / 5064 | 2735.39 | 0.181 |

Warm measurements reuse the loaded engine. Real-time factor is decoder time divided by clip duration. Each cold figure is one observation, including engine setup in the first call. Local UI calls start isolated workers for Vosk and IndicConformer, incurring startup and import time on each request. The assistant tries the lightweight Hindi CTC path on missing weights or insufficient available memory, with a reported Whisper fallback if needed. Worker timeouts return an error. Empty speech does not trigger an automatic second guess. The comparison and assistant share inference limits. The lab retains its 175-second HTTP deadline.

## Reproduce

Use the [original cached audio and Whisper setup](SPEECH_BENCHMARK.md#local-reproduction), including the public manifests. For the first installation, run the authorized download with Hub access enabled. The backend environment already contains Torch, PyYAML and ONNX Runtime.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '0'
& $py evaluation/prepare_step19_7b_indic.py
& $py evaluation/prepare_step19_7b_vosk.py
$env:HF_HUB_OFFLINE = '1'
& $py -c "from evaluation.prepare_step19_6 import synthetic; synthetic('step19_7b_references.json')"
foreach ($model in 'base','small','vosk_hi','indic_hi','indic_hi_rnnt','indic_multi','indic_multi_rnnt') {
    & $py evaluation/run_step19_7b_paired.py $model
}
& $py evaluation/run_step19_7b_paired.py publish
```

The runner resumes matching `paired_*.jsonl` files in the private cache. Keep those files separate when changing decoder code or running independent trials. The published file excludes audio and transcripts. Restart the backend after updating measurements. Add these settings to the [demo startup](INTERACTIVE_DEMO.md#local-startup) before launching FastAPI.

```powershell
$env:SPEECH_TEST_ENABLED = 'true'
$env:WHISPER_SMALL_HINDI_RETRY = 'true'
$env:VOSK_HINDI_LAB = 'true'
$env:INDIC_SPEECH_ENABLED = 'true'
$env:INDIAN_SPEECH_ROUTING = 'true'
```

Run `python evaluation/verify_step19_7b.py` with local Chrome, Edge, Playwright and pypdf. It uses simulated microphones and synthetic files. The [browser measurements](../evaluation/step19_7b_browser.json) distinguish reviewed edits from raw recognition.


## Workflow verification

Chrome checked the dashboard on desktop and mobile, the synthetic and human filters and the mixed held subset. Edge recorded and replayed synthetic audio, tested the model comparisons, checked disagreements and removed the clip. A Hinglish microphone request used the Hindi head and preserved the negative statement about the missing income certificate.

The final Edge comparison on the 2.95-second income clip took 22.60 seconds in summed model wall times. The 600M RNN-T worker took 5.292 seconds including startup. An earlier repeated comparison timed out during a system clock jump. The final check used separate browser sessions for the assistant and lab.

All eight reviewed demo turns matched typed controls. Turns 1 and 5 required edits. The fictional student moved from Pathway A (4/5) to B (3/5) after the income correction. The PDF contained 420000, excluded the superseded 150000 and retained evidence and human review. The final turn enforced the approval boundary. These workflow checks give no raw speech credit for edits. Nine additional Chrome PDF examples passed page count, A4 dimensions, text, source, internal link, outline and privacy checks.
