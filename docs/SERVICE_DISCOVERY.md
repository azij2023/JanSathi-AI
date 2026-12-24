# Public scholarship preparation · Step 19.7F

The original website supports a scoped walkthrough for SVMCM higher-secondary preparation in public mode. The case file shows the published cycle, evidence links and missing checks. Current enrollment in the scheme and the application deadline require confirmation at the official portal.

At the baseline, the exact follow-up “Usamedal ye koee scholarship hai yaa nahi” reached generic extraction and the unavailable-knowledge preparation branch. Chrome observed a repeated summary. The preceding typed confirmation was interpreted as a clarification. The public branch now recognizes the confirmation and routes the question to a scholarship intent before the preparation fallback. It asks about domicile, cycle and exam board, supports skipping a question and recomputes comparisons from the latest facts.

## Architecture

- `backend/knowledge/public_scholarships.json` is the versioned, reviewed public record. The loader validates its fields and allowable official hosts.
- `workflow/scholarships.py` handles bounded follow-ups in the existing LangGraph initialize and merge stages. The numeric comparisons reuse the policy operator engine. The catalog has one candidate, so ranking among several schemes, hybrid retrieval, NetworkX projection and complete public policy/document mapping remain future work.
- Conversation state stores bounded jurisdiction, year and board statuses. Save and resume use the existing owned and revision-checked SQLite flow. Current comparisons are derived from facts on read. Expired or missing income certificates are observations.
- Public chat and the case file render the same source card. Numeric comparisons for ₹1,50,000 and the corrected ₹4,20,000 use the reviewed cycle's ordinary ceiling. Board toppers and equivalent exam cases require human review. The report does not convert comparisons into award decisions.

## Reproduce

```powershell
& backend/.venv/Scripts/python.exe evaluation/run_step19_7f.py
py -3.14 evaluation/verify_step19_7f_browser.py chrome
py -3.14 evaluation/verify_step19_7f_browser.py msedge
```

The benchmark artifact records the observed frozen intent, numeric boundary and workflow replay results. Frozen utterances were authored before implementation. The numeric matrix varies marks and annual family income with consistent units. The replays share templates and check observed routing and status. These three populations measure different outcomes and give no representative accuracy estimate. Browser traces use synthetic citizen profiles. Review the source inventory and operating mode guide before extending the catalog.

## Step 19.7F.1 · Citizen case file

Use the [current walkthrough](step19-7f1/README.md) for the updated deadline, confirmation priority, student switches and historical checks. A different year, renewal or unresolved board withholds fresh rows. A daughter inquiry during a son's case pauses the comparison. Start a separate case to enter another profile. Choosing the current student restores the existing profile.

## Step 19.7F.2 · Contextual follow-ups

Try ‘I have my admission receipt but my income certificate is missing’. Then ask about a second son. The case pauses personalized guidance and offers continuing or restarting. A fresh versus renewal question asks for clarification. Student and institution dates remain unconfirmed. [Evidence](step19-7f2/README.md)
