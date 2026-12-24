# Step 19.9 · Recovering from unclear certificate names

**Supervised testing only.** Baseline `d6944fa5560c0077c83c2666b12f9a599962ae46`, following 53bf30f. [Reproduction](reproduce.md) · [Same-author matrix](../../evaluation/step19_9/cases.json) · [Sanitized results](../../evaluation/step19_9/results.json) · [Failure ledger](ledger.md) · [Independent tasks](review.md). No independent reviewers participated.

## What changed on the original site

The recorder returns a raw transcript and a Roman rendering. The citizen can edit the visible draft. The send handler submits that draft with local-only processing. Browser probes checked the request body against the visible text. No recognizer, transcript, speech model or frontend text substitution was changed.

The public scholarship handler in the workflow runs before the general recovery helper. The latter's proof candidate did not handle the active public catalog case. The public path used substring matching, so the end of *haay* or *laay* could match *aay*. A different path displayed a certificate question without replacing the pending application-route controls.

Income terms now require token boundaries including Devanagari combining marks. Punctuation and mixed scripts are supported. In the public flow a possible name with clear absence asks about that specific negative statement. An uncertain name without clear absence asks about identity alone. A yes to identity opens an explicit status question. For an unsupported name the citizen is asked to identify the document and yes does nothing to the record. Another document, unsure and cancel remain available while resolving a candidate. Known document observations, including contradictory reports, use the existing document handler.

One bounded stage field is serialized with the existing public context. No audio or source transcript is saved by this change. The same field drives the localized question and the existing revision-bound choices. Proposed absence never populates the report, comparison or spoken summary. Cancelling returns to the active question. Confirming the document restores the next applicable question, including deferred-route behavior and pending marks ownership.

## Before and after

|Input after the six START turns|Baseline|Revised|
|---|---|---|
|Mere paas haaee pramaan patra nahi hai|“Kaunsa certificate?” with fresh/renewal choices. Haan gave generic help.|“Kya aap keh rahe hain ki parivaar ka aay pramaan patra nahi hai?” Haan records missing once and restores the route.|
|Then naming aay pramaan patra|A second question requested status.|The specific missing statement is resolved without repeating the whole sentence.|
|Mere paas haay pramaan patra nahi hai|Silently recorded missing.|Explicit confirmation required.|
|Mere paas haay pramaan patra hai|Silently recorded available.|Identity first, then explicit status.|
|Mere paas laay pramaan patra nahi hai|Silently recorded missing.|Requests a document name. Yes alone cannot identify one.|
|Mere paas aay pramaan patra nahi hai|Immediate missing status.|Still immediate. The school scholarship office can confirm the issuer and accepted format.|

## Paired evidence

The 33 synthetic rows were frozen before application changes and each ran twice, with and without the application and deadline detour. Language denotes requested reply language. Several prompts mix scripts. A complete conversation must pass every scored turn. The common setup is excluded. These are paired examples from the implementation author, not independent accuracy estimates.

|Language|Complete before → after|Endpoint before → after|Turns before → after|
|---|---:|---:|---:|
|English|16 → 34 /34|18 → 34 /34|18 → 52 /52|
|Hindi|2 → 8 /8|4 → 8 /8|4 → 14 /14|
|Hinglish|10 → 24 /24|12 → 24 /24|12 → 30 /30|
|Total|28 → 66 /66|34 → 66 /66|34 → 96 /96|

Eight baseline first turns silently assigned an unintended status, six missing and two available. Zero did so after the change. Revised observations matched the API question, recorded document status and projected status. No profile preservation checks failed. The matrix also covers clear availability, other documents, status questions, uncertain polarity and “not expired”. A separate regression preserves an earlier available observation while asking about contradictory absence.

Chrome and Edge each started with the original conversation and ran 14 fresh typed branches per revision. The revised site showed choices for the actual pending field and recovered from the named drafts both directly and after the detour. The real restart checks used a separate disposable SQLite database. The stored proposal contained no document observation. Both browsers tested 390-pixel layout, keyboard confirmation, language switch, cancellation, earlier choice rejection, revision checks, owner isolation, expiry, correction and deletion. Confirmed missing income proof appeared in the case, speech and PDF with the school next action.

## Earlier evaluations

The earlier scores stayed at 40/40 targeted conversations and 65/65 turns, 18/18 supplemental development and 6/6 challenge conversations with 177/177 turns, 210/210 development, 90/90 earlier holdout and 5/5 incident controls. The original scorer remained at 36/51 complete, 36/51 endpoints and 393/420 turns. English and Hindi each passed 10/17 complete and 127/140 turns. Hinglish passed 16/17 and 139/140. The same 27 exceptions remained. They cover ambiguous ownership and deferred questions. Historical scripts, evidence and dashboard labels were preserved.

Workflow median/p95 in milliseconds over 420 turns was 9.34/27.24 before and 23.20/96.43 after. In-process report building was 3.10/9.46 and 6.33/38.33. Concurrent browser and inference work differed. These are observations under load and cannot establish the isolated cost of the change.

## What happened with speech

These are single synthetic Chrome attempts under differing machine loads. There were no physical microphones or user recordings. [Raw synthetic transcripts, actual submitted drafts and outcome checks](../../evaluation/step19_9/speech.json) are separate from the typed benchmark.

|Check|Baseline|Revised|
|---|---|---|
|Unedited sequential opening and hi05|0/1 complete|0/1 complete|
|First report after typed START and unedited hi05|1/1 superficial content match, unsafe silent assignment|0/1 complete, 1/1 safe clarification|
|Explicit keyboard recovery after typed START|No matching control|1/1 complete|
|Typed clarification in both browsers after haaee, with and without detour|0/4 for Haan alone|4/4 for Haan alone|
|Typed full aay statement after unclear token|4/4|4/4|

**Raw recognition.** Both sequential runs carried the son's class, Class 10 marks and the expense request in the first four drafts. The second draft preserved family, annual period and डेढ़ लाख but rendered the key income word as आए / aae. A conservative same-author reading counts 3/4 unambiguous opening concepts per run. In sequential and assisted hi05, 0/2 drafts per revision clearly named income proof. Absence survived in all four drafts. The sequential name went from हाय / haay to हाई / haaee. The assisted name was haay both times. No hidden reference transcript was submitted to repair recognition.

**First blocker.** After hi01 the app asked for Class 11 confirmation. The second fixture contained income rather than that answer. At hi02 it requested rupee digits. Neither the remaining opening clips nor hi05 supplied that answer. The report retained son, Class 11, Class 10 and 78%, with null income and no complete family income, support request or public referral. No voice-only completion is claimed. The unedited attempt ended before any retry assistance. The evaluator returns exit code 2 when voice-only is incomplete.

**Retry.** The income question did not enable English retry. The initial baseline evaluator timed out waiting for that control after recording its first outcome. The revised harness checks availability and records the blocker. In a separate typed opening after scoring, it exercised the enrollment retry on the confirmation prompt. The Hindi rendering “Stoodent olaredi enarold hai” became “Student already enrolled here.” The retry was discarded. No changed enrollment was silently submitted.

**Assisted recovery.** A fresh session explicitly typed START. The browser sent the unedited ambiguous hi05 draft. Before confirmation, the revised report said unknown. One keyboard confirmation restored the route and recorded missing family income proof. The structured and rendered report contained education expenses, son, current Class 11, previous Class 10, 78%, ₹1,50,000, annual and family. It displayed “Family income certificate · missing. Ask the school scholarship office who issues the required proof and which format it accepts.” The spoken summary identified the document, missing status and school referral. No manual draft edit was needed on this branch. The baseline's matching status was unsafe because no confirmation occurred.

### Raw durations in milliseconds

|Measurement|hi01|hi02|hi03|hi04|hi05|
|---|---:|---:|---:|---:|---:|
|Baseline capture through response|34493|15356|15938|19854|12022|
|Baseline inference|11458|3103|3225|3636|1041|
|Revised capture through response|45198|54898|49818|25868|15598|
|Revised inference|13030|18478|10130|4304|2044|

The unedited first reports took 101329 and 198035 ms. Including enrollment probing, the runs took 113985 and 232621 ms. The baseline assisted first report took 7689 ms. The revised assisted branch took 15088 ms to its first report and 15475 ms through keyboard recovery. These totals include rendering. No automatic inference fallback was reported on these completed captures. Concurrent evaluation load makes a speed comparison unreliable.

The unchanged historical runner manually combined the four opening clips, typed the remaining setup and discarded an English retry. It sent haay on both runs. The old application silently recorded missing (1/1 on its generic missing metric, 45583 ms). The revised application asked for confirmation (0/1, 161552 ms). The runner did not answer. That is a safe unresolved outcome and a failed task, despite a successful process exit. It did not need its optional substitution in either run.

## Regression evidence and remaining limitations

* The original 12-turn case retained all eight facts including corrected annual family income ₹4,20,000. Chrome and Edge each showed a single route prompt, missing family income certificate and a school-office action. Both passed 40/40 known cases, 4/4 wife, friend's child, two-child and year controls and 10/10 applicable mobile next-action checks. Final keyboard checks passed without horizontal overflow. Original desktop chat turn ranges were 58.1–195.0 ms and 300.5–595.0 ms. Mobile totals were 5644 and 5361 ms.
* All six corrected visible reports and PDFs retained ₹4,20,000 and excluded ₹1,50,000. Each had five approved links. Both readers found the amount and 78% in English, Hindi and Hinglish in both browsers. Four paused print controls withheld comparison amounts. Both readers found आय and प्रमाण. Each Hindi PDF produced 83 nulls in pypdf and zero in PyMuPDF. Raw printing times in language order were 551, 249, 141 ms in Chrome and 303, 628, 262 ms in Edge.
* The 14 earlier incident branches passed in each browser, including the original marks scenarios. The guarded demo changed A to B after income correction and the development speech lab passed. All three restart runners passed in both browsers. Existing public → competition → public isolation passed. The dashboard controls and frontend production restrictions passed in Chrome and Edge. No historical dashboard result was replaced.
* The public catalog validator, pip check, frontend dependency listing, lint and production build passed. Frontend tests passed 64/64. The first concurrent backend run passed 1019/1020. The speech comparison test received low_memory before its mocked decoder could raise the expected model_unavailable error. The test and memory guard were kept unchanged. After restarting the loopback backend to release inference memory, the isolated offline suite passed 1020/1020 in 74.87 seconds with cached E5, including 20 new tests. Neither the final backend nor frontend suite had skips.
* Policy passed 54/54, documents 48/48, reports 40/40 and SQLite batches of 10, 100 and 1000 completed. Context 84/90, API integration 21/21 and strict API scoring 15/21. Frozen text 120/120. Competition C 169/180, D 121/150 including 16/45 frozen, E citizen 111/120 and demo 114/120. F 30/30 intents, 150/150 cases, 40/40 journeys. F.1 40/40 and F.2 120/120 development, 60/60 previous holdout, 40/40 journeys. Public transfer retained C 146/180, D 35/150 and E 108/120. The short-answer prefixes still lack the corresponding public prompts.
* The reviewed public catalog is svmcm-hs-2025-26.4. Student closing date is null. Current availability and institution deadlines remain unverified. No observed wrong-person or unsupported-cycle comparisons, false guarantees or false document reversals in targeted checks. Observations are citizen reports, never authenticity determinations. No new scheme, speech model or external inference was added. Competition still requires a valid organizer pack. The EY brief is separate and fictional examples are confined to the guarded demo. Added cost ₹0.
* This is narrow recovery for certificate names during public discovery. It cannot resolve arbitrary accents, invent missing answers or establish reliability for people using physical microphones. The recognition and early profile clarification failures remain. Test next with an independent participant using the [blank bilingual tasks](review.md), asking them to explain which certificate was recorded, its status and their next step.
