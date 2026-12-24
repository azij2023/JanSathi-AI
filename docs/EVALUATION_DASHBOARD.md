# Evaluation dashboard · Step 18

Under Benchmark Analytics, switch between Historical 19.6 and [Indian speech 19.7B](INDIAN_SPEECH_BENCHMARK.md). The gated local endpoint /api/v1/evaluation/indian-speech projects aggregate metrics only. Choose forced Hindi to compare Base, Small, Vosk, Hindi IndicConformer and multilingual 600M. Both IndicConformer checkpoints have separate CTC and RNN-T rows in the data and columns in the table. Scroll horizontally on small screens. Clean, development and held subsets use fresh paired runs. English source, automatic mode and stress controls retain the earlier 19.7B measurements. The held Hinglish score includes a later approval-intent fix. See the [report](INDIAN_SPEECH_BENCHMARK.md) for the earlier score.

The dashboard shows how the assistant handles **fictional, synthetic examples**. It explains recorded software behavior, including failures. Citizen reports, eligibility decisions and authenticity verification are outside this view.

## Speech comparison in Benchmark Analytics

Step 19.6 keeps the six existing tabs. Choose **Benchmark Analytics** and use the speech section to compare the two local models. Choose synthetic prompts or licensed human speech first. Select language, audio condition and decoding mode. Recharts and the adjacent table use the same measured data. Error rates can exceed 100% when extra words appear. Dashes indicate unavailable measurements, including application facts for general read speech.

[Speech methodology and attribution](SPEECH_BENCHMARK.md) covers generated and public clips, latency, memory, paired transformations and known limitations. The new `/api/v1/evaluation/speech` route uses the dashboard guard and projects only metrics from `evaluation/step19_6_results.json`. It cannot access local clips, session records or raw transcripts. The [guided speech test](http://127.0.0.1:5173/speech-test) additionally requires a loopback development process with `SPEECH_TEST_ENABLED=true`. It runs real local inference on request and never adds the clip to the dashboard dataset.

![Speech comparison](step19-6/dashboard.png)

## Run locally

Use the existing Python 3.11 environment and installed frontend packages. Run `npm.cmd --prefix frontend ci` after pulling the updated lockfile. Start FastAPI from the repository root in PowerShell.

```powershell
$env:EVALUATION_ENABLED = 'true'
$env:KNOWLEDGE_MODE = 'demo'
$env:KNOWLEDGE_PACK_PATH = ' '
$env:GROQ_API_KEY = ' '
$env:HF_HUB_OFFLINE = '1'
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

A single space overrides .env values and is trimmed to empty by the configuration loader. In a second terminal run the following command.

```powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open [System evaluation](http://127.0.0.1:5173/evaluation). The [overview API](http://127.0.0.1:8000/api/v1/evaluation/overview) is a quick configuration check. Set `EVALUATION_ENABLED=false` and restart FastAPI to disable the endpoints. This is the default. Keep the server on loopback and do not expose it via a reverse proxy.

## Six views

| View | What to try |
|---|---|
| [Overview](evaluation/overview.png) | Expand a source label for the sample, definition, mode, recorded time if available and limitations. |
| [Knowledge Graph](evaluation/graph.png) | Select annual family income, then **Trace supporting evidence**. Follow the source ID into the explorer. |
| [Reasoning Trace](evaluation/trace.png) | Choose Income correction and compare both turns. Expand a stage to inspect observations and outcomes. |
| [Evidence Explorer](evaluation/evidence.png) | Filter text or source, expand linked records and open the source inside a service graph. |
| [Benchmark Analytics](evaluation/analytics.png) | Switch retrieval split, compare latency or hit rates and expand the exact values table. |
| [Failure Analysis](evaluation/failures.png) | Filter component and status. Expand a resolution to see known causes and remaining limitations. |

Use arrow keys, Home and End in the tab list. The graph's connected records and search buttons provide keyboard navigation. Dense tables scroll within their panels. The dashboard interface is in English. Recorded Hindi and Hinglish messages retain their original language.

## Architecture and data flow

```mermaid
flowchart LR
  Cases[Synthetic cases] --> Recorder[Offline recorder]
  Recorder --> Workflow[Existing LangGraph workflow]
  Workflow --> Engines[Policy, documents and retrieval]
  Engines --> Snap[Sanitized recordings]
  Pack[Bundled demo pack] --> Graph[Cached NetworkX graph]
  Graph --> Engines
  Graph --> API[Guarded FastAPI projections]
  Snap --> API
  Bench[Recorded benchmark JSON] --> API
  API --> Axios[Existing Axios client]
  Axios --> React[Lazy React dashboard]
  React --> Flow[React Flow]
  React --> Charts[Recharts and tables]
```

Only Vite development builds on loopback load the dashboard. FastAPI checks the feature flag, client and host, browser origin, demo mode, absence of a custom path and fictional demo-only metadata. The API has no workflow/session input, database access, provider calls, model initialization or arbitrary file selector. GET responses use explicit Pydantic projections. The client disables credentialed cross-origin requests, cancels obsolete requests and renders only the requested resource. Server-side caches hold the shared graph, fixed benchmark files and validated trace records. Restart after replacing artifacts. Use trusted repository artifacts only.

All endpoints below are GET requests relative to `/api/v1/evaluation`.

| Path | Output |
|---|---|
| `/overview`, `/benchmarks` | Summary and full measurement series. Missing or invalid measurements appear as unavailable. |
| `/failures` | Historical and rerun observations with sanitized expected and actual values. |
| `/scenarios`, `/scenarios/{scenario_id}` | Scenario index and a single recording with turns. |
| `/graph?service={id}` | Service choices and one scoped topology. Defaults to the first service. |
| `/graph/nodes/{kind:id}?service={id}` | Node description, direct citations and typed paths within that service. |
| `/evidence?service={id}&q={text}`, `/evidence/{source_id}` | Demo passages and linked records. Both list parameters are optional. |

Disabled access or unknown records return 404. Invalid identifiers and oversized queries return 422. Missing recordings return 503. No API exposes raw provider diagnostics.

### Graph and evidence

Step 11 service subgraphs and `trace_evidence` supply the records. The client initially places the service and its requirements in columns. Selecting a record places incoming neighbors on the left and outgoing neighbors on the right. Filters, collapse, zoom, pan, fit, reset and the minimap help inspect a large neighborhood. Selecting a path displays its actual edges in sequence. One example is `REQUIRES → GOVERNED_BY → SUPPORTED_BY`. Source records retain page, section, version and original wording. A link demonstrates provenance only. A source without a linked service has no pathway button.

### Recorded execution

`evaluation/run_step18_traces.py` wraps the existing compiled LangGraph handlers for offline measurement. It uses the Step 15 fixtures, synthetic starting facts and a fresh in-memory workflow per scenario. The optional handler wrapper is absent from normal execution. Input and output projections omit session identifiers, prompts, provider payloads and hidden model reasoning. Durations use a monotonic timer. Skipped branches appear after the ordered execution and have no timing.

Thirteen scenarios cover complete and missing information, missing or expired proof, substitution, exemption, correction, contradiction, ambiguous academic evidence, unsupported requests, approval refusal, Hindi and Hinglish. The waiver uses an isolated fictional pack. Its modified passages cannot open canonical sources. Language preference and detected language are separate. Assessment includes graph-backed policy evaluation, evidence checks, self-reports, document readiness and proposed actions. A document inquiry can trigger retrieval after assessment. A boundary request can go directly to finalization.

In the correction recording, income changes from ₹1,50,000 to ₹4,50,000. The engine evaluates the fictional inclusive band of ₹0–₹3,00,000 and changes the provisional requirement result. The missing income certificate keeps readiness at 4/5. In a separate case, a school letter fulfills one admission-proof obligation, reaching 5/5. Missing income leaves 4/4 confirmed and one unresolved, so the percentage is suppressed.

## Measurement definitions and findings

The overview counts **256 case entries** across five synthetic sets (72 + 36 + 46 + 54 + 48). Replays, method variants, workflow timings and report regressions do not add cases. Entries can overlap. There is no combined accuracy.

| Benchmark | Definition and measured result |
|---|---|
| Step 11 | 37 records and 82 directed edges. All 29 material nodes have direct citations to one or more of eight sources. |
| Step 12 | Each method uses identical query IDs and expected sources per split. Hit rate counts an expected source in the first k results. MRR averages reciprocal first-hit rank with zero for misses. Hybrid RRF scored 33/34 at one, 34/34 at three and 33.5/34 = 0.9853 MRR. Twelve rejection cases are outside the rank denominators. |
| Step 14 | 54/54 expected policy results matched, including four actual human-review and nine missing-information results. Nine cases are in the exception group. Categories can overlap. |
| Step 15 | 48/48 cases matched. Observed states matched 258/258. Alternative, exemption, missing-set and threshold-fixture checks matched 14/14, 5/5, 48/48 and 3/3. These include isolated fixtures. |
| Step 7.5 rerun | Exact deterministic intent matched 32/36. Authored English, Hindi and Hinglish labels produced 17/19, 7/9 and 8/8. Exact field precision was 63/74 and recall 63/70. F1 is twice the matches over predicted plus expected fields, 126/144 = 87.5%. Correction flags matched 6/6 and document states 16/18. |
| Step 7.3 rerun | The earlier field schema and splits are reported separately. Intent matched 46/60 development and 4/12 held-out, down from archived 60/60 and 9/12. Twenty cases returned unknown before provider fallback. Repeated splits are regression checks with limited independence. |
| Step 7.4 historical routing | Four of five hybrid cases stayed local. One used Groq with 515 recorded tokens. Direct probes are excluded. Cost is unavailable. No new provider traffic was generated. |

The earlier Step 7.5 state result was 17/18. F33 expresses a future need. The current extractor omits a pending status because an application has not been reported. The original expectation is preserved and counted as a miss. Step 7.4 T6, T8, T9 and T10 now match their expected fields offline. Their historical failures remain visible. Successful later provider probes do not establish that increasing the token budget resolved validation errors. Multilingual speech accuracy remains unevaluated.

Stored Step 13 workflow latency over 25 turns was 329.423 ms mean, 2.785 ms median and 13.425 ms nearest-rank P95. Startup skews the mean. Stored Step 12 hybrid mean, median and interpolated P95 were 8.801, 9.723 and 11.577 ms across 46 queries. The new offline rerun measured 10.239, 11.316 and 12.703 ms. The dashboard preserves the historical measurements. Cold component startup, warm repeated component timings and application-level turn durations have different scopes. The 14 recorded Step 18 turns had a 13.990 ms median and a 7.912 s first turn including local model initialization. Playback reads JSON. Hardware and cache state affect timing.

## Reproduction

Use the backend terminal settings above. The following command regenerates the two Step 18 JSON artifacts using existing local resources. The recorded timestamps and durations will change.

```powershell
$py = 'backend/.venv/Scripts/python.exe'
& $py -m evaluation.run_step18_traces
```

The original offline runners below reproduce earlier checks. Use a disposable checkout for runners that replace historical results. Preserve the archived JSON for comparisons. The semantic comparison requires the existing local E5 weights.

```powershell
& $py -m evaluation.run_extraction_evaluation
& $py -m evaluation.run_step7_5_evaluation
& $py -m evaluation.run_step12_retrieval_benchmark
& $py -m evaluation.run_step13_workflow_demo
& $py -m evaluation.run_step14_evaluation
& $py -m evaluation.run_step15_evaluation
& $py -m evaluation.run_step16_evaluation
& $py -m evaluation.run_step17_evaluation
$env:RUN_E5_INTEGRATION = '1'
& $py -m pytest backend -q
& $py -m pip check
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend ls --all
```

For an optional Windows browser check with Playwright and Chrome already installed, free ports 5173 and 18816 and run `python evaluation/check_step18_browser.py`. It starts local servers with a temporary database and an empty provider key, checks all tabs at three widths, tests assistant and report navigation, and captures the six desktop views. It performs no microphone or live provider evaluation.

## Step 19.7C

Open Benchmarks and choose a replay set under Conversation context. The protected context endpoint returns fixed aggregate counts and failure IDs. The trace view compares stage outputs with the previous recorded turn. See [method, measurements and limitations](CONTEXTUAL_INTELLIGENCE.md).

## Step 19.7D · Short-answer recovery

The protected recovery endpoint serves recorded summary data. The benchmark tab separates word errors, contextual state matches, simulated retry gains, button recovery and scripted journey outcomes. See [methods, results and limitations](CONVERSATION_RECOVERY.md).

## Step 19.7E · Citizen preparation

The citizen preparation panel compares paired fact sets, conflict agreement, held-out results, isolation, report and PDF content, startup and warm timing. The parity API requires development mode and the existing local dashboard access guard. See [citizen verification and limitations](CITIZEN_EXPERIENCE.md).

## Development import recovery

If Graph or Analytics fails, check module requests for HTTP 504 Outdated Optimize Dep. Stop only the project's Vite instance. Restart it with `npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort --force`, reload, expand relationships and toggle latency. Repeat after a normal restart. Keep the lockfile and installed dependencies. [Audit evidence](pre19-8-audit/README.md) distinguishes this development failure from production route guards.

## Step 19.8 · Reliability and generalization

Overview now reports the strict journey and endpoint counts separately. [Step 19.8](step19-8/README.md) explains the same-author split, exposure and limitations.
