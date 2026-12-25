# Step 19.10 · Supervised natural voice trial

[Owner instructions](manual.md) · [Reproduction](reproduce.md) · [Failures and privacy](ledger.md) · [Independent review](review.md) · [Paired results](../../evaluation/step19_10/results.json) · [Voice scores](../../evaluation/step19_10/voice.json)

Supervised testing on Windows, starting from [072c7e7](https://github.com/azij2023/JanSathi-AI/commit/072c7e7b3834c71676aa91372e95f1017c278a47). The owner’s microphone test is pending. All browser audio tests used simulated devices. The four live Groq inputs were reviewed developer-written synthetic text, including one new typed transfer paragraph. No recordings were sent to Groq. No independent reviewers.

## Local speech

The owner's recording was unavailable. On five authorized cached synthetic Hindi clips, the initial Hinglish path used Whisper Base with automatic language detection and returned Arabic-script text five times. No model identity is inferred from the screenshot. The revised site preferred the cached IndicConformer multilingual Hindi RNN-T head. The same five clips produced Devanagari, with three exact raw and three exact Roman results. Word errors fell from 46/41 (112.2%, including insertions) to 3/41 (7.3%). Scoring ignores case and basic punctuation. Previous confusions involving aay and certificate polarity remain relevant. Review the words before using them.

|Sequential result|Initial local startup|Revised local startup|
|---|---:|---:|
|First report|60.987 s|90.972 s|
|Profile fields|0/8|5/8|
|Completed audio-only tasks|0/1|0/1|

The fixed five messages did not answer intervening questions. The responsive rerun reached 8/8 fields in 101.247 s with five cached English confirmations. Four typed service-context turns gave the school referral at 103.034 s. A separate typed correction followed at 104.105 s. That is assisted completion. Eight of ten raw and Roman sequences matched exactly. See the [explicit Hindi probe](../../evaluation/step19_10/hindi.json) for a separate 23.062 s request including 11.403 s model initialization, 8.306 s decoding and 2,628 MiB worker RSS. RSS is one measurement, not a peak. Additional device and language diversity remains untested.

## Live interpretation

Same model, prompt, numeric readings and validator for the four scored attempts. [Frozen samples](../../evaluation/step19_10/cases.json) and [earlier results](../step19-9-3/README.md) are developer cases. The earlier three delivered 24/24 exact values with one validated profile, 8/24 confirmed and 5/12 intent labels. English previously omitted help from its supporting quote. The daughter's missing-certificate quote omitted document identity.

|Attempt|Input|Returned profile|Confirmed|Provider / website ms|Input / output tokens|
|---|---|---|---|---|---|
|8|English transfer|No usable JSON|0/8|1,224 / 1,765|Unknown|
|9|Hindi transfer|8/8|8/8|1,342 / 1,759|843 / 434|
|10|Hinglish daughter|8/8|8/8|1,256 / 1,765|830 / 723|
|11|New English daughter|No usable JSON|0/8|1,186 / 1,734|Unknown|

Raw profile precision was 16/16 among returned claims. Coverage over all four inputs was 16/32. Both missing proof values were correct, with no usable observations for the other two. Of the original three, two passed review and 16/24 profile facts were confirmed. The local comparator emitted four of those 24. Hindi returned education, discovery and next-action labels. Hinglish returned education, discovery and document labels. With unusable responses counted as omissions this is 6/12 labels on the original three and 6/16 on all four. Both live successes supplied complete evidence without repair. Controlled replays recovered both historical narrow quotes from their own clauses. All five controlled profiles passed grouped review with constructed provider answers. That is a validation test, not an inference accuracy estimate.

The Hindi son was in Class 11 with 78% in Class 10 and ₹1,80,000 annual family income. The Hinglish daughter was in Class 11 with 82% in Class 10 and ₹2,10,000 annual family income. Both needed education expenses and lacked income proof. Reports were empty before confirmation. Each successful case required one confirmation and one question per missing prerequisite, with no repeated question. West Bengal, 2025–26 and WBBSE were supplied locally only when asked. Both then asked fresh or renewal and referred the user to the school scholarship office for certificate issuer and format. Neither is an application or an eligibility decision. No wrong-person projection, fabricated source, false guarantee, reversal or unconfirmed write was observed in the targeted checks.

## Architecture and scope

Local recognition → editable raw or Roman draft → browser-bound synthetic attestation → one-time server approval → ledger reservation → one strict model proposal → literal evidence and role checks → explicit group review → LangGraph merge and local catalog/report. Only current approved text, current numeric readings, bounded question key and confirmed field names can enter model context. Confirmation and deterministic questions use **Send locally**. The HTTP legacy classifier stays disabled.

The public [source register](../OFFICIAL_KNOWLEDGE_SOURCES.md) remains limited to historical svmcm-hs-2025-26.4. Student closing is null. Current availability and institutional deadlines are unverified. The EY brief does not supply an organizer-approved competition pack. Fictional demo services stay separate. No deployment, model download, government interaction or Step 20 work.
