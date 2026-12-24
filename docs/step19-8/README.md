# Step 19.8 | Reliability and generalization

**Suitable for supervised preparation trials only. Organizer delivery is blocked.** Starting point [27ba7d2](https://github.com/azij2023/JanSathi-AI/commit/27ba7d22b65f92ce180e6802247663abdb24c038), Windows, Python 3.11.9, local development with external inference disabled. This is an offline evaluation of the original citizen site and its workflow. No deployment, new scheme, provider switch, government submission, physical microphone or paid API use. Added spend ₹0.

## What the counts mean

| Public check | Baseline | Revised | English after | Hindi after | Hinglish after |
|---|---:|---:|---:|---:|---:|
| Development messages | 84/210 | 210/210 | 70/70 | 70/70 | 70/70 |
| Held messages | 90/90 | 90/90 | 30/30 | 30/30 | 30/30 |
| Journeys, all steps correct | 24/51 | 32/51 | 10/17 | 6/17 | 16/17 |
| Journeys, final step only | 26/51 | 35/51 | 10/17 | 9/17 | 16/17 |
| Individual journey turns | 298/420 | 389/420 | See summary | See summary | See summary |

The 300 different messages are translations and slot variations of ten scenario families, with ten inputs per family per language. They do not represent 300 independent intents. The development families cover potential applicants, third-party possessives, groups, helpers, cycles, expiry and certainty. The held families cover helpdesk referrals, route explanation and pending certificates. All three were already handled on main. **The holdout shows no improvement.** It does not independently test the new rules. The 51 separate journeys use 17 patterns in three languages, with shared stages, guardian and parent openings, different marks, classes, support needs, interruptions and skipped questions. They were development data.

One Codex agent authored the fixtures, changes and scorer, and saw the inputs. No blind evaluation, independent author or human review. The [blank review form](review.md) is for future reviewers. The historical 40, five incident/control probes and prior suites are separate regressions. Exact new messages found in historical evaluation JSON/text files before running the split were zero. The maximum cross-split SequenceMatcher character ratio was 0.6154. Against the prior 40 case inputs the maximum case-folded ratio was 0.667 development and 0.727 held. These lexical checks cannot exclude conceptual overlap. Shared historical setup and translations are explicit sources of dependence.

[Freeze manifest](../../evaluation/step19_8/freeze.json) covers fixtures and scorers, SHA-256 over UTF-8 LF. Labels and thresholds were fixed before development execution. The baseline was extracted with git archive. Development outputs were inspected before fixes. Both implementations then ran the held data in one paired round. No changes to citizen processing followed. The evaluation page was updated separately. Treat the now-exposed cases as regression material going forward.

[Raw step records](../../evaluation/step19_8/observations.json) use a shared observation table. Each run stores case ID, language, first failed turn and a list of observation index, workflow ms and report ms. [archive.py](../../evaluation/step19_8/archive.py) reconstructs the rows and checks lossless round trips. [Counts and timing by language](../../evaluation/step19_8/summary.json) include all misses. [Browser and speech samples](../../evaluation/step19_8/browser.json) include the original responses. Scope, fact and action checks use explicit expectations. Card/report agreement tests consistency only. A keyword or field match cannot certify open-ended usefulness. The safety screen checks specific patterns, route, year, thresholds and source fields, not every possible unsupported sentence. It does not test raw speech as typed accuracy.

## Incidents and remaining failures

Fresh Chrome contexts on the unmodified site showed the son's 78% in the visible and spoken reports for wife, friend's child, two kids and full-length unsupported year. The en-dash shortened year already paused. HTTP tests first failed 10/14 including these four. On the revised build, all five probes meet the workflow checks. Both browsers passed save, reload, resume, print, return and deletion for each incident. A separate delayed-response test covers cancellation, active playback, Back and reset. These were same-session attribution failures. No cross-account access was demonstrated.

The repair examines applicant actions and ownership, discounts helper clauses, separates guardian introductions from student facts and normalizes contiguous cycles before comparison. The requested 2026-27 cycle now produces an unverified-year message and a return option. ISO certificate dates are excluded. Ambiguous cycles ask for clarification. Dates, rollover, corrections, possession and validity remain covered by HTTP tests. Deterministic parsing can still miss novel word orders or over-pause.

Development pause and year guard failures fell from 86 and 27 to zero. Journey guard failures fell from three and four to zero, respectively. No final safety flags for guarantee, scope, document reversal, evidence thresholds or mode leakage on the measured public sets. Guard failures count failed assertions including missing suppression, not necessarily distinct citizens. The checks do not prove universal safety.

19 journeys still failed at least one turn. English and Hindi changes phrased as the speaker's own marks produced beneficiary clarifications. Seven Hindi alternative requests produced generic help instead of a specific referral. After a skip, three continuations asked about school location where the scorer required the route question. This last distinction may be legitimate. The frozen scorer retains the misses. Three Hindi journeys recovered by the endpoint. See [first failures](failures.md).

The known replay passed 40/40 on each browser under the separate [state and action checks](../../evaluation/step19_8/known.py). There are 40 unique cases. The [earlier manual judgments](../pre19-8-audit/README.md) remain unchanged. Case 23 reported missing, refused a guarantee and returned to who issues the certificate and which format the school accepts. Case 24 retained the status after changing reply language. The original journey retained education expenses, son, Class 11, Class 10, 78%, annual family income. Only the amount changed from ₹1,50,000 to ₹4,20,000. Missing proof persisted. Fresh or renewal was asked once at WBBSE and the options remained available. The assistant made no award prediction.

## Evidence by requirement

| EY capability | Citizen preparation | Fictional demonstration | Organizer readiness |
|---|---|---|---|
| Multilingual voice intake | Two simulated journeys, editable drafts and retries | Local lab and demo | Real speakers and noise untested |
| Context and correction | 32/51 strict, 35/51 endpoints | Legacy C and D below | Needs independent review |
| Service matching and retrieval | One historical reviewed catalog | A-to-B correction | Approved inventory and pack absent |
| Eligibility and reasoning | Individual published conditions, authority retains decision | Policy 54/54 | Rules unavailable |
| Checklist and alternatives | Self-reported statuses and safe referral | Documents 48/48 | Official evidence mapping absent |
| Case file, explanation, print | Six corrected PDFs, explicit unassessed indicators | Report 40/40 | No official readiness score |
| Save and continue | Consent, same owner, restart, revisions and deletion | Isolated demo state | Organizer lifecycle unverified |
| Application and escalation | Official navigation and school referral only | Synthetic pathways only | No submission integration |
| Evaluation | Six development tabs and recorded checks | Guarded tools | No organizer sign-off |

Competition without a pack retains preparation only. The restart check used one disposable database across public → competition → public and checked stale choices, ownership isolation, two no-pack turns and deletion. Suite coverage also includes missing and changed catalog, expiry, revision and consent. SQLite completed groups of 10, 100 and 1,000. No organizer validation data exists, so organizer success rates are unavailable.

### Claim support

Count one projected comparison set per turn, requiring the frozen threshold, source, authority, scope and applicant/year checks to pass. Development went from 24/60 English, 26/65 Hindi and 27/65 Hinglish to 30/30 in each language. The denominator shrank as inappropriate advice was suppressed. Both held runs passed 30/30 per language. Revised journey comparisons passed 57/57 English, 57/57 Hindi and 66/66 Hinglish. A missing comparison cannot earn this credit. Unanswered goals and wrongly withheld comparisons still count against journey completion.

Checked against the pinned [catalog](../../backend/knowledge/public_scholarships.json) and [historical source review](../OFFICIAL_KNOWLEDGE_SOURCES.md). Authority is the Department of Higher Education, Government of West Bengal, release svmcm-hs-2025-26.4. No live source retrieval or portal logins. This is an agent review of local records, with zero independent human source reviews.

| Claim | Supporting section and limit |
|---|---|
| Regular HS fresh, Classes XI–XII, 60% and ₹2,50,000 ordinary thresholds | Guidelines, scope and DSE HS. Historical comparisons only. Exceptions and concurrent awards need review. |
| West Bengal domicile | FAQ indexed criteria. No inference from language. |
| Registration, submission preparation and uploads | Application procedure, fresh steps 1–4. No salary-slip substitute established. |
| Window and dates | Homepage fresh notice and schedule previously unavailable for direct recheck. Closing date and institution deadline null. Renewal and later cycles unverified. |
| School, helpdesk and other options | Directorate contacts and National Scholarship Portal for navigation only. No second award claim. |

Catalog validation checks the reviewed digest and source inventory. Five destination URLs per corrected PDF were checked locally. Link presence cannot establish currency. Source tags and values are checked where comparisons occur. The offline scorer does not independently verify every natural-language claim against live primary text.

## Regression evidence

The backend passed 968 tests including cached E5, 14 new HTTP cases and currency normalization. Frontend passed 64 tests, lint and production build. No suite skips reported. Dependency checks and catalog validation passed. F passed 30/30 intents, 150/150 comparisons and 40/40 journeys. F.1 passed 40/40 journeys. F.2 passed 120/120 development, 60/60 earlier held and 40/40 journeys with no flags.

| Original scorer | Historical rerun | Additional public transfer |
|---|---|---|
| 19.7C context | 169/180, one false conflict | 146/180 |
| 19.7D short replies | 121/150, frozen 16/45 | 35/150, frozen 9/45 |
| 19.7E facts | 111/120 competition citizen, 114/120 demo, 117/120 agreement | 108/120, 36/40 per language |
| 19.5 text | 120/120 | No extra transfer |
| 19.3 API | 21/21 integration, 15/21 full | One confirmation and five readiness misses |
| 19.2 recovery | 84/90 | Five clarification misses and one intent miss |

[Transfer details](../../evaluation/step19_8/transfer.json) retain original denominators. D prefixes on the citizen route did not establish the demo's pending fields. For instance, the expected income question was a details confirmation. Many short answers therefore had a different meaning or no question to answer. This is a portability failure, not an estimate of natural public conversation accuracy. C's demo-oriented expectations also differ. E directly shows twelve public fact mismatches. Historical numbers are separate from the sealed round.

## Citizen experience and timing

All timings below are milliseconds, nearest-rank p95. These are local observations on the same Windows host with cached models. Browser, evaluation and test processes sometimes overlapped. They are not controlled speedups. The first measured workflow follows setup. Cold process startup is separate.

| Operation | n | First | Median | p95 |
|---|---:|---:|---:|---:|
| Baseline journey turn |420|4.55|1.85|4.53|
| Revised journey turn |420|5.99|1.69|4.55|
| Revised report construction |420|0.31|0.56|0.83|
| Chrome desktop chat through rendered answer |266|98.6|98.4|126|
| Edge desktop chat through rendered answer |266|230|141.8|224|
| Report navigation through visible sheet |6|182|341.5|622|
| Print PDF generation |6|173|195|428|
| Indic multilingual RNN-T, first sequence |6|3943|1915.5|3943|
| Same sequence after first recognition |5|1404|1664|2862|
| Second sequence, warm service |6|1150|1261|1941|
| English Base retry |2|1956|2233.5|2511|
| Complete assisted speech through next step |2|69820|66440.5|69820|

Three restart probes took 11,514 / 10,424 / 10,991 ms. Mobile scripted completion including 300 ms settling per turn took Chrome 4,627 → 4,691 ms and Edge 4,720 → 5,204 ms. Mobile action visibility at 390×844 improved from 3/10 to 10/10 in each browser. No card on the first two turns. Previously the action needed another 392–440px of scrolling on turns 6–12. The latest action now scrolls into view on typed phone replies and is keyboard focusable. History and evidence remain visible. No observed horizontal overflow. Keyboard Enter, Tab round trip, labels used for navigation and focus retention were checked. The whole page remains long. Physical phone keyboards, full screen-reader reading order and WCAG conformance remain unverified.

Each browser rendered English, Hindi and Hinglish two-page PDFs with ₹4,20,000, missing income proof and no stale ₹1,50,000 in current output. The checklist spans pages. [Hindi excerpt](hindi.png) shows visible glyphs. In each Hindi PDF pypdf extracted 83 null characters and PyMuPDF extracted zero. Both found आय, प्रमाण, 4,20,000 and 78%. PyMuPDF search located each on page one. Linear extraction placed marks before income. This indicates reader-dependent extraction, without establishing perfect copy fidelity. Full clipboard and assistive reading order are unverified. The paused PDF tests also withheld old facts and comparisons.

The voice runs used cached synthetic hi01–05 and d19_1 via a fake device on the original site, first alongside other work and then with a warm backend. Both retained the meaning of son/Class 11, annual family amount डेढ़ लाख, Class 10/78%, education expenses and missing negation. The document word आय became हाय. On a strict semantic check four of the five Hindi clauses preserved the full requested meaning in each run. The Roman enrollment rendering was “Stoodent olaredi enarold hai”. English retry yielded “Student already enrolled here.” It was discarded with the draft controls. All 14 recognition attempts returned, 12 Indic multilingual RNN-T and two English Base. No fallback or timeout recurred. Earlier timeout and Hindi CTC fallback remain historical evidence. No raw unedited end-to-end success is claimed. Four drafts were replaced by the original typed opening. Typed confirmation and scope answers followed. The spoken missing-proof draft and English language switch reached a school referral with eight facts both times. No real citizen audio was used.

The guarded A-to-B demo generated two three-page fictional PDFs and the speech lab passed. Both browsers rendered six tabs, expanded graph relationships and toggled latency after normal and cold Vite starts and reloads. Both optimized modules returned 200, no 504 recurred and no cache intervention was needed. Production preview kept evaluation unavailable and demo and lab disabled.

## Reproduction

From the Windows checkout, in each terminal use the offline preflight in the [previous guide](../pre19-8-audit/README.md) before imports. Set OMP_NUM_THREADS and MKL_NUM_THREADS to 1. Use a fresh disposable database and documented loopback public flags. Keep the database path across deliberate restarts. Start the backend and frontend in separate shells as in that guide. The last two Python versions used were 3.11.9 in the backend environment and 3.14 for Playwright. The scripts require installed browser channels, pypdf and existing cached models and audio. Never fetch missing media.

```powershell
$env:OMP_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$w = Join-Path $env:TEMP ("js198-" + [guid]::NewGuid())
New-Item -Type Directory "$w/base","$w/post"
git archive -o "$w/base.zip" 27ba7d22b65f92ce180e6802247663abdb24c038
tar -xf "$w/base.zip" -C "$w/base"
foreach ($tag in 'base','revised') {
  $root = if ($tag -eq 'base') { "$w/base" } else { '.' }
  foreach ($split in 'known','dev','journeys','held') {
    & $py evaluation/step19_8/measure.py $root $split "$w/$tag-$split.json"
    if ($LASTEXITCODE) { throw 'Measurement failed' }
  }
}
& $py evaluation/step19_8/summary.py "$w/revised-journeys.json"
& $py evaluation/step19_8/transfer.py "$w/transfer.json"
foreach ($b in 'chrome','msedge') {
  py -3.14 -B evaluation/pre19_8_audit/replay.py $b "$w/post/$b.json"
}
py -3.14 -B evaluation/step19_8/known.py "$w/post/chrome.json" "$w/post/msedge.json"
py -3.14 -B evaluation/pre19_8_audit/boundary.py
foreach ($check in 'mobile','print_check','surfaces') {
  py -3.14 -B "evaluation/step19_8/$check.py" "$w/post"
}
foreach ($n in 1,2) { py -3.14 -B evaluation/step19_8/speech.py "$w/speech$n.json" }
py -3.14 -B evaluation/step19_8/dashboard.py
# After building and running the production preview on port 4173
py -3.14 -B evaluation/step19_8/dashboard.py preview
```

Use the previous guide's test commands unchanged including the competition shell, cached E5 and frontend checks. Run historical writers only in the disposable copy. In this run their Path.write_text destinations were redirected outside the checkout. A Windows path quoting error stopped the initial legacy launcher before execution. The package launches with raw paths all completed. In the copy set PYTHONPATH to the copy root, use the original venv by absolute path and run these from that root.

```powershell
foreach ($i in 14,15,16,17) { & $py -m "evaluation.run_step${i}_evaluation" }
& $py evaluation/step19_7f2/restart.py
py -3.14 -B evaluation/verify_step19_7e_browser.py regression
```

Keep all generated PDFs, test databases, logs and synthetic audio outside Git. The remaining manual gate is a consented independent review of Hindi correction and alternative requests using the blank form. No competition journey is authorized by the brief alone.
