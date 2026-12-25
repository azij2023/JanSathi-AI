# Reproduction and results

Use the Windows checkout, Python 3.11 backend environment and installed Python 3.14 browser tools. Read the [previous offline instructions](../step19-9-2/reproduce.md) for the full preflight. Run this first in each offline shell.

```powershell
$py='.\backend\.venv\Scripts\python.exe'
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
$env:DATABASE_PATH=Join-Path $env:TEMP ("js-local-"+[guid]::NewGuid()+".db")
& $py -c "from backend import config as c; assert not c.GROQ_API_KEY and c.CITIZEN_SERVICE_MODE=='public' and c.CITIZEN_INTELLIGENCE_MODE=='local'"
if ($LASTEXITCODE) { throw 'Offline preflight failed' }
```

## Ordinary public site

Use these flags in the backend terminal. The bare server without flags may not select the cached Hindi head. The supervised launcher sets speech flags separately. No installs or downloads are required on this checkout.

```powershell
foreach ($n in 'INDIC_SPEECH_ENABLED','INDIAN_SPEECH_ROUTING','WHISPER_SMALL_HINDI_RETRY','DEMO_JOURNEY_ENABLED','EVALUATION_ENABLED','SPEECH_TEST_ENABLED','VOSK_HINDI_LAB') { Set-Item "Env:$n" -Value true }
$env:WHISPER_MODEL='base'
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
# Separate frontend terminal
$env:VITE_API_BASE_URL='http://127.0.0.1:8000'
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

## Offline evaluation

Run one speech job at a time. Do not run cached E5 concurrently with speech. Use distinct temporary destinations. For the initial comparison use an exported 072c7e7 checkout and the earlier default local server. The old run did not have the Indic flags enabled. Keep it separate from the post-change run. Use the [operator guide](manual.md) only for the authorized manual experiment. Do not repeat scored live calls.

```powershell
$w=Join-Path $env:TEMP ("js-voice-"+[guid]::NewGuid())
New-Item -ItemType Directory $w,"$w/base"
git archive 072c7e7 -o "$w/base.tar"
tar -xf "$w/base.tar" -C "$w/base"
& $py evaluation/step19_10/local.py "$w/base" "$w/before.json"
& $py evaluation/step19_10/local.py . "$w/after.json"
& $py evaluation/step19_10/mock.py "$w/mock.json"
py -3.14 -B evaluation/step19_10/browser.py
# First with baseline and then the revised server
py -3.14 -B evaluation/step19_9/audio.py "$w/before-audio.json"
py -3.14 -B evaluation/step19_9/audio.py "$w/after-audio.json"
py -3.14 -B evaluation/step19_9_1/responsive.py "$w/responsive.json"
py -3.14 -B evaluation/step19_10/score_voice.py "$w/before-audio.json" "$w/after-audio.json" "$w/responsive.json" "$w/scores.json"
& $py -m pip check
& $py -m backend.knowledge.public_scholarships
& $py evaluation/run_step19_7f.py
& $py evaluation/step19_7f1/evaluate.py
& $py evaluation/step19_7f2/evaluate.py
& $py evaluation/step19_9_2/mock_browser.py
& $py evaluation/step19_9_1/restart.py
$env:CITIZEN_SERVICE_MODE='competition'
$env:PERSISTENCE_ENABLED='false'
$env:RUN_E5_INTEGRATION='1'
& $py evaluation/run_step19_7e.py check
& $py -m pytest -q --tb=short
npm.cmd --prefix frontend ls --depth=0 --offline
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

Use [19.9.1](../step19-9-1/reproduce.md), [19.9](../step19-9/reproduce.md) and [19.8.1](../step19-8-1/reproduce.md) for frozen matrices, browser/PDF checks, preview and demo commands. Run the Step 16 SQLite benchmark in competition mode with its writer redirected to a disposable path. Preserve historical output.

Final backend 1,118 passed versus 1,091 previously. Frontend 68 passed versus 67. Pip, catalog, npm offline listing, lint, build, public F/F.1/F.2 and competition E scripts passed. SQLite batches 10, 100 and 1,000 passed. Historical scores stayed at income 35/36, certificate 66/66, marks 40/40, supplemental 24/24, development 210/210, holdout 90/90, controls 5/5, journeys and endpoints 36/51, exact turns 393/420.

Chrome and Edge ran the known replays, original journey, incident branches, keyboard/mobile, persistence and report checks. The separate offline control run injected synthetic audio and mocked Arabic output, verified the warning, one Hindi retry, draft preservation, privacy refusal, one simulated interpretation and local confirmation. Dashboard and production preview guards passed, along with the guarded demo and lab. Six corrected PDFs showed ₹4,20,000, neither stale value, and five source links each. Four paused controls omitted stale amounts. Hindi nulls per PDF remained 83 with pypdf and zero with PyMuPDF.
