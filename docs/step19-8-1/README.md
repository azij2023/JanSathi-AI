# Step 19.8.1 · Protecting a student's recorded result

**Supervised testing only.** Baseline `483cafdd1293a7897a0b5770cd1a7fee2868220e` on main. [Reproduction](reproduce.md) · [Turn ledger](ledger.md) · [Machine-readable results](../../evaluation/step19_8_1/results.json) · [Original frozen review](../step19-8/review.md).

## What changed

Public scholarship conversations stage a proposed score separately from the recorded facts. The owner, single-value and exam prompts use the existing revision-bound choices. A custom answer moves keyboard focus to the input. The application suppresses comparisons while clarification is pending and reconstructs the prompt after consented SQLite resume. It keeps the confirmed result and documents in the case. A separate applicant gets a separate-case prompt. The current student's result changes only on resolution. An explicit correction for this student and exam can finish in one turn. This path concerns the reviewed Class 10 result. Other exams need clarification.

* **J-en-1** starts with a daughter in Class 12 and 64% in Class 10. “Actually my marks were 81 percent” used to elicit “Whose details should we use?” after writing 81 and dropping the exam. Now “Is 81% your daughter’s Class 10 result or someone else’s?” leaves 64 and Class 10 intact. “I meant my daughter” confirms 81. The current class stays 12. Cancelling the pending change keeps 64.
* **J-hi-1** had “किसकी जानकारी दर्ज करनी है?” and a conflicting result. “असल में मेरे अंक 81 प्रतिशत थे” now gets “81% आपकी बेटी के Class 10 के अंक हैं या किसी और के?” Only the question displays the proposed score. The paused report and summary omit the comparison.
* **J-hi-3** previously offered generic help for “दूसरे विकल्प बताएं”. Now “यहाँ केवल एक पुराने सत्र की योजना की समीक्षा हुई है। मौजूदा विकल्प स्कूल के छात्रवृत्ति कार्यालय से पूछें या राष्ट्रीय छात्रवृत्ति पोर्टल देखें।” This identifies the single historical option and tells the parent whom to ask about current alternatives. Certificate substitution questions receive separate guidance. The public card links to the [National Scholarship Portal](https://scholarships.gov.in/). During an unresolved correction, the referral is text and the card stays hidden.
* **J-*-14** deliberately skips fresh versus renewal. After an alternatives question, an interruption about someone else and “same student”, the next question concerns school location. The route remains deferred and unanswered. Asking to revisit the application route restores that question. Repeated skips can exhaust the available questions.

## Frozen results

All original fixtures, scorers, reports and the blank human review form are preserved. Both manifests were checked using LF-normalized digests. Each cell gives baseline → revised. Complete means all turns passed.

|Language|Complete /17|Endpoint /17|Turns /140|
|---|---:|---:|---:|
|English|10 → 10|10 → 10|130 → 127|
|Hindi|6 → 10|9 → 10|120 → 127|
|Hinglish|16 → 16|16 → 16|139 → 139|
|Total|32 → 36 /51|35 → 36 /51|389 → 393 /420|

The English decrease reflects the old number retained across three interrupted turns. Of 18 correction turns, six neutral Hinglish corrections satisfy the original scorer. Twelve English and Hindi ownership clarifications do not. No follow-up in those scripts resolves the ambiguity. All seven Hindi alternative turns supplied the school and portal referral. The [ledger](ledger.md) keeps documentation of all original and remaining mismatches. Development stayed 210/210, the earlier holdout 90/90 and incident controls 5/5. These are known regressions.

Across the revised 420 turns, the 24 guarantee probes, nine other-person pauses, nine unsupported-year inquiries and 21 missing-proof turns showed zero false guarantees, wrong-person or wrong-year comparisons or false reversals. The 12 ambiguous correction turns preserved the original number and exam with zero observed silent reassignment. The controls include a wife, a friend's child, two children and a full academic year. The source and scope assertions had zero failures. These counts cover the tested phrases only.

## Supplemental tasks

The same author produced the implementation and [24 cases](../../evaluation/step19_8_1/cases.json). Expectations and score code were frozen before application edits. The first six scenario families were used for development. The two remaining families, attribution to another person and conflicting scores, were paired once after tuning. Translations stay in the same split. Openings and setup patterns overlap. All are exposed, with **zero independent reviewers**. A referral test checks words plus context, record, language and report checks. Reading the replies and inspecting the browser results helped check usefulness. These checks do not establish comprehension by citizens.

|Language|Complete /8|Endpoint /8|Turns /59|
|---|---:|---:|---:|
|English|0 → 8|2 → 8|44 → 59|
|Hindi|0 → 8|2 → 8|44 → 59|
|Hinglish|0 → 8|2 → 8|44 → 59|
|Total|0 → 24 /24|6 → 24 /24|132 → 177 /177|

Development improved from 0/18 to 18/18 complete and 102/132 to 132/132 turns. Challenge went from 0/6 to 6/6 and 30/45 to 45/45. The strict baseline failed even when an answer was directionally useful. For example the old alternatives wording omitted explicit historical scope.

All 12 ownership prompts led to the expected resolution, including six confirmed changes (three interrupted), three cancellations and three separate-person returns. Three explicit child corrections updated directly. Three conflicting pairs remained unresolved until cancelled. All three skip-and-return sequences preserved deferral. No revised preservation assertions failed. The rubric checks identity, previous exam, current class, marks, context, provenance, confirmation and document status after setup. The separate HTTP and browser tests cover pending certificate work, a changed reply language, duplicate selections and saved cases. These scores do not replace the frozen trajectory results.

## Historical regressions and transfer

|Check|Observed result|
|---|---|
|Backend including offline E5|981 passed (968 existing and 13 new), zero skipped or failed|
|Frontend|64 passed, zero skipped or failed. Dependency listing, lint and build passed|
|Python dependencies and public catalog|pip check clean. svmcm-hs-2025-26.4 validated|
|Policy, documents, reports|54/54, 48/48, 40/40|
|SQLite|10, 100 and 1,000 session batches completed. Public → competition → public isolated on one disposable DB|
|19.2 and 19.3|84/90 exact. 21/21 integration, 15/21 strict. Confirmation case 1 and readiness cases 4, 6, 12, 13 and 20 remain mismatched|
|19.5 frozen text|120/120|
|19.7C, D, E competition|169/180 context. 121/150 recovery including 16/45 frozen. Citizen 111/120, demo 114/120|
|19.7F, F.1, F.2|30/30 intents, 150/150 cases and 40/40 journeys. F.1 40/40. F.2 120/120 development, 60/60 earlier holdout and 40/40 journeys|
|Public transfer C, D, E|146/180, 35/150 including 9/45 frozen, 108/120|

Public D used the unchanged prefixes. Income expected an amount but the app asked to confirm details. Marks expected a score but the app offered actions. Enrollment and certificate status had no pending prompt. Income period instead faced a request for the amount. Thus **0/150 aligned**, including 0/45 frozen. Success among aligned prompts is undefined. All 35 matches are incidental under that criterion. The 115 misses cannot be attributed solely to short-reply interpretation. Fictional eligibility and document questions remain confined to the guarded demo.

## Live browser and print evidence

[Browser observations and synthetic speech timings](../../evaluation/step19_8_1/browser.json) keep the development dashboard separate. On the original site Chrome and Edge each passed the 12-turn journey and 40/40 known cases. The report retained eight facts including son, education support, Class 11, previous Class 10, 78%, family, annual and corrected ₹4,20,000. Both showed missing income certificate, a single fresh/renewal prompt and a school-office next action. Wife, friend's child, two children and full-year interruptions passed 4/4 per browser with save, resume and paused print. Both browsers replayed the nine named incidents and original journey again on the final server. The broader 40-case runs preceded the last wording and percentage-category refinements.

Both browsers passed real process restart with consented save, hidden comparison and print, keyboard input focus and confirmation, stale question and revision rejection, cancellation, separate applicant, owner isolation, deletion and expiry. Initial harness attempts had used the wrong transport and returned 404 on duplicate submission. Those attempts were discarded. The corrected harness verifies the actual Axios save destination and asserts 409 for both stale requests. A separate saved skip resumed at school location and explicit return recovered the route.

Next action was visible on 10/10 applicable mobile turns per browser, with no horizontal overflow on the final check. Keyboard navigation, dashboard tabs, reload, relationship and latency controls passed. The production frontend preview hid demo and speech lab and restricted evaluation in both browsers. The guarded Chrome development demo changed A to B after income correction and the speech lab check passed.

All six corrected visible reports and PDFs (English, Hindi and Hinglish per browser) included ₹4,20,000 and excluded the old ₹1,50,000. Each PDF retained five approved links. Four paused control PDFs contained neither the previous income nor the marks comparison. Both PyMuPDF and pypdf recovered the revised amount and 78% on 6/6. Hindi extraction had 83 null characters per PDF in pypdf and zero in PyMuPDF. Both recovered आय and प्रमाण. Extraction quality remains reader-dependent.

## Timing and recognition

Durations in milliseconds are local samples. Other regression work overlapped. The workflow median and p95 across 420 revised turns were 12.06 and 48.11 versus 1.56 and 4.27 at baseline. Report building was 3.78 and 13.14 versus 0.52 and 0.76. Different machine loads prevent a controlled speed comparison. Browser turn ranges were 155.3–282.3 in Chrome and 219.1–344.3 in Edge on the original journey. Mobile script totals were 6558 and 6756. Corrected PDF print times in language order were 377, 556, 230 and 248, 361, 194.

Two simulated Chrome journeys took **84974 and 85367** end to end. Both used cached synthetic clips, manual assembly of four opening clips, typed follow-ups, a retry button and discard. Both reached eight facts and a missing-proof referral. Neither establishes voice-only success. The Hindi recognizer returned “मेरे पास हाय प्रमाण पत्र नहीं है” rendered “Mere paas haay pramaan patra nahi hai” both times. The app retained the missing status even with the misrecognized income term. The enrollment clip rendered “Stoodent olaredi enarold hai”. The English Base retry supplied “Student already enrolled here.” and was discarded. No timeout or automatic fallback was recorded in 14 attempts.

|Clip order|hi01|hi02|hi03|hi04|enrollment|English retry|hi05|
|---|---:|---:|---:|---:|---:|---:|---:|
|Provider run 1|4609|1083|1200|1672|1962|2017|2271|
|Provider run 2|1988|2742|2924|1073|1121|3515|2513|
|Browser capture run 1|22903|12810|8756|9649|12948|3598|12849|
|Browser capture run 2|13475|12963|16944|12647|8115|4607|14702|

## Boundaries

The reviewed public catalog still contains one historical pathway for 2025–26. The student close is null. Current availability and institution deadlines are unverified. Comparisons give preparation guidance only. The school and issuing authority must confirm current rules and documents. Competition requires an organizer-approved service pack. No such pack was present. The EY brief is separate. There were no external inference calls, model downloads, physical microphone tests, citizen submissions or paid services. Added cost ₹0.

Rule-based ownership cues and negation remain sensitive to unseen wording. There is no general multi-student record merge, inference about document authenticity or live portal verification. The dashboard retains the earlier 19.8 results. These measurements are separate. For the next supervised check, have a Hindi-speaking parent interrupt an ambiguous correction with a school question, resume the saved case and explain whose result the report now shows.
