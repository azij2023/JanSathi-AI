# Step 19.9.2 · Multilingual citizen conversation

**Supervised testing only. One live synthetic journey verified.** Start commit `ff9a2504b54be0008d328f32bf571071c02cfe8d` on main. The original citizen page and report remain the primary interface.

[Architecture](architecture.md) · [Offline and Free-plan instructions](reproduce.md) · [Failure ledger](ledger.md) · [Paired data](../../evaluation/step19_9_2/results.json) · [Local speech measurements](../../evaluation/step19_9_2/speech.json) · [Participant tasks](review.md) · [Facilitator reference](facilitator.md)

## Live follow-up on the original website

The starting revision was `d52f65f`. The owner confirmed the Free plan, 10 RPM, 100 RPD, 8,000 TPM and 200,000 TPD. Authenticated model metadata returned active for `openai/gpt-oss-20b`. Four successful strict-schema completions verified effective project permission. The [response counters](https://console.groq.com/docs/rate-limits) confirmed the RPD and TPM limits. The final response showed 96 remaining daily requests and 6,937 remaining minute tokens. The API did not expose daily token balance, other project policies or billing history. These numbers are snapshots.

[Sanitized attempt data](../../evaluation/step19_9_2/live_results.json) compares exact canonical values before local validation. The certificate is scored separately. Times cover SDK dispatch through parsing and browser send through rendered reply, respectively. This is one repeated development example in Chrome, with manual changes between attempts. It is not a holdout estimate.

|Attempt|Profile values|Certificate|Provider ms|Website ms|Input|Output incl. reasoning|Decision|
|---|---|---|---:|---:|---:|---:|---|
|1 · explicit roles|5/8|Wrong|1249|1487|821|474|Rejected, invalid beneficiary span|
|2 · field codes|7/8|Missing, correct|937|1251|795|270|Rejected, 88 instead of 78|
|3 · local numeric readings|8/8|Missing, correct|1103|1344|864|267|Grouped review|
|4 · income replacement|3/3 income fields|Unchanged|562|835|796|159|Grouped review, incorrect intent|

The first two attempts left empty reports. The final prompt provided deterministic readings for percentage and rupees in the current sentence. The model assigned the roles and proposed the values, with original spans. Local validation independently checked them. The third draft and the extra “11” both left the report empty. “Haan, sahi hai” confirmed son, Class 11, previous Class 10, 78%, ₹1,80,000, family, annual and education expenses, with missing certificate. West Bengal, 2025–26 and WBBSE came from local follow-ups. The historical catalog supplied school guidance and the fresh/renewal question. No present eligibility or open deadline is implied.

The fourth response labeled the replacement as discovery and its claims as reports. The local review still required agreement and preserved the old amount until then. The confirmed amount became ₹4,20,000 with seven other fields and missing proof preserved. The visible report, spoken-summary text and generated PDF passed before and after, including exclusion of the other amount. No microphone or live voice test was involved.

Four of eight reservations consumed 24,000 of the 48,000 token ceiling. Actual usage was 3,276 input plus 1,170 output, including 266 reasoning tokens, or 4,446 total. Zero automatic retries, ₹0 additional spend under the owner-confirmed plan. The ledger retained every attempt across restarts. Its success status means a parseable provider result, even when local validation rejected it. The isolated live server was closed. The public site runs locally with external inference off.

Both legacy HTTP branches now disable provider classification. Two false-flag test cases reproduced entry into the legacy path before the fix, despite the separate SDK guard. The updated offline backend passed 1,086 tests and the frontend passed 66. A subsequent focused run passed 115 tests, including two additional regressions for the observed errors. These suites overlap.

## Exact incident · original offline evaluation

The first item in [the frozen cases](../../evaluation/step19_9_2/cases.json) is the original unedited 326-character typed replay. Chrome and Edge in local mode both asked “Abhi kaunsi class mein hain?”, then “Kya abhi Class 11 mein padh rahe hain?” after “11”. The final reply after “Haan, sahi hai” asked whether the user was asking about a service or sharing information. The initial report contained the son, 78%, ₹1,80,000 and family ownership. The proof was recorded as missing. Class 11 was added later. The workflow lacked the previous exam, annual period and education purpose. It had no coherent scholarship journey.

Under the controlled synthetic provider, the model interface supplied evidence spans for each role. The graph resolved the two-class conflict, checked numeric and document evidence and rendered this grouped review locally.

> Aapko padhai ke kharch ke liye madad chahiye. Aapka beta abhi Class 11 mein hai. Class 10 mein 78% marks mile. Family ki saalana income ₹1,80,000 hai. Aay pramaan patra · nahi hai. Pushti ke baad scholarship ke agle kadam dekhenge. Kya main ye baatein darj karoon?

The draft initially wrote zero facts to the report. The deliberately replayed “11” left the group open. The explicit affirmative recorded all eight values and missing proof. A direct affirmative was also tested without repeating the class. No state, cycle, board or application route was supplied by the model. The actual next questions were domicile, academic year and board. After West Bengal, 2025–26 and WBBSE, the reviewed comparison appeared with a school-office referral and an open fresh/renewal question. Answering fresh led to the institution question. A separate proposed ₹4,20,000 correction required confirmation and produced exactly one income history entry. The other seven values and missing proof remained intact.

## Paired evaluation · prior offline run

Same-author synthetic cases, zero independent reviewers. The sixth paragraph was reserved from live selection. No challenge texts were placed in model instructions. The local and simulated harnesses exercise different processing routes. The simulated responses are hand-constructed from known answers. They evaluate evidence validation and state transitions only.

|Mode|Exact / supplied|Exact / expected|Complete profiles|Missing proof|
|---|---|---|---|---|
|A · Original local first messages|15/15|15/48|0/6|2/6|
|A · Revised local first messages|15/15|15/48|0/6|2/6|
|B · Controlled proposals|48/48|48/48|6/6|6/6|
|B · After explicit review|48/48|48/48|6/6|6/6|
|C · Actual Groq|Unmeasured|Unmeasured|No attempts|Unmeasured|

The eight targets are beneficiary, current class, previous exam, previous result, income amount, owner, period and education support. Nulls are omissions. Each profile needed a confirmation. Five confirmed on turn two and the original deliberately included the extra grade on turn two. All six separate correction branches preserved the profile. Only the original went through the full service-context and referral sequence in the paired paragraph test. No unassisted or live completion is claimed.

Across 83 HTTP turns including controls and the earlier transcript replay, 25 simulated dispatches resulted in 22 validated groups and 3 rejections. The exact incident took 131.92 ms for the first mocked HTTP turn including report retrieval. The following eight measured turns took 21.04, 26.71, 53.73, 30.02, 57.48, 35.04, 42.55 and 62.66 ms. These exclude provider network and inference time. There were zero observed silent assignments in the eleven targeted unsafe or unrelated control reports, zero observed wrong-person or unsupported-year historical projections, and no observed fabricated sources or guarantees in targeted checks. This is finite coverage.

## Authorization and privacy at the original offline checkpoint

A local key presence check returned true. The local model setting was a display name, so the opt-in command supplies the canonical model ID. Public documentation lists that model and strict output support. The actual organization, no-charge plan, remaining limits and entitlement could not be verified. The experiment stayed off. Actual attempts, failures, retries, billed tokens and added spend were all zero. No SDK response, live latency, reasoning count or account quota was observed. The synthetic test budget remains unspent. No payment changes, new models, real recordings, applications, deployments or participant outreach.

Public knowledge remains `svmcm-hs-2025-26.4`. Its student closing date is null. Current availability and institutional deadlines remain unverified. Historical comparisons use the reviewed pack. Only an authorized institution can decide. A reported missing certificate does not determine disqualification or authenticity. Competition continues to require an organizer-approved service pack, separate from the EY challenge brief. Fictional services remain in the guarded demo.

## Browser, voice and historical checks

Both browsers ran the original 12-turn journey, all 40 known cases per browser, both sets of 14 incident branches per browser, the four person/year controls and 10/10 mobile visibility checks each. Mobile totals were 7.243 and 7.538 seconds under concurrent evaluation activity. Six corrected PDFs across English, Hindi and Hinglish retained five verified links and ₹4,20,000 without stale amounts. Four paused controls omitted stale results. pypdf returned 83 null characters per Hindi PDF, PyMuPDF zero. Both extracted the corrected numbers and Hindi terms. The separate controlled browser workflow verified ₹1,80,000 before and ₹4,20,000 after confirmation in the visible, spoken and PDF report. Consent reset on resume. Owner separation, stale selections, revision rejection, expiry, deletion, fallback and switching back to local were exercised.

The unchanged five-clip probe returned exit 2 and 0/1 complete, with a first report at 39.604 s. Recognition times for the five clips were 912, 961, 959, 1027 and 963 ms. The mistaken *aae* and *haay* remained. A separate typed setup with one keyboard answer completed the certificate task. The responsive local profile reached 8/8 after five English yes clips at 51.216 s. Four typed service-context turns yielded the assisted referral at 51.681 s. A typed correction followed at 51.914 s. The recognizer is unchanged. No hybrid audio inference was run. The paired experimental transcript replay is separate and incomplete.

Unchanged paired scores on both trees were 35/36 income cases including 12/12 confirmed and 0/24 silent negative assignments, 66/66 certificate cases and 96/96 turns, 40/40 marks cases and 65/65 turns, 24/24 supplemental and 177/177 turns, 210/210 development, 90/90 earlier holdout and 5/5 controls. Historical journeys remained 36/51 complete and 36/51 endpoints with 393/420 exact turns and identical error positions. Median workflow times were 7.79 and 19.41 ms during different concurrent workloads. These samples cannot establish a speed change.

Historical text 120/120, context 84/90, API integration 21/21 and strict 15/21. Competition C 169/180, D 121/150 with 16/45 frozen and E citizen 111/120. Public transfer C 146/180, D 35/150 and E 108/120. Earlier F, F.1, F.2, public/competition isolation, policy, document, report and SQLite scripts ran offline. Database batches used 10, 100 and 1000 disposable cases. No older fixture, score or dashboard artifact was replaced.

### Final verification

The offline backend passed 1,085 tests including cached E5 and 48 new tests. The frontend passed 66 including two new tests. Neither suite skipped tests. Dependency checks, public catalog validation, lint and build passed. F scored 30/30, 150/150 and 40/40. F.1 scored 40/40. F.2 scored 120/120, 60/60 and 40/40. Competition E demo scored 114/120, policy 54/54, documents 48/48 and reports 40/40. The guided comparison and speech lab passed. Chrome and Edge both passed the six-tab dashboard with reload and the production preview restrictions.
