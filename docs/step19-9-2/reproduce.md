# Step 19.9.2 reproduction

## Offline only

Use separate PowerShell shells in the checkout. Set these before every application import. Keep test files disposable and outside the checkout.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
Set-Item Env:GROQ_API_KEY -Value ' '
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN='1'
$env:APP_ENV='development'
$env:CITIZEN_SERVICE_MODE='public'
$env:CITIZEN_INTELLIGENCE_MODE='local'
$env:KNOWLEDGE_MODE='demo'
$env:KNOWLEDGE_PACK_PATH=' '
$env:PERSISTENCE_ENABLED='true'
$env:DATABASE_PATH=Join-Path $env:TEMP ("jansathi-hybrid-"+[guid]::NewGuid()+".db")
& $py -c "from backend import config as c; assert not c.GROQ_API_KEY and c.CITIZEN_SERVICE_MODE=='public' and c.CITIZEN_INTELLIGENCE_MODE=='local'"
if ($LASTEXITCODE) { throw 'Offline preflight failed' }
$w=Join-Path $env:TEMP ("js1992-"+[guid]::NewGuid())
New-Item -Type Directory $w,"$w/base","$w/pre","$w/post"
git archive ff9a2504b54be0008d328f32bf571071c02cfe8d -o "$w/base.tar"
tar -xf "$w/base.tar" -C "$w/base"
& $py evaluation/step19_9_2/baseline_state.py "$w/base" "$w/pre/state.json"
& $py evaluation/step19_9_2/baseline_state.py . "$w/post/state.json"
& $py evaluation/step19_9_2/paired.py "$w/mock.json"
```

Use the [earlier offline instructions](../step19-9-1/reproduce.md) with the starting SHA above to run the unchanged matrices and previous browser and audio suites. Use a distinct new destination for every run. The [earlier speech guide](../step19-9/reproduce.md) describes the difference between a harness failure and incomplete voice completion. Do not run simultaneous speech jobs. Keep the cached E5 suite separate from speech. Historical writers should use disposable paths or an isolated checkout.

Start the backend and frontend in separate local shells after the offline preflight. Use Python 3.14 for the installed Playwright tools only. The simulated browser script starts two disposable loopback processes sharing one database. It patches the SDK boundary in a test harness only. It needs the original frontend on port 5173.

```powershell
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
# Frontend shell
$env:VITE_API_BASE_URL='http://127.0.0.1:8000'
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
# Test shell in the working checkout, using the same $w as above
# First run both servers from the extracted archive with the existing interpreter
# and frontend dependencies. Run this once while those servers are listening.
py -3.14 -B evaluation/step19_9_2/baseline.py "$w/pre"
# Restart both from the working checkout with a fresh disposable database.
py -3.14 -B evaluation/step19_9_2/baseline.py "$w/post"
py -3.14 -B evaluation/step19_9_2/score.py "$w" "$w/mock.json" "$w/summary.json"
& $py evaluation/step19_9_2/mock_browser.py
& $py -m pip check
& $py -m backend.knowledge.public_scholarships
& $py evaluation/run_step19_7f.py
& $py evaluation/step19_7f1/evaluate.py
& $py evaluation/step19_7f2/evaluate.py
$env:CITIZEN_SERVICE_MODE='competition'
$env:PERSISTENCE_ENABLED='false'
$env:RUN_E5_INTEGRATION='1'
& $py -m pytest -q --tb=short
& $py evaluation/run_step19_7e.py check
npm.cmd --prefix frontend ls --depth=0 --offline
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

## Optional synthetic Groq experiment

**Leave this disabled without independent verification.** Public [billing information](https://console.groq.com/docs/billing-faqs) and [rate tables](https://console.groq.com/docs/rate-limits) cannot establish the account plan. Check the organization and project associated with the existing backend key in the console. Require the Free plan, standard inference at no charge, model access, remaining request and token allowances and all applicable minute and daily limits. If another process uses that quota, or remaining quota cannot be verified, stay local. Do not add billing, change plans or use a paid tier.

The [model catalog](https://console.groq.com/docs/models) and [strict-output documentation](https://console.groq.com/docs/structured-outputs) list openai/gpt-oss-20b. A model listing does not guarantee account availability or that this schema can be completed within 1024 output tokens. The SDK uses standard on-demand service, low reasoning effort and a 20 second deadline. There is no second generation step. Each dispatch reserves 6000 tokens against the configured total, including output and reasoning. Use a lower allowance than the verified remaining quota, allowing for any other usage. Require combined TPM above 6000 and RPM above 1. When separate input/output limits apply, also verify more than 5000 input and 1024 output tokens per minute. Wait at least 62 seconds between dispatches. Stop on any paid indication, authorization change or uncertainty. Do not repeat a blocked experiment by removing the ledger at `$HOME/.jansathi/step1992.sqlite3`.

Use the already configured key from backend/.env only. Never print or paste a credential into a command, browser, VITE variable or report. Only after the checks above, stop the local backend you started with Ctrl+C and use a **fresh backend shell**. Leave the frontend running. Use a new disposable database. Run only on a private loopback machine for the supervised experiment.

```powershell
$py='.\backend\.venv\Scripts\python.exe'
Remove-Item Env:GROQ_API_KEY -ErrorAction SilentlyContinue
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN='1'
$env:APP_ENV='development'
$env:CITIZEN_SERVICE_MODE='public'
$env:KNOWLEDGE_MODE='demo'
$env:KNOWLEDGE_PACK_PATH=' '
$env:PERSISTENCE_ENABLED='true'
$env:DATABASE_PATH=Join-Path $env:TEMP ("js-free-"+[guid]::NewGuid()+".db")
$env:GROQ_MODEL='openai/gpt-oss-20b'
$env:CITIZEN_INTELLIGENCE_MODE='groq_hybrid'
$env:GROQ_FREE_RPM=Read-Host 'Verified organization RPM'
$env:GROQ_FREE_TPM=Read-Host 'Verified organization TPM'
$env:GROQ_FREE_ATTEMPTS=Read-Host 'Cumulative ceiling including prior reservations, maximum 8 for the supervised follow-up'
$env:GROQ_FREE_TOKENS=Read-Host 'Cumulative token reservation including prior attempts, maximum 48000 for this follow-up'
$env:GROQ_FREE_VERIFIED='yes'
& $py -c "from backend.intelligence.experiment import status; s=status(); print(s); assert s['enabled']"
if ($LASTEXITCODE) { throw 'Experiment unavailable' }
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

For the completed follow-up the cumulative limits were 8 attempts and 48,000 tokens. Four reservations remain under those ceilings. This is historical accounting, not standing permission for more calls. For a separately authorized replay, use Chrome with a fresh profile and a disposable backend. The measured run redirected only the frontend API port to an isolated loopback instance. The standard port works when the local backend has stopped.

Open the original site in a fresh profile. Select English interface, Both display and Hinglish replies. Tick the temporary synthetic-text checkbox. Paste only the first [approved synthetic example](../../backend/intelligence/synthetic.json). Check the route and every detail in the proposed group. For the original replay, enter “11” first and verify the group remains open with an empty report. If accurate, answer “Haan, sahi hai”. Supply West Bengal, 2025-26 and WBBSE only when asked. View the report. Wait at least 62 seconds from the first dispatch. A separate correction example in the same inventory requires another explicit confirmation. Uncheck to revert immediately. Never enter real information. A disabled checkbox or missing control is not permission to bypass the gate.

For the optional preselected browser probe instead, in a separate clean client shell without credentials, set `$env:RUN_VERIFIED_FREE_EXPERIMENT='yes'` and run `py -3.14 -B evaluation/step19_9_2/live.py "$w/live.jsonl"`. It opens fresh synthetic cases, records only route metadata and timings, declines proposals and stops on fallback. It cannot establish successful guided completion by itself. Include all such attempts in the same aggregate budget. Stop the experimental server, close the experiment shells and restart with the offline preflight and local mode. Verify `/api/v1/citizen-intelligence` returns disabled.
