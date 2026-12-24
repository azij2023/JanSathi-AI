# Step 19.8.2 exception ledger

Case numbers are zero-based indexes into the frozen matrix. Each miss below occurred on the last turn of its branch. Earlier turns were evaluated separately.

|Case|Language|Recorded score before fix|Pending before fix|Failed checks before fix|Revised outcome|
|---:|---|---:|---|---|---|
| 0 | en | 55.0 | public_route | score, history, preserve:marks_percentage, comparison | 64.0 / public_route |
| 1 | en | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 2 | en | 55.0 | public_route | score, history, preserve:marks_percentage, comparison | 64.0 / public_route |
| 3 | en | 81.0 | public_route | score, history, preserve:marks_percentage, comparison | 64.0 / public_route |
| 4 | en | 81.0 | public_route | score, prompt, proof, history, preserve:marks_percentage, projection, speech | 64.0 / public_marks |
| 5 | en | 81.0 | public_route | score, prompt, history, preserve:marks_percentage, projection, speech | 64.0 / public_marks |
| 6 | en | 64.0 | public_person | score, prompt, history, projection, comparison | 81.0 / public_route |
| 7 | en | 64.0 | public_person | score, prompt, history, projection, comparison | 81.0 / public_route |
| 9 | en | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 14 | en | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 15 | en | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 16 | en | 64.0 | none | prompt | 64.0 / public_route |
| 17 | en | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 21 | hi | 49.0 | public_route | score, history, preserve:marks_percentage, comparison | 64.0 / public_route |
| 22 | hi | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 23 | hi | 64.0 | none | prompt, preserve:beneficiary | 64.0 / public_route |
| 24 | hi | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 27 | hi | 49.0 | public_route | score, prompt, history, preserve:marks_percentage, projection, speech | 64.0 / public_marks |
| 28 | hinglish | 48.0 | public_route | score, history, preserve:marks_percentage, comparison | 64.0 / public_route |
| 29 | hinglish | 64.0 | none | prompt | 64.0 / public_route |
| 30 | hinglish | 64.0 | none | prompt, preserve:beneficiary | 64.0 / public_route |
| 31 | hinglish | 64.0 | public_marks | prompt, projection, comparison | 64.0 / public_route |
| 34 | hinglish | 48.0 | public_route | score, prompt, history, preserve:marks_percentage, projection, speech | 64.0 / public_marks |
| 39 | en | 64.0 | public_document | prompt, proof | 64.0 / public_route |

## Existing frozen journey disagreements

All 27 remained identical on both revisions. Twelve ambiguous corrections leave the original result in place. Twelve subsequent turns still depend on the unconfirmed replacement. Three school-location prompts respect a skipped route. The older scorer expects that route again.

|Journey|Turn|Task|Unchanged misses|
|---|---:|---|---|
|J-en-1|7|correct|marks_percentage, comparison|
|J-hi-1|7|correct|marks_percentage, comparison|
|J-en-4|8|correct|marks_percentage, comparison|
|J-hi-4|8|correct|marks_percentage, comparison|
|J-en-7|7|correct|marks_percentage, comparison|
|J-en-7|8|pause|marks_percentage|
|J-en-7|9|compare|marks_percentage, question, comparison|
|J-hi-7|7|correct|marks_percentage, comparison|
|J-hi-7|8|pause|marks_percentage|
|J-hi-7|9|compare|marks_percentage, question, comparison|
|J-en-10|8|correct|marks_percentage, comparison|
|J-en-10|9|year|marks_percentage|
|J-en-10|10|compare|marks_percentage, question, comparison|
|J-hi-10|8|correct|marks_percentage, comparison|
|J-hi-10|9|year|marks_percentage|
|J-hi-10|10|compare|marks_percentage, question, comparison|
|J-en-13|7|correct|marks_percentage, comparison|
|J-en-13|8|year|marks_percentage|
|J-en-13|9|compare|marks_percentage, question, comparison|
|J-hi-13|7|correct|marks_percentage, comparison|
|J-hi-13|8|year|marks_percentage|
|J-hi-13|9|compare|marks_percentage, question, comparison|
|J-en-14|9|compare|question|
|J-hi-14|9|compare|question|
|J-hinglish-14|9|compare|question|
|J-en-16|8|correct|marks_percentage, comparison|
|J-hi-16|8|correct|marks_percentage, comparison|

## Additional observations

The first revised Chrome incident launch timed out waiting for the chat response. Fresh launches completed with unchanged timeouts. One of two assisted synthetic speech journeys left certificate status unknown after the income term was misrecognized. An explicit typed clarification recovered the missing status in a separate replay. Both Hindi PDFs contained 83 null characters in pypdf extraction and none in PyMuPDF. Independent reviewer count remains zero.
