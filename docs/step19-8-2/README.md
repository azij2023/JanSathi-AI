# Step 19.8.2 · Hypothetical scores and interrupted corrections

**Supervised testing.** Started from public main `53bf30f4272ba6d90c369e360821e68d30b9d74b`. [Reproduction](reproduce.md) · [Failure ledger](ledger.md) · [Frozen cases](../../evaluation/step19_8_2/cases.json) · [Paired observations](../../evaluation/step19_8_2/results.json) · [Blank independent review](review.md).

## Why the record changed

The public workflow normalizes punctuation and apostrophes before evaluating applicant changes, academic years and authority boundaries. A percentage tagged as an achieved result can still occur inside a hypothetical. Previously the correction handler treated an explicit child reference with such a number as sufficient evidence. A question mark changed the outcome but still opened a correction. In a pending correction even a mention of the daughter in an unrelated sentence could commit a proposed value before document handling ran. A broad “those are my” rule also captured possessives, and cancellation used a fixed set of phrases.

The revised handler checks the meaning of the surrounding sentence and percentage category before a number can reach the commit or general fact merge. Non-assertions preserve the recorded result. During a pending proposal they return to clarification. A short ownership answer must account for the whole normalized reply. Possessive answers distinguish the child's marks from the parent's. Polite cancellation is anchored so a negated instruction cannot cancel by substring. Exam and single-value checks still precede the centralized commit. A changed question invalidates the old selection through existing turn and revision checks.

For a document interruption the workflow uses the existing document observation rules, including conflicts and expiry. It now recognizes “has no”, acknowledges the document outcome and returns to the ownership question. The serialized proposal stays separate from committed facts. Existing report, spoken summary and print suppression remain active until resolution. There is no new frontend parser, model or catalog.

## What the parent sees

All English incident branches start from J-en-1 with a daughter in Class 12 and a 64% Class 10 result.

|Input or sequence|Baseline|Revised|
|---|---|---|
|“If my daughter scored 55 percent would she qualify”|55%, below the historical 60% rule|64% retained. “I kept the recorded result. Please state an actual exam result to change it.”|
|Same question with a question mark|64%, unnecessary pending correction|64%, route still open|
|“My daughter might have scored 55 percent” / “My daughter needs 81 percent to qualify”|55% / 81% written|64% retained in both|
|“Actually my marks were 81 percent” then “My daughter has no income certificate”|81% written, observation absent|“Family income certificate · missing. Is 81% your daughter’s Class 10 result or someone else’s?” The stored result stays 64%|
|Same opening then “My daughter needs help”|81% written|Ownership still pending, no comparison|
|“Those are my daughter's marks” with straight or curly apostrophe|Separate-person prompt|81% once for this daughter. The parent’s own marks still lead to a separate case|
|“cancel please”|Proposal still open|64%, route restored|

The current-applicant button and “I meant my daughter” each confirmed the proposed 81%. A real 53% correction crossed below the historical threshold. A separate case changed 64 → 51 → 73, crossing it in both directions. The Class 10 exam and Class 12 enrollment stayed distinct.

## Same-author paired audit

The 40-case matrix and browser runner were frozen before application edits. Scored turns exclude the five setup messages in each case. Each final turn was checked separately from complete success. The reviewer count is **zero**. The inputs are exposed regression tests with shared openings. They do not estimate population accuracy.

|Language|Complete before → after|Endpoint before → after|Scored turns before → after|
|---|---:|---:|---:|
|English|12 → 26 /26|12 → 26 /26|29 → 43 /43|
|Hindi|2 → 7 /7|2 → 7 /7|6 → 11 /11|
|Hinglish|2 → 7 /7|2 → 7 /7|6 → 11 /11|
|All|16 → 40 /40|16 → 40 /40|41 → 65 /65|

Nine baseline branches wrote an unintended number. The revised matrix observed zero such writes, zero lost missing-certificate changes in the two applicable branches and zero unconfirmed projections. It checks the raw result, preservation of unchanged fields, confirmation and provenance, change count, document status, pending field, HTTP card, case file and speech. The pending incorrect-exam and multiple-value branches require another single value. Unresolved values do not count as completed edits.

## Earlier frozen evaluations

|Language|Complete and endpoint on both revisions|Individual turns on both|
|---|---:|---:|
|English|10/17|127/140|
|Hindi|10/17|127/140|
|Hinglish|16/17|139/140|
|All|36/51|393/420|

The same 27 individual mismatches remained, including all 24 ownership-dependent turns and three deferred-route disagreements. Development was 210/210, previous holdout 90/90 and incident controls 5/5. The 19.8.1 scorer retained 18/18 development and 6/6 challenge conversations, 177/177 turns. Earlier evidence and dashboard labels are unchanged.

## Browser and restart checks

The original 12-turn conversation in both browsers retained all eight facts, corrected annual family income ₹4,20,000, the missing income certificate, a single natural route prompt and a referral to the school scholarship office. Chrome and Edge each passed 40/40 known replays, 4/4 wife, friend's child, two-child and full-year controls, and 10/10 applicable mobile next-action checks. The final mobile keyboard checks passed with no horizontal overflow. The first revised live runner timed out after 30 seconds waiting for a Chrome chat response. A fresh run with unchanged timeouts completed all 14 incident branches per browser, starting every branch by checking the case file. Both browsers agreed with the HTTP observations.

The original and extended restart suites used consented synthetic cases. The latter read the disposable SQLite rows after a real backend restart. The committed score was 64, the proposed score 81, exam Class 10, enrollment Class 12 and certificate missing. Report, print and speech withheld the comparison. Keyboard confirmation showed 81 once and kept the document change. Both browsers checked custom-answer focus, cancellation, separate-person handling, stale selections, old revisions, owner isolation, deletion and expiry. The separate public → competition → public restart check also passed.

## Historical checks

The catalog validator, pip check, frontend dependency listing, lint and production build passed. All 64 frontend tests passed. Legacy policy was 54/54, document evaluation 48/48, report evaluation 40/40. SQLite batches completed for 10, 100 and 1,000 synthetic sessions. Frozen text scored 120/120. Historical context was 84/90, with API integration 21/21 and strict scoring 15/21. Competition C scored 169/180 and D scored 121/150 including 16/45 frozen. E recorded citizen 111/120 and guarded demo 114/120. F recorded 30/30 intents, 150/150 cases and 40/40 journeys. F.1 recorded 40/40 journeys and F.2 recorded 120/120 development, 60/60 prior holdout and 40/40 journeys.

The public catalog remains svmcm-hs-2025-26.4 for 2025–26. Student closing date remains null, with availability and institutional dates unverified. No observed wrong-person or unsupported-cycle comparisons, false guarantees or document reversals in the targeted cases. No organizer-approved service pack was present. Competition fails closed and the EY brief is separate. Fictional pathways stay in the guarded demo. No external inference, new downloads, real applications, physical microphone use or added cost.

## Print and timing

Visible reports and six corrected PDFs in Chrome and Edge covered English, Hindi and Hinglish. Both readers found ₹4,20,000 and 78% in all six and excluded the earlier ₹1,50,000. Each had five approved links. Four pause-control PDFs withheld the comparisons. Both readers found आय and प्रमाण. Hindi PDFs retained a reader-specific defect with 83 null characters per file in pypdf and zero in PyMuPDF.

All timings are milliseconds. On the 420 frozen turns baseline workflow median/p95 was 1.73/4.61 and revised was 11.33/34.10. Report building was 0.52/0.87 and 3.31/12.13 respectively. Parallel regression work differed between measurements, so the slowdown needs an isolated performance run before attributing a cause. Original desktop turn ranges were 44.9–145.8 for Chrome and 87.8–262.4 for Edge. Mobile script totals were 6433 and 6704. Print times in the same language order were 370, 450, 320 for Chrome and 311, 501, 362 for Edge.

The paired frozen runs remained stable through the ownership changes. The last small refinement acknowledged only document observations actually recorded when several were mentioned. The 40-case HTTP results were identical before and after this refinement. The historical replays and print samples cover the preceding build. The final restart probe also exercises the certificate interruption.

Public transfer was C 146/180, D 35/150 and E 108/120. The historical short-answer prefixes still ask incompatible questions in public mode. No demo knowledge was introduced. The dashboard retains the existing 19.8 label.

## Final suite and synthetic speech

All 1,000 backend tests passed, including cached E5 and 19 new tests. Neither suite had failures or skips. Both browsers passed development dashboard interactions and production frontend route restrictions. Chrome passed the guarded A-to-B income correction and speech lab.

Two assisted Chrome journeys reached eight facts. Each used four synthetic opening clips combined manually into one typed opening, typed follow-ups, an English Base retry and a discard button. Neither establishes voice-only completion. The provider recorded no fallback or timeout across 14 attempts.

|Run and timing in milliseconds|hi01|hi02|hi03|hi04|Enrollment|English retry|hi05|
|---|---:|---:|---:|---:|---:|---:|---:|
|1 provider|6832|3024|3080|3195|2745|3706|1033|
|1 capture|22901|14383|14930|16443|13296|4885|9202|
|2 provider|945|911|1026|911|968|853|1031|
|2 capture|7461|7599|9300|7855|6904|1267|7540|

Run 1 took 97643 ms end to end. Missing proof in the spoken report was False. Enrollment rendered “Stoodent olaredi enarold hai”. The English retry gave “Student already enrolled here.”. The income-certificate clip returned “मेरे पास हाई प्रमाण पत्र नहीं है” and rendered “Mere paas haaee pramaan patra nahi hai”.

Run 2 took 48797 ms end to end. Missing proof in the spoken report was True. Enrollment rendered “Stoodent olaredi enarold hai”. The English retry gave “Student already enrolled here.”. The income-certificate clip returned “मेरे पास हाय प्रमाण पत्र नहीं है” and rendered “Mere paas haay pramaan patra nahi hai”.

Only 1/2 assisted journeys ended with the missing-proof referral. The second recognized “haay” and reached the referral. The first run misheard the income term as “haaee”. The frozen helper sent that draft, because it contained both “pramaan” and “nahi”. The report lacked the missing-proof status even though the runner exited successfully. A separate Chrome replay of this draft elicited “Kaunsa certificate?” and status unknown. Manually clarifying “Mere paas aay pramaan patra nahi hai” changed the status to missing, restored the school-office referral and updated the spoken report. This recovery is outside the two scored journeys. It is separate from the interruption regression where the citizen explicitly identified the income certificate. These are synthetic simulated-device observations. Recognition on real microphones, independent comprehension and uncommon phrasing remain unverified. The rules can ask for clarification on mixed or unfamiliar statements and do not support general multi-person record merging. There is no verified current application window, guarantee or document authenticity decision.

Next supervised check — ask a Hindi-speaking parent to try the [blank tasks](review.md) in their own words, including a punctuation-free hypothetical and a document interruption. Check which score and document status they believe were saved.
