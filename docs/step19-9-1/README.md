# Step 19.9.1 · Spoken income and interrupted answers

**Supervised testing only.** Started on clean main at `c9a47ff9e2ad7c0fc881739d008f953f81359de3`, parent `d6944fa`. [Measurements](../../evaluation/step19_9_1/results.json) · [Failure ledger](ledger.md) · [Reproduction](reproduce.md) · [Blank reviewer tasks](review.md). No independent reviewers participated.

## From speech to a confirmed fact

The original website sends the editable draft. The recognizer heard आए where the speaker meant आय. Roman rendering produced *aae*. The number parser could read *dedh lakh*, but the income mention finder needed an anchor. On this input it found no associated amount. The annual clause triggered an unknown-income conflict. That conflict took priority over subsequent questions. Digits with the same unrecognized anchor were classified invalid. Replacing just the anchor with *aay* or *income* already worked.

The public workflow now tests a narrow income interpretation in a separate string when a time or possessive expression precedes a possible homophone. Existing number and currency checks run on that interpretation. The original draft is unchanged. A validated draft can hold only an amount, period and owner. The assistant asks for missing components and requires confirmation of the combined statement. A separate confirmation applies the values through the usual merge, with provenance at the confirming turn. No monthly conversion is performed. The saved context stores the draft separately from facts. No transcript or audio is added to persistence.

A new fact can interrupt the question. A possible missing certificate is handled through the existing clarification and observation code. The citizen can return to income without deciding the certificate. Confirmation applies only to the active question. A later profile review lets the citizen check earlier details. A catalog request, service context and appropriate source checks remain necessary for guidance.

## Exact transcript replay

Both browsers used the English UI, Hinglish replies and Both display. These were individual typed messages. The last row is a separate assisted probe. The browser reply, field, options and spoken report matched the HTTP workflow trace after each step, including the independent controls.

|Message|Starting behavior|Revised behavior|
|---|---|---|
|Mera beta gyarahvin kaksha mein padhta hai|Confirm Class 11|Same, son and Class 11 volunteered|
|Mere parivaar ki saalana aae dedh lakh rupaye hain|Income amount Indian rupees mein digits mein likh sakte hain?|Kya family ki saalana income ₹1,50,000 hai?|
|Mere bete ko dasvin mein athattar pratishat ank mile hain|Digits again, Class 10 and 78% captured|Acknowledges the result and returns to income|
|Mujhe uski padhai ke liye aarthik sahayata chahiye|Digits again, purpose absent|Education expenses recorded, income still open|
|Mere paas haaee pramaan patra nahi hai|Digits again, proof absent|Kya aap keh rahe hain ki parivaar ka aay pramaan patra nahi hai?|
|150000|Amount only, period and owner absent|Annual family proposal restored, proof still unresolved|

The independent controls covered the income sentence alone, after the grade, after grade confirmation, two alternate anchors, digits with *aae*, Hindi आए and Hindi आय. The two browsers agreed. The unedited five-turn profile had four matching report values before and five after. None of those five had explicit confirmation yet. No income or missing proof was inferred by continuing to talk.

## Regression evidence

|Check|Observed result|
|---|---|
|Frozen same-author income cases|18/36 → 35/36 over 63 messages per side. Confirmed endpoints 1/12 → 12/12. Silent assignments in negative or refusal cases 6/24 → 0/24|
|Certificate and marks matrices|66/66 with 96/96 turns and 40/40 with 65/65 turns on both versions|
|Supplemental conversations|24/24 with 177/177 turns on both versions|
|Development, earlier holdout, controls|210/210, 90/90, 5/5 on both versions|
|Historical journeys|36/51 complete, 36/51 endpoints, 393/420 turns on both versions|
|Backend and frontend|1,037/1,037 including 17 new tests and cached E5. Frontend 64/64. No skips. pip check, offline npm listing, lint and build passed|
|Competition and public regressions|Frozen text 120/120, context 84/90, API integration 21/21 and strict 15/21. C 169/180, D 121/150 with 16/45 frozen, E citizen 111/120 and demo 114/120. Public transfer C 146/180, D 35/150, E 108/120|
|F series|F 30/30 intents, 150/150 cases and 40/40 journeys. F.1 40/40. F.2 120/120 development, 60/60 prior holdout and 40/40 journeys|
|Infrastructure|Policy 54/54, document checks 48/48, reports 40/40, SQLite batches of 10, 100 and 1,000. Public → competition → public restart check passed|

## Browser and print checks

Chrome and Edge each completed the original 12 turns, 40/40 known replays, 14/14 certificate branches, 14/14 marks branches and four person or academic-cycle controls. The original showed eight facts, one fresh/renewal question, missing proof, corrected annual family income ₹4,20,000, official links and a school-office next step. No wrong-person or unsupported-year comparisons or guarantees were observed in these checks.

The consented browser checks used two consecutive local processes sharing only a disposable database. Both browsers passed owner separation, resume, Enter confirmation, language switch, stale selection and revision rejection, Hindi cancellation, refusal, deletion, expiry and narrow screen checks. Printed, spoken and visible amounts were checked before and after accepting a ₹2,00,000 draft. A subsequent ₹2,40,000 proposal was refused.

All ten 390-pixel mobile action checks passed per browser. The mobile journeys took 4.759 and 4.983 seconds. Six corrected PDFs across English, Hindi and Hinglish retained five source links each, 78% and ₹4,20,000. Four paused controls withheld stale content. Both readers extracted the corrected values. pypdf emitted 83 null characters in each Hindi PDF, PyMuPDF zero. Both extracted आय and प्रमाण. The corrected PDF generation times in milliseconds were Chrome 267, 319, 153 and Edge 219, 301, 202 in that language order.

The historical 420-turn workflow median was 1.74 ms before and 3.93 ms in the final run with concurrent browser and regression activity. The earlier revised run measured 1.70 ms. These workloads differ. The five typed chat sends alone took 605 and 527 ms before and 449 and 525 ms after in Chrome and Edge. These sums exclude report navigation and recording time. The dashboards retain earlier measurements.

## Simulated speech

The unchanged 19.9 evaluator on Chrome used five authorized cached Hindi fixtures with a simulated microphone. Every sent draft matched the editable box and was sent locally. Both the raw Hindi and the Roman texts matched 3/5 references in each run after trimming terminal punctuation and case. The first divergence was hi02, with आए rendered as *aae*. The fifth clip produced हाय rendered as *haay* in the fresh streams. The exact typed investigation above preserves *haaee* from the earlier artifact. No recognizer was retrained or switched to fix these words.

|Run|Recognition ms for hi01 through hi05|Time to first report|Full voice success|
|---|---|---|---|
|Starting archive|1750, 909, 937, 970, 895|39.021 s|0/1, exit 2|
|Initial revision|885, 1038, 971, 1060, 879|38.605 s|0/1, exit 2|
|Final restart|2950, 924, 919, 918, 935|41.241 s|0/1, exit 2|

First samples include first-use effects. The final process was freshly started. These measurements do not establish a typical latency or an improvement. No other large test or model job ran during these streams. Capture and rendering are included in elapsed time. The separate retry experiment used a typed opening when the enrollment control was unavailable. English retry produced “Student already enrolled here.” The result was discarded. The earlier assisted certificate task took six typed setup turns, one unedited hi05 and one keyboard confirmation. It reached the missing-proof school-office referral in both starting and revised checks. This is assisted completion.

### Responding to the actual questions

The first Hindi hi09 attempt yielded silence in the transcript and timed out before sending. The [ledger](ledger.md) records that failure. A fresh responsive journey used five Hindi statements and the existing English en09 “Yes” after each relevant question. The harness selected the corresponding microphone language on each clip and used Enter to send. It did not edit, concatenate, skip or use answer buttons. All five confirmations were recognized. Overall raw and displayed exact matches were 8/10 each, including the five repeated yes clips.

|Stage|Outcome|Cumulative time|
|---|---|---|
|Ten simulated spoken messages|8/8 correct profile values in the report and 8/8 confirmed in replay of the sent messages. Missing income certificate recorded. No public card or referral yet, so 0/1 full tasks|53.973 s|
|Four typed context turns|1/1 assisted. Scholarship request, West Bengal, 2025–26 and WBBSE. The structured checklist, visible next action and spoken summary identified missing proof and the school office|54.557 s|
|One additional typed correction|8/8 corrected profile values. ₹4,20,000 replaced ₹1,50,000. The citizen's missing proof remains recorded|54.824 s|

No matching cached sequence was available for the specific school scholarship request and service context. The higher-income action directs the citizen to ask the school about options given the reported income. It no longer names the certificate in that action. Both strict proof-specific action checks therefore fail after correction. The spoken summary still describes the missing certificate and the amount outside the historical criterion. No official decision is issued. The [sanitized measurements](../../evaluation/step19_9_1/results.json) include clip processing and elapsed times, prompts, language rendering, both failed and successful attempts and per-turn trace data.

## Limits and next check

The reviewed public catalog remains svmcm-hs-2025-26.4 with a null student closing date. Current availability and institutional deadlines are unverified. Only the historical rules and official links are in scope. Document observations are self-reports. Competition still requires organizer-approved service knowledge and fails closed without it. The EY brief is separate. Fictional pathways remain in the guarded demo. The development dashboard, production preview restrictions, speech lab and guarded A-to-B correction passed. No dashboard benchmark was replaced.

No external inference, downloads, real microphones, portal activity or deployment. Added cost ₹0. Narrow wording, synthetic speakers, an empty short Hindi answer and the need for typed service context limit generalization. The next check is an independent, uncoached [synthetic task](review.md) with a different family income. Ask the reviewer to explain the recorded amount, period, owner and missing proof.
