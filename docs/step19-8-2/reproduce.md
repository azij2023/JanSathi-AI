# Reproducing the paired audit

Start in the checkout on Windows with the cached models, test dependencies, installed Chrome and Edge. Use the [19.8.1 reproduction guide](../step19-8-1/reproduce.md) for its full offline preflight **in every shell**, separate browser tools interpreter, development flags, local servers, build and historical commands. Use a fresh disposable database and output directory. Keep all traffic on loopback except Git. For this milestone use the following baseline export instead of the earlier archive.

```powershell
$w=Join-Path $env:TEMP ("js1982-"+[guid]::NewGuid())
New-Item -ItemType Directory -Path $w,"$w/base","$w/pre","$w/post"
git archive 53bf30f4272ba6d90c369e360821e68d30b9d74b -o "$w/base.tar"
tar -xf "$w/base.tar" -C "$w/base"
foreach ($v in 'base','end') {
  $tree=if ($v -eq 'base') { "$w/base" } else { '.' }
  & $py evaluation/step19_8_2/matrix.py $tree "$w/$v-matrix.json"
  foreach ($s in 'journeys','dev','held','known') {
    & $py evaluation/step19_8/measure.py $tree $s "$w/$v-$s.json"
  }
  & $py evaluation/step19_8/summary.py "$w/$v-journeys.json"
  foreach ($s in 'dev','challenge') {
    & $py evaluation/step19_8_1/score.py $tree $s "$w/$v-s-$s.json"
  }
}
& $py evaluation/step19_8/transfer.py "$w/transfer.json"
```

The new matrix uses public HTTP TestClient with local-only requests, then checks the in-memory snapshot and report on every scored turn. It imports the selected application tree in a fresh process. The five setup turns are excluded from the 65-turn denominator. The same-author cases and runners were hashed before changing the application. The original baseline ran on the live checkout before edits. For a repeat, start the public backend from the export using the absolute virtual-environment interpreter and fresh preflight, then run the first command below from the revised checkout. The frontend did not change. Switch the backend to the revised tree before the second command. Verify readiness before each launch.

```powershell
py -3.14 -B evaluation/step19_8_2/live.py "$w/pre"
# After switching to the revised backend
py -3.14 -B evaluation/step19_8_2/live.py "$w/post"
& $py evaluation/step19_8_2/restart.py
& $py evaluation/step19_8_1/restart.py
```

Each live run starts with the original 12 turns, then the 14 English incidents including the keyboard choice. It opens the case file before each incident and after the final answer. The revision-specific restart script launches two processes sequentially against a single temporary database. It verifies the browser endpoint and reads only synthetic rows. The two scripts require the Vite development server on port 5173.

Also run the earlier guide's 40-case replays, known scorer, boundary, mobile, surfaces, print, dashboard, simulated speech and guarded demo checks. Use fresh paths on retries. Compare each PDF using the pypdf observations in the print results and PyMuPDF page text from the project interpreter. Check the old and corrected rupee amounts, 78%, Hindi terms and null characters separately. Never publish raw logs or browser profiles.

The standard test shell uses competition, disabled persistence and RUN_E5_INTEGRATION=1 after the offline preflight. Run the full suite with `& $py -m pytest -q --tb=short`. The focused tests are in `backend/tests/test_result_assertions.py` and `backend/tests/test_student_marks.py`. Use the public shell for the catalog validator and F series. Use the earlier guide's competition commands for C, D, E, 19.5, 19.2, 19.3 and legacy writers with scratch output.
