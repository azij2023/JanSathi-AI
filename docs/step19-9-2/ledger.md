# Step 19.9.2 failure ledger

## What failed before the change

The exact unpunctuated transcript produced four of eight correct report fields and the missing certificate. Two class expressions competed for the current class. The local income parser associated the amount but missed the annual phrase. The browser hard-coded local processing and the old classifier considered only unknown intent. Neither could ask a model to bind roles across the paragraph. The five fields visible after “11” did not improve after “Haan, sahi hai”. The last reply differed from the earlier screenshot. Paired traces are in [results.json](../../evaluation/step19_9_2/results.json).

## Live follow-up

The [live results](README.md#live-follow-up-on-the-original-website) supersede the earlier account-access limitation. The initial model output failed evidence checks and the second read 78 as 88. Both were rejected in full. Local number readings helped the third extraction. The fourth extracted replacement income correctly but missed the correction intent. Only the existing grouped confirmation applied it. Legacy HTTP inference was disabled explicitly before any live dispatch. The classifier itself is tested through a separate explicit library client.

## Original offline limitations

* No account-specific billing or remaining-quota evidence was available. The key presence check succeeded. Live model extraction, schema acceptance, model availability for this organization, refusal behavior, tokens and latency remain unmeasured. Simulated completions are constructed from known labels. Their precision cannot estimate real model accuracy. The repeated household text is explicitly synthetic. No outside participant provided data.
* With the default controls, the original local behavior remains. An opt-in session can send only the reviewed synthetic inventory. The punctuation variant, another English paraphrase and a standalone income case are exercised by an extended test-only inventory. The exact earlier five draft replay in the experimental path is **incomplete**. In particular the unlisted numerical statements require local mode or a reviewed example. This is a new limitation of the experiment. No recordings were passed to the provider.
* Of 25 simulated interpretation requests in the paired harness, 22 produced reviews. Three returned insufficient evidence, including the hypothetical and foreign currency controls. The injected fault suite separately rejects malformed data, unsupported values and status changes. A rejected group requires a new statement. Unrelated interruptions during review are acknowledged without automatic merging. An outstanding review must be declined before a new group can replace it.
* The original income matrix remains conservative about a generic scholarship card. Earlier historical journeys disagree on ambiguous mark corrections, follow-ups dependent on those corrections and whether skipped questions should repeat. See the [income ledger](../step19-9-1/ledger.md) and [marks ledger](../step19-8-2/ledger.md). Earlier public transfer and strict API gaps remain.
* The original five audio clips do not answer the questions they trigger. The separate responsive run needed five cached English confirmations and four typed service-context turns. Physical microphones, spontaneous speakers and independent review were outside this run. Hindi PDF extraction still contains 83 nulls per file with pypdf, zero with PyMuPDF.

## Development failures retained

The first mocked extractor run rejected the two-class conflict in the original and another unpunctuated paragraph. It also rejected a case mismatch in the fake evidence for a capitalized word. The validator now accepts that conflict only when an evidenced previous result partitions the exact two adjacent levels. The fixture was corrected to quote the original capitalization. Frozen inputs were unchanged.

The first frontend run passed 62/64. A label change overrode existing local and demo labels. A separate grouped review route restored compatibility. The first full backend run passed 1084/1085. The historical trace builder indexed the new public branch as an archived stage. The graph now extends the offline stage list without changing the archived scorer.

The initial mock browser launcher imported the SDK adapter from the wrong test module. The corrected launcher imports the adapter directly and detects server exit. One boundary invocation mistakenly treated an output folder as a browser name. The unchanged script passed after rerunning with its documented default channels. These were harness errors.

### Dashboard retest

Two development runs timed out. A direct browser trace showed a 504 on Vite's optimized @xyflow/react module while opening Graph. Restarting the project frontend once with `--force` rebuilt the dependency cache. The unchanged dashboard harness passed in Chrome and Edge with zero page errors. No application or test change was needed for this failure.
