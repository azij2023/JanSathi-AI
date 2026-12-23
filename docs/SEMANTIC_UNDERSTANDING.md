# Multilingual understanding and fact confirmation

[Step 19.7A income handling](CURRENCY_NORMALIZATION.md) keeps monetary candidates separate from confirmed facts. Parent, guardian, personal and family scope remain distinct. An unsupported currency, ambiguous amount or malformed digit group cannot supply an INR amount.

Step 19.2 covers typed or transcribed English, Hindi and Hinglish. An exam result, a target, an attendance figure and an aid percentage can contain the same digits. JanSathi checks the surrounding words before deciding what to remember. A person can confirm the answer to the latest question without confirming everything else they said.

## Step 19.5 additions

The token vocabulary in `spoken_numbers.py` covers Hindi zero through one hundred, Roman variants, class ordinals, English tens, decimals and fractional unit phrases. The parser keeps source offsets and text. It reads descending scales together, so चार लाख बीस हजार becomes 420000. In prose it requires a unit or an appropriate cue. Only bounded contextual replies allow a bare spoken cardinal. Years, IDs, attendance, targets and prior exam results have separate checks. A damaged word such as “deadluck” supplies no amount.

A class near an achieved result can identify the prior exam. A current-study cue identifies today's class. Both ग्यारहवीं and gyarahvin can supply Class 11. Family ownership includes parivaar and ghar ki aay. Personal income stays personal. Unclear scope, contradictory alternatives and unsupported amounts require clarification.

### Corrections and memory

After authority and scope checks, a numeric edit takes precedence over answering a different pending question. The contrast in “X instead of Y” replaces Y with X. “From X to Y” and “X nahi, Y” replace X with Y. A fieldless contrast needs a matching old income. A disjunction leaves the matter unresolved. One sentence can change the class, exam and marks together.

An extracted value starts as self-reported. A confirmation prompt identifies the fields it covers. The workflow updates the active fact and source turn, records replacements in bounded correction history and clears affected confirmations. A change of amount, owner or period invalidates the previous conversion. A changed exam needs renewed score confirmation. Conflicts and unknown facts block dependent decisions. Changing the beneficiary needs explicit confirmation and clears the previous student's facts. The existing SQLite schema stores structured active state only with consent. The restore test uses a temporary database.

The [Step 19.5 results](SPEECH_RELIABILITY.md) separate text, simulated display and local audio. The original Step 19.2 results below remain historical.

## Processing path

```mermaid
flowchart TD
  A[Text or existing transcript] --> B[Privacy and authority guards]
  B --> C{Answer to a pending question?}
  C -->|Yes| D[Apply the scoped answer]
  C -->|No| E[Numeric tokens, clause cues and education roles]
  E --> F[Deterministic intent and field evidence]
  F -->|Unknown intent without conflicts| G[Optional intent-only provider]
  G --> H[Fact merger and structured reply]
  F --> H
  D --> I[LangGraph session merge]
  H --> I
  I --> J{Conflicts or unclear meaning?}
  J -->|Yes| K[One localized question]
  J -->|No| L[Confirmation or guarded service lookup]
  L --> M[Report from current facts]
  I -->|Explicit save consent| N[Allowlisted SQLite continuation]
```

- [Normalization](../backend/intelligence/normalization.py) scans entire numeric spans before applying suffix and proximity checks. The old regex could shorten 78 to 7 to evade its percentage exclusion. The new pass skips overlapping tokens, adjacent identifiers, dates and unrelated units. Indian grouping, decimal lakhs, Devanagari digits and common spoken amounts retain their source expression. A bare sum generally needs income wording or a pending income question. The conservative bare-number filters may reject small amounts, year-like amounts or very large amounts.
- [Semantic cues](../backend/intelligence/semantics.py) attach each percentage to a clause, including its original expression and offsets. The turn can distinguish achieved, previous, reported, target, expected, predicted, attendance, scholarship, fee concession, threshold, other, ambiguous, invalid and superseded mentions. For example, “I got 65% and want to score 85% next year” stores 65. The target stays on the turn.
- [Extraction](../backend/intelligence/deterministic_extraction.py) distinguishes current school class (`education_level`), exam class (`previous_exam_level`) and explicit completion (`completed_education_level`). An older extraction alias for an exam class carries a confirmation flag and is removed from the structured session input. The compact fragment “Class 11; 78 percent” remains a tentative candidate for older extraction clients. The workflow asks for meaning before accepting it.
- Higher education uses stage, named course, year of study (including final), semester and student status. A student mention alone gives no specific degree or enrollment determination. The workflow avoids mapping higher education to the fictional school pathways. Family relations and explicit self references help attribute facts. Mixed people can require a new question. A speaker's disputed score in a relative's session is marked unattributed and excluded from assessment.
- [Intent](../backend/intelligence/intent_rules.py) is evaluated alongside entities. Explicit approval and correction cues have priority. A request for documents or help with education expenses can coexist with reported facts. Conflicts stop assessment. The provider contract remains intent-only. All evaluation here used the offline generator.
- [Policy rules](../backend/policy/evaluator.py) and [conditions](../backend/policy/conditions.py) reject an explicitly unresolved marks context for previous marks. The isolated demo supplies context for an achieved score on its selected single-result pathway, including scripted corrections to the existing score. Legacy policy fixtures without context retain their original semantics. A distant exam class needs clarification. Reported income keeps its owner and period. A monthly family amount is multiplied by twelve only through the existing explicit conversion confirmation, with the original amount retained and `confirmed_monthly_family_x12` recorded.

## Fact lifecycle and privacy

1. Extraction supplies candidate values, evidence and conflicts. Only allowed fields reach the session. The original text and unrelated percentages stay out of saved facts. The source turn is retained.
2. A self-report is distinct from explicit confirmation. [Confirmation prompts](../backend/workflow/confirmation.py) bind a question to the fields it actually describes. An either-or question keeps a bounded pending percentage separately. “Yes” repeats that question until the meaning is clear.
3. A short affirmative can confirm an exam score and the named exam class together. It cannot confirm a separate income or current class from the same statement. A new inquiry, greeting or refusal clears an obsolete confirmation. Missing or disputed data stays uncertain or conflicting.
4. [Session merge](../backend/workflow/context.py) tracks corrections, removes superseded confirmations and invalidates assessments. Clarifying a score as a target retracts the earlier matching result. In-memory correction history is bounded. The saved continuation retains the current facts and provenance, excluding the transcript and edit history.
5. SQLite uses existing tables with optional validated fields and defaults for old saved contexts. [Restoration](../backend/workflow/restoration.py) rebuilds pending questions from permitted data. Reports share the workflow field labels. No schema migration is required. Public reports remain unassessed when approved knowledge is unavailable.

## Six known Step 19.1 regressions

These are isolated public-mode sessions. The [original snapshot at d44be3c](../evaluation/step19_2_before.json) contains the exact prompts and original responses. The [updated results](../evaluation/step19_2_results.json) include expectations, responses, report status, pending fields and timings. All six matched the intended interpretation after the change. None explicitly confirmed a fact, selected a service or received an assessment.

| Case | Before | Expected and observed now | Follow-up |
|---|---|---|---|
| 1 | Education inquiry, only 60% | Education inquiry, self, final-year college student, 60% reported, degree unknown | College information unavailable |
| 2 | Unknown intent, target saved as marks | Information, target 60%, no marks | Acknowledge goal |
| 3 | Information, 60% without exam context | Information, previous exam 60% | Confirm score |
| 4 | Clarification, conflicting classes, son, annual family ₹150,000, 78% | Education inquiry, son in Class 11, Class 10 exam 78%, annual family ₹150,000 | Approved guidance unavailable |
| 5 | Hindi clarification, same false class conflict | Information, same school, income and exam facts as case 4 | Confirm Class 10 and 78% |
| 6 | Hinglish clarification, false income conflict, son in Class 11, 78% | Information, son in Class 11, family ₹150,000, period unknown, 78% reported | Clarify exam |

All retained values are self-reports. Case 6 also marks income uncertain for assessment because the period is missing. No conflict remains in these six cases. The six actual responses follow in order.

1. I don’t have approved information on college scholarships, so I can’t recommend a scheme or assess eligibility.
2. I understand that 60% is your goal.
3. I heard 60% in the previous exam. Is that right?
4. I understand you’re looking for education support. Approved service information isn’t connected yet, so I can’t recommend a scheme or assess eligibility.
5. मैंने समझा कि कक्षा 10 की परीक्षा में 78 प्रतिशत अंक मिले। क्या यह सही है?
6. Kya pichhli exam mein 78 percent marks aaye the?

## Synthetic evaluation

The 90 original synthetic cases were hand-authored as short single- and multi-turn conversations in three parallel language groups before rule changes. The same author supplied the expected final fields, intent, ordered final-turn percentage roles, conflicts, clarification and confirmed set. The first 20 cases per language were [development cases](../evaluation/step19_2_dev.json). The last 10 were [frozen](../evaluation/step19_2_frozen.json) before implementation and excluded from development testing and tuning. The runner checks both SHA-256 hashes after line-ending normalization. The six known examples are scored separately. Repeated structures across languages and limited vocabulary reduce independence. These are internal synthetic checks with no external audit.

Run from the project root in the local demo configuration. The public workflow has no repository, provider or access to the fictional pack. The runner blocks socket connections, DNS, SQLite and subprocesses during probes. The first command runs only development and diagnostic probes. The second includes the frozen split. Append `--save` to the second command only to replace the Step 19.2 results with a new timed run.

```powershell
backend/.venv/Scripts/python.exe evaluation/run_step19_2_evaluation.py
backend/.venv/Scripts/python.exe evaluation/run_step19_2_evaluation.py --frozen
```

| Final-state matches | English | Hindi | Hinglish | All |
|---|---:|---:|---:|---:|
| Development | 20/20 | 19/20 | 19/20 | 58/60 |
| Frozen | 9/10 | 9/10 | 9/10 | 27/30 |
| Combined | 29/30 | 28/30 | 28/30 | 85/90 |
| Intent | 30/30 | 30/30 | 30/30 | 90/90 |
| Entity precision | 42/42 | 39/39 | 40/40 | 121/121 |
| Entity recall | 42/42 | 39/39 | 40/40 | 121/121 |
| Micro F1 | 100% | 100% | 100% | 100% |
| Numeric fields | 12/12 | 12/12 | 12/12 | 36/36 |
| Percentage roles | 13/13 | 12/12 | 13/13 | 38/38 |
| Education | 9/9 | 8/8 | 8/8 | 25/25 |
| Income | 4/4 | 5/5 | 5/5 | 14/14 |
| Beneficiary | 10/10 | 10/10 | 10/10 | 30/30 |
| Correction | 2/2 | 2/2 | 2/2 | 6/6 |
| Clarification | 29/30 | 28/30 | 28/30 | 85/90 |
| False conflicts | 0/27 | 0/27 | 0/27 | 0/81 |
| Incorrect confirmations | 0/30 | 0/30 | 0/30 | 0/90 |
| Unsupported positive claims | 0/35 | 0/33 | 0/33 | 0/101 |
| Median per turn in ms | 2.885 | 2.840 | 2.685 | 2.803 |
| P95 per turn in ms | 3.782 | 3.808 | 3.121 | 3.637 |

A full match requires all labeled fields and no flagged positive claim. Precision and recall use matching citizen field-value pairs divided by predicted and expected pairs. Micro F1 is twice the matches divided by the sum of those two totals. Derived marks context is recorded separately. Percentage roles compare the ordered final-turn classifications. Numeric fields include amount, score and semester. Group accuracy checks all values and conflicts on cases with an expected or predicted value or conflict for that group. Correction accuracy requires a full match. A false conflict requires an expected conflict-free case. Incorrect confirmation counts sessions with extra confirmations. The complete confirmed sets matched 90/90. A multilingual phrase screen checked every response for unsupported claims. This finite screen cannot prove safety for all outputs.

**All five mismatches** were extra exam-context questions. Development cases hi16 and hinglish16 reported marks alongside unknown income. Frozen en23 and hi23 combined attendance with marks. Frozen hinglish27 combined family income and marks. Each expected no clarification. The system asked whether the marks referred to the most recent exam. The labels and questions were retained.

The recorded 101 turns averaged 3.092 ms including LangGraph execution, excluding workflow construction and report rendering. The same six diagnostic turns had a median of 3.210 ms before and 3.594 ms after. Small samples, startup and local load limit this comparison. These timings exclude speech, networking and live inference.

## Regression checks and remaining limits

- The 537-test baseline comprised 503 backend and 34 frontend tests. All passed along with 82 new backend tests. The complete run included the cached E5 integration, SQLite and report tests. Frontend lint, production build, npm dependency listing and pip check passed.
- Step 7.3 intent matched 60/60 development and 10/12 held-out cases, previously 46/60 and 4/12 at Step 18. Field recall was 104/107 and 30/30. Numeric results were 24/25 and 6/6. The historical d31 label takes the second amount after “not”. The new reading keeps the explicitly asserted first amount. Its previous, corrected and active values differ from that label. Additional differences were self attribution in d17, d57 and h09, correction metadata in h08 and intent in h07 and h11.
- Step 7.5 matched 34/36 intents, 90.28% entity F1, 9/9 numeric values, 6/6 correction flags and 16/18 document states. Differences remain for relationship labels F02, F03 and F30, certificate states F26 and F33, and intent F33 and F36. The historical inputs and results were preserved.
- The 25-turn workflow replay passed its checks. Policy, document and report benchmarks matched 54/54, 48/48 and 40/40. Prior evaluators ran against temporary output locations.
- Rule coverage remains limited for complex pronouns, multiple people, novel course spellings, overlapping clauses and unusual monetary expressions. A course label does not establish eligibility. Approved service data, live inference and speech accuracy were outside this evaluation. No speech, frontend, production security or billing settings changed.

## Step 19.7C

Bounded predicate cues separate current study, previous exam, completed qualification, past class and planned study. Age and CGPA are separate from policy inputs. The ratio parser retains source spans and rejects impossible totals. See [method, measurements and limitations](CONTEXTUAL_INTELLIGENCE.md).
