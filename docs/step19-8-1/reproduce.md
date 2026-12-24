# Reproduce 19.8.1

Use the Windows checkout with the existing backend virtual environment, cached E5 and the previously authorized local speech assets. Browser tools use the separate Python 3.14 installation with Playwright, pypdf and installed Chrome and Edge. PyMuPDF runs under the project interpreter. Use fresh output folders. Keep the same safety settings at the start of every shell.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
$env:PYTHONUTF8='1'
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
Set-Item Env:GROQ_API_KEY -Value ' '
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN='1'
$env:APP_ENV='development'
$env:CITIZEN_SERVICE_MODE='public'
$env:KNOWLEDGE_MODE='demo'
$env:KNOWLEDGE_PACK_PATH=' '
$env:PERSISTENCE_ENABLED='true'
$env:DATABASE_PATH=Join-Path $env:TEMP ("jansathi-198-"+[guid]::NewGuid()+".db")
& $py -c "from backend import config as c; assert not c.GROQ_API_KEY and c.CITIZEN_SERVICE_MODE == 'public'"
if ($LASTEXITCODE) { throw 'Offline preflight failed' }
```

## Paired evaluation

Use separate processes for both versions. The case files and graders stay in the current checkout. The application imports come from the selected tree. The original measurement script and supplemental scorer both check their manifests.

```powershell
$w=Join-Path $env:TEMP ("js1981-"+[guid]::NewGuid())
New-Item -ItemType Directory -Path $w,"$w/base","$w/post"
git archive 483cafdd1293a7897a0b5770cd1a7fee2868220e -o "$w/base.tar"
tar -xf "$w/base.tar" -C "$w/base"
foreach ($v in 'base','end') {
  $tree=if ($v -eq 'base') { "$w/base" } else { '.' }
  foreach ($s in 'journeys','dev','held','known') {
    & $py evaluation/step19_8/measure.py $tree $s "$w/$v-$s.json"
  }
  & $py evaluation/step19_8/summary.py "$w/$v-journeys.json"
  foreach ($s in 'dev','challenge') {
    & $py evaluation/step19_8_1/score.py $tree $s "$w/$v-supplement-$s.json"
  }
}
& $py evaluation/step19_8/transfer.py "$w/transfer.json"
& $py -m pip check
& $py -m backend.knowledge.public_scholarships
& $py evaluation/run_step19_7f.py
& $py evaluation/step19_7f1/evaluate.py
& $py evaluation/step19_7f2/evaluate.py
```

The actual challenge pair ran after development tuning. All inputs are now exposed. In a separate shell with the same preflight, use the default competition mode for historical checks.

```powershell
$env:CITIZEN_SERVICE_MODE='competition'
$env:PERSISTENCE_ENABLED='false'
$env:RUN_E5_INTEGRATION='1'
& $py -m pytest -q --tb=short
foreach ($v in '7e','7d','7c') { & $py "evaluation/run_step19_$v.py" check }
& $py evaluation/run_step19_5_text.py --frozen
& $py evaluation/run_step19_2_evaluation.py --frozen
& $py evaluation/run_step19_3_evaluation.py
npm.cmd --prefix frontend ls --depth=0 --offline
foreach ($t in 'test','lint','build') { npm.cmd --prefix frontend run $t }
```

Run historical writers in a disposable exported copy with the absolute project interpreter. This run redirected evaluation writes to scratch. The public isolation script was `evaluation/step19_7f2/restart.py`. The competition commands were `python -m evaluation.run_step14_evaluation` and equivalents for 15, 17 and 16. Do not replace tracked results.

## Browser checks

Use separate preflighted shells for the two development servers. Keep simulated device flags in the supplied runners. Do not interact with a physical microphone.

```powershell
foreach ($n in 'INDIC_SPEECH_ENABLED','INDIAN_SPEECH_ROUTING','DEMO_JOURNEY_ENABLED','EVALUATION_ENABLED','SPEECH_TEST_ENABLED','WHISPER_SMALL_HINDI_RETRY','VOSK_HINDI_LAB') { Set-Item "Env:$n" -Value true }
$env:WHISPER_MODEL='base'
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
# Separate shell
$env:VITE_API_BASE_URL='http://127.0.0.1:8000'
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

In the evaluation shell with public mode and the fresh output path, run the following.

```powershell
py -3.14 -B evaluation/step19_8_1/incidents.py "$w/post" chrome msedge
foreach ($b in 'chrome','msedge') { py -3.14 -B evaluation/pre19_8_audit/replay.py $b "$w/post/$b.json" }
py -3.14 -B evaluation/step19_8/known.py "$w/post/chrome.json" "$w/post/msedge.json"
py -3.14 -B evaluation/pre19_8_audit/boundary.py
py -3.14 -B evaluation/step19_8/mobile.py "$w/post"
py -3.14 -B evaluation/step19_8/surfaces.py
py -3.14 -B evaluation/step19_8/print_check.py "$w/post"
& $py evaluation/step19_8_1/restart.py
py -3.14 -B evaluation/step19_8/dashboard.py
py -3.14 -B evaluation/step19_8/speech.py "$w/speech1.json"
py -3.14 -B evaluation/step19_8/speech.py "$w/speech2.json"
py -3.14 -B -c "import sys;sys.path.insert(0,'evaluation');import verify_step19_7e_browser as e;from pathlib import Path;e.SHOTS=e.ROOT=Path(r'$w');e.main('regression')"
```

For production frontend guards, run `npm.cmd --prefix frontend run preview -- --host 127.0.0.1 --port 4173 --strictPort` after the build and `py -3.14 -B evaluation/step19_8/dashboard.py preview`. The restart runner creates its own temporary DB and loopback port, verifies the actual save endpoint, restarts the backend and drives the existing UI. It expires only those disposable rows. Browser time includes rendering and local transport. Do not commit PDFs, session data, cookies, recordings or raw logs.
