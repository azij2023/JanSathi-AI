# Step 19.9.3 · Supervised multilingual trial

Supervised synthetic testing only. Baseline [84afe31](https://github.com/azij2023/JanSathi-AI/commit/84afe31c10fc82f6827af988948c23a682ab7a01), parent d52f65f. [Manual instructions](manual.md) · [Expected labels](../../evaluation/step19_9_3/expected.json) · [Frozen hashes](../../evaluation/step19_9_3/freeze.json) · [Sanitized results](../../evaluation/step19_9_3/results.json) · [Prior attempts](../../evaluation/step19_9_2/live_results.json)

## What transferred

Fresh Chrome contexts on the original citizen site replayed inventory items 2–4, first locally and then through the supervised backend. They are same-author development examples, previously exercised offline but absent from the earlier four live calls. Zero independent reviewers. No prompt, readings, model, input or validator changes between runs. The model saw local number readings derived from each sentence. Exact field codes measure extraction with that assistance. They do not measure unassisted number recognition.

|Text|Local report on first turn|Raw profile values|Missing proof value|Validated group|Confirmed report|
|---|---:|---:|---|---|---:|
|English|0/8|8/8|Correct|Rejected|0/8|
|Hindi|0/8|8/8|Correct|Accepted|8/8|
|Hinglish daughter|4/8|8/8|Correct|Rejected|0/8|

The local English and Hindi responses asked for an actual rupee income. Local Hinglish recorded daughter, ₹2,10,000, annual and family, then asked for current class. All local emitted profile values matched. All hybrid drafts initially had zero report fields. All 27 model values including document status matched and their spans were literal substrings. Exact substrings alone did not establish support. The predeclared intents were education, discovery, document and next action. English returned all except document. Hindi and Hinglish each returned discovery only. That is 5/12 expected intent labels and 0/3 exact sets.

* **English** supplied “school costs” without a help request in the same span. The support check at frozen hybrid.py line 64 rejected it.
* **Hindi** proposed son, Class 11, previous Class 10, 78%, ₹1,80,000, family, annual and education expenses with missing income certificate. “Haan, sahi hai” confirmed the group locally. Only when asked, the browser supplied West Bengal, 2025–26 and WBBSE. The report retained all eight facts, described missing proof and referred the user to the school scholarship office for issuer and format. The next question was fresh or renewal.
* **Hinglish** extracted daughter, Class 11, previous Class 10, 82%, ₹2,10,000, family, annual and education expenses. Its document span “missing” omitted the certificate identity. Line 58 rejected the group.

Both rejections returned local_fallback with unsupported_evidence, asked for a restatement or local mode and left no partial report. Neither rejection was retried. Browser labels at measurement described local processing on fallback even though an SDK call had occurred. The updated label makes rejection explicit. Successful interpretation used groq_hybrid and confirmation used local_review. Only one of three groups reached confirmation. Narrow lexical checks and the adjacent-class requirement may reject other valid profiles. No safety checks were relaxed.

## Dispatch accounting

|Attempt|Local UI ms|Groq ms|Hybrid UI ms|Input|Output|Reasoning within output|
|---|---:|---:|---:|---:|---:|---:|
|5 English|219|873|1149|811|320|83|
|6 Hindi|173|747|1077|818|360|119|
|7 Hinglish|146|1019|1211|805|516|280|

Groq time covers SDK dispatch through parsing. UI time covers filling the editable field through the visible response. The experiment matched each rendered route to an HTTP 200 completion, parsed claim checks and a ledger row. Separate metadata lookup used the authenticated model endpoint after the SDK retrieval helper returned 404. No completion was spent on that lookup. Dispatch intervals exceeded 62 seconds. No automatic retries.

The [previous run](../step19-9-2/README.md) used 4,446 tokens over four calls. This trial added 2,434 input and 1,196 output including 482 reasoning, or 3,630 total. Cumulative use was 8,076 tokens, 42,000 reserved of 48,000 and seven of eight calls. The trial server enforced a seven-call ceiling. One 6,000-token reservation remains for the owner at handoff. The account owner confirmed Free, 10 RPM, 100 RPD, 8,000 TPM and 200,000 TPD. The same ledger scope and active model were verified. [Groq response headers](https://console.groq.com/docs/rate-limits) confirmed RPD and TPM, with 93 requests and 6,875 minute tokens remaining at the last response. No billing console or daily token balance was available via these responses. Added spend ₹0 under the confirmed plan.

Public scope stays [historical SVMCM](../OFFICIAL_KNOWLEDGE_SOURCES.md), version svmcm-hs-2025-26.4. Current closing and institutional dates remain unverified. No guarantees or applications. Organizer-approved competition content and the guarded fictional demo remain separate. No new voice trial, participant data, uploads, deployments or model downloads. Historical speech remains 0/1 sequential and 8/8 assisted with five English confirmations plus four typed service-context answers.

## Verification and handoff

The prior 1,086 backend count preceded two more regression cases. The new owner binding test and two transfer rejection cases bring the final full run to 1,091 passed. The frontend passed 67 including the additional fallback label check. Lint and build passed. Chrome and Edge passed simulated save, restart, resume, expiry, deletion, fallback, report and PDF checks, plus [draft and final reservation controls](../../evaluation/step19_9_3/controls.py). All offline tests ran without provider credentials.

The first control harness run lacked a Path import. The first two manual launcher tries failed to reach readiness with a blocking stdin watcher. The final launcher imports the application before starting a stop-file watcher. A fresh Chrome pilot verified one remaining reservation, unchecked consent, an empty editable field and an enabled example button. An unbound request to that same backend saw the pilot disabled. The ordinary loopback site stayed local. No inference was issued from the owner window during setup.
