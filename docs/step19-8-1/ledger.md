# Frozen journey exceptions

Each row is one turn with at least one failing assertion in either run. Ordinals start at one. First and later refer to the original trajectory. A dash means the scorer passed that turn. The final columns describe the revised workflow.

|Journey|Turn|Goal|Baseline position|Baseline misses|Revised misses|Pending|Recorded marks|Compared|
|---|---:|---|---|---|---|---|---:|---|
| J-en-1 | 7 | correct | first | comparison | marks_percentage, comparison | public_marks | 64.0 | False |
| J-hi-1 | 7 | correct | first | marks_percentage, comparison | marks_percentage, comparison | public_marks | 64.0 | False |
| J-hi-3 | 6 | alternative | first | action | - | public_route | 66.0 | True |
| J-en-4 | 8 | correct | first | comparison | marks_percentage, comparison | public_marks | 67.0 | False |
| J-hi-4 | 8 | correct | first | marks_percentage, comparison | marks_percentage, comparison | public_marks | 67.0 | False |
| J-en-7 | 7 | correct | first | comparison | marks_percentage, comparison | public_marks | 70.0 | False |
| J-en-7 | 8 | pause | - | - | marks_percentage | public_person | 70.0 | False |
| J-en-7 | 9 | compare | later | comparison | marks_percentage, question, comparison | public_marks | 70.0 | False |
| J-hi-7 | 7 | correct | first | marks_percentage, comparison | marks_percentage, comparison | public_marks | 70.0 | False |
| J-hi-7 | 8 | pause | later | marks_percentage | marks_percentage | public_person | 70.0 | False |
| J-hi-7 | 9 | compare | later | marks_percentage, comparison | marks_percentage, question, comparison | public_marks | 70.0 | False |
| J-hi-8 | 6 | alternative | first | action | - | public_route | 71.0 | True |
| J-en-10 | 8 | correct | first | comparison | marks_percentage, comparison | public_marks | 73.0 | False |
| J-en-10 | 9 | year | - | - | marks_percentage | public_inquiry | 73.0 | False |
| J-en-10 | 10 | compare | later | comparison | marks_percentage, question, comparison | public_marks | 73.0 | False |
| J-hi-10 | 7 | alternative | first | action | - | public_route | 73.0 | True |
| J-hi-10 | 8 | correct | later | marks_percentage, comparison | marks_percentage, comparison | public_marks | 73.0 | False |
| J-hi-10 | 9 | year | later | marks_percentage | marks_percentage | public_inquiry | 73.0 | False |
| J-hi-10 | 10 | compare | later | marks_percentage, comparison | marks_percentage, question, comparison | public_marks | 73.0 | False |
| J-hi-11 | 7 | alternative | first | action | - | public_route | 74.0 | True |
| J-hi-12 | 7 | alternative | first | action | - | public_route | 75.0 | True |
| J-en-13 | 7 | correct | first | comparison | marks_percentage, comparison | public_marks | 76.0 | False |
| J-en-13 | 8 | year | - | - | marks_percentage | public_inquiry | 76.0 | False |
| J-en-13 | 9 | compare | later | comparison | marks_percentage, question, comparison | public_marks | 76.0 | False |
| J-hi-13 | 6 | alternative | first | action | - | public_route | 76.0 | True |
| J-hi-13 | 7 | correct | later | marks_percentage, comparison | marks_percentage, comparison | public_marks | 76.0 | False |
| J-hi-13 | 8 | year | later | marks_percentage | marks_percentage | public_inquiry | 76.0 | False |
| J-hi-13 | 9 | compare | later | marks_percentage, comparison | marks_percentage, question, comparison | public_marks | 76.0 | False |
| J-en-14 | 9 | compare | first | question | question | public_institution | 77.0 | True |
| J-hi-14 | 7 | alternative | first | action | - | public_institution | 77.0 | True |
| J-hi-14 | 9 | compare | later | question | question | public_institution | 77.0 | True |
| J-hinglish-14 | 9 | compare | first | question | question | public_institution | 77.0 | True |
| J-en-16 | 8 | correct | first | comparison | marks_percentage, comparison | public_marks | 79.0 | False |
| J-hi-16 | 8 | correct | first | marks_percentage, comparison | marks_percentage, comparison | public_marks | 79.0 | False |

## Interpretation

Originally 31 turns failed in 19 journeys. First misses were 10 corrections, seven Hindi referrals and two returns after skipping. Counting later steps yields 12 correction, seven alternative, nine comparison, two year and one pause misses. Some Hindi referrals preceded a second independent ownership problem.

English immediately overwrote the result and lost the exam. Hindi kept the earlier number in conflict. Both lost the comparison. Revised English and Hindi retain the earlier score and exam across interruptions. All 12 unresolved corrections and 12 dependent turns remain scored against immediate replacement. Three newly failing English interruption turns now carry the original number. No resolution turn exists in these scripts. The seven Hindi action misses cleared. Journey 14 in each language still expects the deferred route instead of the next open school question.
