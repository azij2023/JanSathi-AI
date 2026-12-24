# Reproduce the 19.9 measurements

Use Windows, the project Python 3.11 virtual environment and the existing Python 3.14 Playwright tools. Both installed browsers, existing authorized synthetic WAV fixtures and local inference caches are required for the voice probes. Do not fetch replacements. Run the [full offline preflight](../step19-8-1/reproduce.md) before application imports in **every shell**. Use disposable test databases and the development flags documented there. Keep all processes on loopback.

## Paired application checks

```powershell
$w=Join-Path $env:TEMP ("js199-"+[guid]::NewGuid())
New-Item -ItemType Directory -Path $w,"$w/base","$w/pre","$w/post"
git archive d6944fa5560c0077c83c2666b12f9a599962ae46 -o "$w/base.tar"
tar -xf "$w/base.tar" -C "$w/base"
foreach ($v in 'base','end') {
  $tree=if ($v -eq 'base') { "$w/base" } else { '.' }
  & $py evaluation/step19_9/matrix.py $tree "$w/$v-documents.json"
  & $py evaluation/step19_8_2/matrix.py $tree "$w/$v-m.json"
  foreach ($s in 'dev','challenge') {
    & $py evaluation/step19_8_1/score.py $tree $s "$w/$v-s-$s.json"
  }
  foreach ($s in 'journeys','dev','held','known') {
    & $py evaluation/step19_8/measure.py $tree $s "$w/$v-$s.json"
  }
  & $py evaluation/step19_8/summary.py "$w/$v-journeys.json"
}
& $py evaluation/step19_8/transfer.py "$w/transfer.json"
```

Each command runs a fresh interpreter. The frozen document matrix uses the six original START turns. Rows 0–32 have no detour. Rows 33–65 ask about application and deadline before the same cases. Inspect the turn errors and denominators even when a process exits successfully.

## Browser and audio

For a baseline repeat, run the backend from the exported copy using the absolute interpreter path and development-only local flags. Use the existing unchanged Vite frontend. Switch the backend to the revised checkout for the second pass. Confirm public mode and catalog version each time. Keep the runners in the revised tree. The recorded baseline was measured directly before application changes.

```powershell
# Use pre for the baseline, then post for the revised run.
$v='pre'
py -3.14 -B evaluation/step19_9/live.py "$w/$v"
py -3.14 -B evaluation/step19_9/audio.py "$w/$v/voice.json"
py -3.14 -B evaluation/step19_8/speech.py "$w/$v/old.json"
# Revised public checkout only
& $py evaluation/step19_9/restart.py
& $py evaluation/step19_8_2/restart.py
& $py evaluation/step19_8_1/restart.py
py -3.14 -B evaluation/step19_8_2/live.py "$w/post"
```

The new speech evaluator uses the synthetic stream helper and verifies the injected capture function before clicking record. It compares each actual local-only chat request to the visible editable draft. The four opening clips are submitted separately, followed by hi05. The first report is scored before enrollment retry or any assistance. The retry probe does not submit an enrollment assertion. Where the active prompt does not permit retry, a separate typed opening enables the control. A second session types START and sends a fresh hi05 draft. Any confirmation button and subsequent typed repair are scored separately. The supplied evaluator exits 1 for a harness error and 2 for incomplete audio-only work. A matching outcome from an incorrect transcript still requires semantic review. The historical helper can manually assemble and substitute text. Its process status cannot establish task completion.

Use the [previous regression commands](../step19-8-2/reproduce.md) and [full browser and competition commands](../step19-8-1/reproduce.md) for the 40-case replays, mobile, PDF, paused surfaces, guarded demo, lab, dashboards, historical evaluations, pip check, cached E5, npm listing, lint and build. Keep competition isolated with persistence off and RUN_E5_INTEGRATION=1. Redirect legacy writers to disposable output. The focused tests are `backend/tests/test_certificate_recovery.py`. Do not publish logs, recordings, PDFs, session identifiers or databases.

The first baseline probe attempted the retry control directly and timed out. The current harness checks for that control first and, if necessary, moves only the retry probe to a separate assisted context. It also checks the structured next action explicitly and signals an incomplete first journey with a nonzero exit code. The recorded baseline is preserved as originally observed. The original speech runner is byte-for-byte unchanged. To avoid memory contention, run the full backend suite separately from model and browser jobs, using a fresh local backend process.
