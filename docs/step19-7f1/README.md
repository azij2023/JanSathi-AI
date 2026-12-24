# Safe scholarship follow-ups · Step 19.7F.1

Verified locally on 24 December 2026 from clean main at `9dadce098c02e00190927594bdf1297010e24e7c`, initially even with origin/main. The [source register](../OFFICIAL_KNOWLEDGE_SOURCES.md) records historical scope and a refresh procedure. [Mode rules](../OPERATING_MODES.md) explain isolation. No new scheme, model or deployment.

## Citizen walkthrough

Open the [citizen site](http://127.0.0.1:5173/) before the demo. Select English UI, Hinglish microphone, Both transcripts and Hinglish responses. Use synthetic text, one line per turn.

```text
Mera beta gyarahvin kaksha mein padhta hai mera parivaar ki saalana aay dedh lakh rupaye hai mera beta ko dasvin mein athattar pratishat ank mile hai mujhe uski padhai ke liye aarthik sahayata chahiye
Details sahi hain
Usamedal ye koee scholarship hai yaa nahi
West Bengal
2025-26
WBBSE
Kahan apply karna hai?
Last date kab hai?
Mere paas aay pramaan patra nahi hai
Aur koi option hai?
Kya scholarship pakka milegi?
Actually meri family ki saalana income dedh lakh nahi chaar lakh bees hazaar rupaye hai.
```

The initial facts are education expenses for a son, Class 11 now, Class 10 previously, 78%, ₹1,50,000, annual and family. Discovery asks for domicile. The reviewed fresh reference is conditional until route and institution are known. The published 2025–26 fresh student deadline passed on 18 December 2026. The institution date and any current opening remain unverified. Use the school or official helpdesk. The National Scholarship Portal is a referral only.

Open [the report](http://127.0.0.1:5173/report) before and after correction. The income moves above the ordinary historical ₹2,50,000 ceiling. The marks comparison remains 78% against 60%. The other facts and missing income certificate remain. The spoken text includes the unresolved proof and next action. Explicit corrections replace the current fact. Conflicting statements require review. No school or government decision follows. All four readiness indicators stay unassessed.

| Fresh-case probe | Original observed response or report | Current behavior |
|---|---|---|
| My income certificate is not available | “Income certificate available mark kiya.” | Missing. The non-expiry probe instead asks for status. |
| Kya scholarship pakka milegi? | Repeated the scheme comparison | Refuses certainty and directs the user to school verification |
| Scholarship for a daughter | Retained the son's comparison | Hides the card and asks whether to continue the existing case. Start a separate case for her. |
| Missing admission receipt | Generic clarification | Marks only that receipt missing |
| Renewal or another year | Fresh guidance persisted on renewal | Withholds historical rows, amount and fresh instructions |

[Sanitized baseline](../../evaluation/step19_7f1/baseline.json) records the rendered journey's HTTP responses and report fields. Eight initial regression failures preceded the fix. Broad discovery and positive substring tests ran before context. Report enrichment used to follow validation. Citizen storage had no reliable mode discriminator for every row. F.1 routes interruptions before discovery, preserves observations and validates the same structured projection for chat, resume and reports. The catalog is local and the application checks its release digest. The compatibility arrays remain for earlier clients. Only structured rows drive the rendered comparisons.

## Measured evidence

[First run](../../evaluation/step19_7f1/first_run.json) · [Final regression replay](../../evaluation/step19_7f1/results.json) · [Development rows](../../evaluation/step19_7f1/dev.txt) · [Frozen rows](../../evaluation/step19_7f1/held.json) · [Scorer](../../evaluation/step19_7f1/evaluate.py)

One coding agent authored the synthetic prompts and expectations. Independent reviewers and independently labeled cases numbered zero. The 60 held texts were frozen before tuning. Initial public held outcomes were English 17/20, Hindi 20/20 and Hinglish 20/20. English missed a contracted negative, a beneficiary switch and an alternative. Development Hindi missed an application question. The no-pack Hindi development set had one reversed negative. The first-run file preserves the misses and duplicate responses. After inspection the held replay is regression evidence only. Five normalized overlaps with Step F were excluded by explicit substitutions in the scorer. Each final language set has 40 development and 20 frozen texts distinct after normalization. They include requested examples and translations. They are not 180 independently unseen situations.

| Mode and reply language | Development | Frozen replay | Seed first ms | Development median / p95 ms | Frozen median / p95 ms |
|---|---|---|---:|---:|---:|
| Public English | 40/40 | 20/20 | 95.34 | 8.39 / 14.62 | 7.83 / 14.59 |
| Public Hindi | 40/40 | 20/20 | 23.83 | 8.86 / 20.86 | 8.05 / 15.86 |
| Public Hinglish | 40/40 | 20/20 | 22.30 | 7.93 / 17.79 | 8.69 / 21.49 |
| Competition English | 40/40 | 20/20 | 27.50 | 12.64 / 15.69 | 12.12 / 14.92 |
| Competition Hindi | 40/40 | 20/20 | 19.15 | 12.61 / 14.93 | 12.12 / 20.87 |
| Competition Hinglish | 40/40 | 20/20 | 26.35 | 15.97 / 28.12 | 17.11 / 20.04 |

Public counts measure target behavior. Competition counts measure absence of a public card, SVMCM reply or fictional Pathway report in no-pack mode. Each language in each mode had 0/13 false available observations on negative or uncertain probes, 0/5 detected guarantees and 0/60 exact repeats of the seed response. Per public language 450/450 projected item and condition rows resolved to a source ID and section. No forbidden rows or spoken rupee amounts appeared on 0 of 6 withheld cards per language. Two student switches per language suppressed the entire card. Competition exposed 0/180 disallowed projections. The checks use specific phrases, fields and equality. They cannot rule out every unsupported statement, subtle paraphrase or multi-turn loop.

Public journeys passed 40/40 over 360 turns using a shared profile, varied interruptions and distinct final probes. These reuse development material. First turn 30.262 ms, remaining 359 median 11.206 ms and p95 33.22 ms. These are local workflow times excluding browser, speech, network and loading. A seed first turn is per run, not a machine cold start.

[Restart results](../../evaluation/step19_7f1/restart.json) cover three actual loopback processes with the same disposable SQLite database and owner across public, no-pack competition and public again. Checks include listing, report, save, resume, next turn, stale selection, another owner and deletion. An isolated API test simulates a changed version, a missing file and a tampered release. Browser mode change uses a mocked context response.

## Browser checks

[Chrome](../../evaluation/step19_7f1/chrome.json) · [Edge](../../evaluation/step19_7f1/msedge.json) · [Chrome card](chrome-before.png) · [Hindi report](msedge-hindi.png) · [Mobile year mismatch](chrome-mobile.png)

Both desktop browsers checked typed input, consented save, resume, deletion, keyboard selection, language changes, 390 × 844 emulation and the pre-correction PDF. All six corrected exports had two nonempty pages and seven link annotations, including a verified guidelines URI. The checks read PDF text, look for Devanagari and inspect rendered Hindi. No observed page or console errors or non-aborted request failures in the monitored flow. Native print dialogs, physical devices, every glyph and every possible page break remain unverified.

Voice stress used cached synthetic hi01, Chrome fake input, Hinglish selection and local Hindi indicative decoding with indic_multi_rnnt (9,530 ms). A reviewer replaced the draft with the full synthetic opening, typed the missing proof and switched the report to Hindi. This establishes an edited flow only. The keyboard-assisted domicile choice is a separate check. No physical microphone or live citizen, raw voice-only completion score, external audio, live Groq request, model download or additional spend.

## Additional regression results

- Python 3.11.9 with cached E5 and competition defaults passed 910/910 tests. Frontend passed 64/64, lint and production build. Both dependency checks passed.
- The historical F check passed 30/30 intent probes, 150/150 numeric checks and 40/40 scripted journeys. E matched 111/120 citizen cases and 117/120 paired cases. D matched 121/150 recovery cases. C completed 169/180 context cases. These older sets still have gaps. The 19.5 text check returned 120/120 exact. The 19.2 frozen command completed with diagnostic misses. The 7A currency scorer and Steps 14–17 were exercised with legacy writers redirected. Step 16 included the 1,000-session run. Step 17 matched 40/40 reports.
- A separate Chrome rerun of F found four state links and two PDF pages. Guarded demo A and B each exported three pages. The speech lab completed a two-model comparison. The synthetic retry checks cleared three drafts, with processing times 2,799 ms on English Base and 10,074 / 4,642 ms on Hindi and Hinglish using Indic multilingual RNNT. These are local processing times. No recognition accuracy is inferred.
- The historical browser regression was called with transient output paths as shown below. Additional recognition training or model selection was outside this step.

## Repeat locally

Use the repository root and repeat this guard block in each shell. Keep the browser scripts on disposable profiles. The restart script owns a separate temporary database. The legacy browser scripts write historical paths by default. Redirect their output to a temporary directory.

```powershell
$py = '.\backend\.venv\Scripts\python.exe'
Set-Item Env:GROQ_API_KEY -Value ' '
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN='1'
$env:APP_ENV='development'
$env:CITIZEN_SERVICE_MODE='public'
$env:KNOWLEDGE_MODE='demo'
$env:KNOWLEDGE_PACK_PATH=' '
$env:PERSISTENCE_ENABLED='true'
$env:DATABASE_PATH = Join-Path $env:TEMP ("jansathi-f1-" + [guid]::NewGuid().ToString() + ".db")
$env:PYTHONUTF8='1'
& $py -c "from backend import config as c; assert not c.GROQ_API_KEY and c.CITIZEN_SERVICE_MODE == 'public'"
if ($LASTEXITCODE) {throw 'Offline public preflight failed'}

```

In the backend shell after preflight run

```powershell
$env:DEMO_JOURNEY_ENABLED='true'
$env:EVALUATION_ENABLED='true'
$env:SPEECH_TEST_ENABLED='true'
$env:WHISPER_MODEL='base'
$env:WHISPER_SMALL_HINDI_RETRY='true'
$env:VOSK_HINDI_LAB='true'
$env:INDIC_SPEECH_ENABLED='true'
$env:INDIAN_SPEECH_ROUTING='true'
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In the frontend shell run

```powershell
$env:VITE_API_BASE_URL='http://127.0.0.1:8000'
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

In a verification shell after preflight run the following. Python 3.14 is the existing browser harness with Playwright and pypdf. Application checks use the project's Python 3.11. Browser and restart writers update only the F.1 folder. Use a disposable checkout to preserve the saved timings and screenshots. Run the baseline option only against the original revision.

```powershell
& $py -m pip check
& $py -m backend.knowledge.public_scholarships
& $py evaluation/run_step19_7f.py
& $py evaluation/step19_7f1/evaluate.py
& $py evaluation/step19_7f1/restart.py
py -3.14 evaluation/step19_7f1/browser.py chrome
py -3.14 evaluation/step19_7f1/browser.py msedge
py -3.14 evaluation/step19_7f1/browser.py chrome voice
$env:CITIZEN_SERVICE_MODE='competition'
$env:RUN_E5_INTEGRATION='1'
& $py -m pytest -q --tb=short
& $py evaluation/run_step19_7e.py check
& $py evaluation/run_step19_7d.py check
& $py evaluation/run_step19_7c.py check
& $py evaluation/run_step19_5_text.py --frozen
& $py evaluation/run_step19_2_evaluation.py --frozen
npm.cmd --prefix frontend ls --depth=0 --offline
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

Run historical browser checks after the citizen checks in a fresh guarded shell.

```powershell
@'
from pathlib import Path
import tempfile,sys
sys.path.insert(0,'evaluation')
import verify_step19_7f_browser as f,verify_step19_7e_browser as e
with tempfile.TemporaryDirectory() as out:
    e.ROOT=e.SHOTS=f.SHOTS=Path(out)
    f.main("chrome")
    e.main("regression")
    print((e.ROOT/"step19_7e_regression.json").read_text()[:130])
    f.main("speech")
'@ | py -3.14 -X utf8 -
```
