# Currency normalization and income extraction · Step 19.7A

## Diagnosis at 0de91c6

| Expression following “Our annual family income is” | Before | Now |
| --- | --- | --- |
| Rs.1,50,000. | No amount | 150000, annual, family |
| $1,50,000 rupees. | 150000 silently accepted | 150000 candidate, annual, family. Ask whether the currency is INR |
| $1.50,000 rupees. | 0 from the suffix 000 rupees | Invalid grouping. Request digits |
| 1 lock 50,000 rupees. | 50000 from an incomplete phrase | Withhold and request digits |

The exact comma-only dollar example did not reproduce zero locally. The retained synthetic English sample en02 reproduced it with a decimal point in the first separator position. This is evidence of a failure mechanism. The original microphone capture was neither needed nor accessed.

The earlier quantity search could restart after a comma. A separate grouped-number expression ignored the dollar sign. The income clause scanner interpreted the period in Rs. as a sentence boundary. Standalone English hundreds followed by smaller words could lose their leading value. The speech scorer used the same extractor and displayed the resulting fields. The error occurred before the frontend, fact merge, persistence and policy comparison. The synthetic income labels are numeric and the scorer compares their values directly.

## Processing

1. Text chat, edited voice drafts and the isolated demo use deterministic extraction. The speech lab passes the raw transcript to that extractor. Reference sentences never prime the decoder.
2. `money_tokens` in `backend/intelligence/normalization.py` keeps source spans. It consumes currency markers, validates whole digit groups and uses the spoken vocabulary in `spoken_numbers.py`. Supported forms include ₹, Rs with optional period, INR, rupees, /-, Devanagari digits, Unicode spaces, Indian 1,50,000 and international 150,000 grouping. Decimal arithmetic scales the amount before returning compatible integers or fractional numeric values. Precision is limited to two decimal places for literal monetary inputs. Existing API floats remain for fractional facts.
3. Hundreds, thousands, hazar, hazaar, K in income context, lakh, lac, crore and descending compounds share cardinal parsing. For example, dedh lakh, डेढ़ लाख, 1.5 lakh, one hundred and fifty thousand and one lakh fifty thousand all represent 150000. Paune do lakh gives 175000. Unknown number words remain unresolved.
4. Income anchors and clause boundaries distinguish income from marks, classes, identifiers, dates, scholarships, fees and certificates. Explicit zero and “I have no income” are supported. Unknown income supplies no amount. The document statement “My income certificate is missing” now updates self-reported availability even before pathway selection in the fictional demo.
5. `interpret_income` distinguishes absent, invalid, unknown, ambiguous, unsupported and valid expressions. For a single conflicting amount its candidate retains owner, period, expression and magnitude. The workflow stores a pending proposal separately from usable facts. Yes to the localized INR question records the confirmation turn. No requests a replacement. Unsupported USD, GBP and EUR are withheld without conversion. Existing consent-based SQLite saves can resume a pending proposal. No transcript or source audio is added to persistence.
6. Family, personal, parent, guardian and other ownership remain distinct. Only annual family income is used directly for annual policy comparisons. The existing monthly rule multiplies by twelve only after confirmation and retains the monthly input and calculation evidence. Daily and weekly values need annual clarification. Unstated scope stays unset unless supplied by a specific pending question.
7. Corrections use directional words and the existing confirmation and history rules. A fieldless contrast must match the previous amount. Reassessment invalidates the stale path, evidence and checklist. Reports read workflow state. Edge confirmed that the corrected ₹4,20,000 replaced ₹1,50,000 in the PDF and switched fictional Pathway A to B.
8. The lab separates reference, original transcript, normalized text, candidate, currency status, extracted fields and mismatches. No fact is confirmed inside the lab. Raw WER and CER still compare original text. Normalized scores canonicalize valid quantities while retaining malformed separators and conflicting indicators. A correct magnitude alone cannot satisfy an INR field.

## Predeclared synthetic text benchmark

The [150 cases](../evaluation/step19_7a_cases.json) use 50 English, 50 Hindi and 50 Roman Hindi or mixed prompts. The last ten per language were held out. Cases reuse format templates, so these are regression checks with limited linguistic diversity. Contextual replies in this benchmark receive an income prefix. Separate workflow tests exercise actual pending questions.

| Measurement | [Before](../evaluation/step19_7a_before.json) | [After](../evaluation/step19_7a_results.json) |
| --- | --- | --- |
| Exact candidate magnitude | 86/111 | 111/111 |
| Currency classification | 66/111 | 111/111 |
| Period | 84/108 | 108/108 |
| Owner | 84/108 | 108/108 |
| Correction | 3/6 | 6/6 |
| Precision / recall | 320/342 · 320/438 | 438/438 · 438/438 |
| Micro F1 | 640/780 | 876/876 |
| False accepted amount | 21/60 | 0/60 |
| False zero | 0/147 | 0/147 |
| Ambiguity classification | 138/150 | 150/150 |
| Unsupported currencies | 0/12 | 12/12 |
| Parser clarification indication | 99/150 | 150/150 |
| Median extraction | 248 µs | 305.35 µs |

English magnitude improved from 28/37 to 37/37. Hindi and Roman Hindi each improved from 29/37 to 37/37. Each language matched 146/146 labeled fields. Held-out magnitude matched 27/27 across 30 cases. The benchmark counts magnitude even for a withheld candidate. False extraction counts accepted facts on negative cases. Clarification measures the parser signal for unsupported, ambiguous, unknown and invalid inputs. It does not count questions actually sent by the UI. The original parser had no explicit currency state, so the baseline treats accepted amounts as implied INR and others as absent. Timings cover the extractor on this machine, excluding ASR and workflow. The mixed-separator zero failure has a separate regression test.

## Replay of retained Step 19.6 transcripts

All 537 cached outputs from 70 source recordings were replayed. Repeated settings are correlated. Metrics include stress variants and exclude unlabeled targets. The 121 supplementary trials are separate from the paired runs. The original dashboard and benchmark artifacts remain historical.

| Metric, before → after | Base, 208 | Small, 208 | Base options, 121 |
| --- | --- | --- | --- |
| Income | 4 → 4 /38 | 5 → 5 /38 | 1 → 1 /28 |
| Owner | 6 → 4 /38 | 7 → 5 /38 | 10 → 2 /28 |
| Period | 4 → 2 /29 | 5 → 3 /29 | 9 → 1 /24 |
| Numbers | 56 → 56 /122 | 59 → 59 /122 | 24 → 24 /77 |
| Precision | 96.64 → 98.23% | 97.04 → 98.45% | 83.82 → 93.18% |
| Recall | 35.06 → 33.84% | 39.94 → 38.72% | 25.79 → 18.55% |
| Critical F1 | 51.45 → 50.34% | 56.59 → 55.58% | 39.45 → 30.94% |

Withholding damaged amounts also removed some correctly recognized owner and period labels from accepted facts. This cost recall. Among labeled income cases Base flagged five invalid and five unknown. Small flagged two invalid and two ambiguous. Historical currency and clarification labels were unavailable, so their replay accuracy is null. The synthetic text set measures those separately. There is no measured improvement in acoustic recognition. A fresh Edge check of the same cached synthetic en02 WAV with both models confirmed the two unsafe suffixes were withheld.

## Reproduction and review

Run from the project root with the previous [licensed local fixtures](SPEECH_BENCHMARK.md) available. The replay reads the existing local JSONL cache and writes only aggregates. The before artifact was generated with the same harness against the original extraction code using `--before` before editing. It is protected against overwrite.

```powershell
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
$py = '.\backend\.venv\Scripts\python.exe'
& $py evaluation/run_step19_7a.py
& $py -m pytest backend/tests/test_currency.py -q
python evaluation/verify_step19_7a.py
```

The browser script requires the existing local demo, lab and evaluation flags, Playwright, Edge and pypdf. It uses fresh synthetic sessions and no hardware microphone. See [currency clarification](step19-7a/currency.png), [updated report](step19-7a/corrected.png) and [synthetic lab comparison](step19-7a/lab.png).

The rules cannot reconstruct missing speech or resolve all dialects, currency codes, mixed clauses and unsupported scales. No currency exchange, official approval or automatic policy expansion is provided. Users still need to review numbers before sending.
