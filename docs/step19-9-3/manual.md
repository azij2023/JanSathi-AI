# One supervised owner call

The ordinary [citizen site](http://127.0.0.1:5173/) uses the local backend on port 8000. For the pilot, use the separate Chrome window opened by the launcher. It loads the same site and redirects its API requests to a disposable loopback backend. The backend accepts pilot requests only for the launcher's temporary browser owner. No Groq credential reaches the page. Do not use shared machines, real details, recordings or speech. The allowlist is exact and does not anonymize real data.

If the window is already open, use it directly. Otherwise, with the normal Vite site running and the same Free plan, project and unused reservation verified, run once from the checkout in PowerShell.

```powershell
py -3.14 -B evaluation/step19_9_3/pilot.py --verified-free
```

The flag attests to verification. It does not query billing or upgrade anything. The launcher requires exactly seven previous reservations, the same provider scope and frozen inputs, and uses the existing backend environment. The limits apply across restarts. Do not delete the ledger or run competing pilots. This workflow supersedes the old standalone hybrid server instructions.

1. Use a fresh case. Confirm the status reads “Groq synthetic pilot · 1 remaining”. Choose **Insert approved Hinglish example for review**. This only fills the empty editor. Review it against the exact text below.
2. Check consent only for that synthetic text. Press Send once. Do not retry after a rejection. Each call spends the remaining reservation, whether or not evidence passes. If the service returns a fallback, review the reason. No profile should be committed from a rejection.
3. For a correct group only, answer **Haan, sahi hai**. Check son, Class 11, previous Class 10, 78%, annual family income ₹1,80,000, education expenses and missing income certificate. Give West Bengal, 2025–26 and WBBSE only if prompted. Open the report from within the pilot. Confirmation and further guidance run locally. No additional live correction is authorized.
4. Uncheck consent to go local before sending. After exhaustion the control disappears. Close the pilot tab or window to stop its backend and discard the temporary session. The ordinary site continues in local mode. A foreground launcher can also be stopped with Ctrl+C.

```text
Mera beta gyarahvin class mein padhta hai dasvin mein uske athattar pratishat marks aae the mere ghar ki saal bhar ki aamdani ek lakh assi hazar rupaye hai mujhe uski padhai ke liye faainenshiyal help chahiye mere paas income certificate bhi nahi hai kyaa mere bete ke liye koee scholarship hai mujhe aage kyaa karanaa chahiye
```

## Offline checks

From the [offline preflight](../step19-9-2/reproduce.md) use a blank provider key, public service, local intelligence, offline model flags, a disposable database and Vite on 5173. Run the following in an offline shell. The two browser checks use simulated responses and fake media devices.

```powershell
py -3.14 -B evaluation/step19_9_3/controls.py
& $py evaluation/step19_9_2/mock_browser.py
$env:CITIZEN_SERVICE_MODE='competition'
$env:PERSISTENCE_ENABLED='false'
$env:RUN_E5_INTEGRATION='1'
& $py -m pytest -q --tb=short
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```
