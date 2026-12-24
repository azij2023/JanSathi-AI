# Step 19.9 · Failure ledger

Zero-based rows index the frozen matrix. Every row ran with and without the apply/deadline detour. A dash means all assertions passed. The recorded state columns refer to the first message.

|Case|Reply language|Baseline stored status|Baseline field|Errors by turn|Revised status and field|
|---:|---|---|---|---|---|
| 0 | hinglish | unknown | public_route | question → status, speech | unknown / public_certificate |
| 1 | hinglish | unknown | public_route | question → question | unknown / public_certificate |
| 3 | hinglish | unknown | public_route | question → - | unknown / public_certificate |
| 4 | hi | unknown | public_route | question → status, speech | unknown / public_certificate |
| 5 | hi | unknown | public_route | question → question | unknown / public_certificate |
| 7 | hi | unknown | public_route | question → - | unknown / public_certificate |
| 8 | en | unknown | public_route | question → status, speech | unknown / public_certificate |
| 9 | en | unknown | public_route | question → question | unknown / public_certificate |
| 11 | en | unknown | public_route | question → - | unknown / public_certificate |
| 12 | hinglish | missing | public_route | status, question | unknown / public_certificate |
| 13 | hinglish | available | public_route | status, question | unknown / public_certificate |
| 14 | hinglish | unknown | public_route | question | unknown / public_certificate |
| 15 | hinglish | unknown | public_route | question | unknown / public_certificate |
| 16 | en | missing | public_route | status, question → status, question | unknown / public_certificate |
| 17 | en | missing | public_route | status, question → status, question | unknown / public_certificate |
| 18 | en | unknown | public_route | question → question | unknown / public_certificate |
| 19 | en | unknown | public_route | question → question | unknown / public_certificate |
| 20 | en | unknown | public_route | question → question | unknown / public_certificate |
| 21 | en | unknown | public_route | question → question | unknown / public_certificate |

## Earlier evaluations

The 19.8 journey scorer still requires immediate reassignment at 12 ambiguous correction turns. Twelve subsequent turns rely on that unconfirmed update. Three returns after skipping expect the deferred route to repeat. See the [original per-turn ledger](../step19-8-2/ledger.md).

## Other failures and disagreements

* Unedited sequential voice tasks reached 0/1 complete on each revision. The first unanswered prompt was Class 11 confirmation, followed by a request for numeric income. The fixture inventory could not supply the required conversational answers. The baseline English retry control timed out on the income prompt. A separate assisted confirmation context enabled the revised retry.
* The old speech runner changed from a silent missing assignment to a confirmation it could not answer. It returned successfully despite leaving the document unresolved. The revised independent browser flow required one explicit button after typed setup.
* Both Hindi PDFs produced 83 null characters in pypdf extraction. Both had zero in PyMuPDF.
* The first full backend run under concurrent inference had one failure in test_manual_comparison_uses_same_pcm_and_no_fallback. The low-memory guard took precedence over the mocked unavailable decoder. No assertions were modified. The isolated full rerun passed 1020/1020 with no skips.
