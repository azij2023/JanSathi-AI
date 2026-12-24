# Step 19.9.1 local reproduction

Use Windows PowerShell and the project Python 3.11 environment. In **each shell**, apply the [offline preflight](../step19-8-1/reproduce.md) before importing the application. Blank the Groq key, disable online Hugging Face and Transformers access, use public development mode and a disposable SQLite file. Verify the effective configuration. Use the approved cached synthetic fixtures and Python 3.14 Playwright installation only. No downloads, real microphone, live provider calls or real applications.

```powershell
$w = Join-Path $env:TEMP ("js1991-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $w,"$w/base","$w/pre","$w/post"
git archive c9a47ff9e2ad7c0fc881739d008f953f81359de3 -o "$w/start.tar"
tar -xf "$w/start.tar" -C "$w/base"
foreach ($phase in 'pre','post') {
  $tree = if ($phase -eq 'pre') { "$w/base" } else { '.' }
  & $py evaluation/step19_9_1/matrix.py $tree "$w/$phase/results.json"
  & $py evaluation/step19_9_1/trace.py $tree "$w/$phase/trace.json"
}
```

Use the [19.9 regression guide](../step19-9/reproduce.md) with the archive above. Preserve earlier files and write the certificate matrix separately. Use new paths for every attempt. Check per-turn errors and output counts. The frozen scorer recorded an unused field called proposal. Read the actual typed income draft from trace.py. This separate trace also records profile certificate state and structured report fields. Neither script exports session IDs.

For each phase, start the corresponding application using the development flags and loopback ports 8000 and 5173 from the preflight. Verify health, features and public catalog version first. Start with the original 12 turns on each browser. Run these separately with no other large jobs. Replace post with pre for the baseline.

```powershell
py -3.14 -B evaluation/step19_9_1/live.py "$w/post"
py -3.14 -B evaluation/step19_9/audio.py "$w/post/voice.json"
$voiceExit = $LASTEXITCODE
```

The original voice check exits 2 for an incomplete task. Preserve it. The separate responsive probe needs the revised app. It sends individual, unedited Roman drafts. Use only matching synthetic answers for the displayed question. English yes uses the English microphone setting. Count all interventions and report the responsive profile before adding any service context.

```powershell
py -3.14 -B evaluation/step19_9_1/responsive.py "$w/post/responsive.json"
& $py evaluation/step19_9_1/trace.py . "$w/post/combined.json" "$w/post/responsive.json" "$w/post/voice.json"
py -3.14 -B evaluation/step19_9_1/score.py "$w/post"
& $py evaluation/step19_9_1/restart.py
```

The restart harness redirects the site's API to two consecutive loopback processes sharing a temporary file. It saves only synthetic cases. Run the earlier browser, PDF, dashboard, demo and competition commands linked above. In a fresh competition shell with persistence disabled and cached E5 enabled run `& $py -m pytest -q --tb=short`. Focused tests are in `backend/tests/test_spoken_income.py`. Never commit recordings, browser profiles, logs, databases or print files.
