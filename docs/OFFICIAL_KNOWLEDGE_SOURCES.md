# Reviewed public scholarship sources

## Current public release svmcm-hs-2025-26.4 · 24 December 2026

F.2 rechecked the West Bengal SVMCM fresh higher-secondary 2025–26 sources. The [homepage notice](https://svmcm.wb.gov.in/) and [application procedure](https://svmcm.wb.gov.in/page/application_procedure.php) could not be retrieved directly on this pass. The indexed procedure was three months old. It cannot corroborate or disprove the later reopening notice recorded in .2. The release retains the historical opening and explicitly withholds the student closing date. The institution verification date, renewal window and current availability remain unknown. No new year is inferred.

The [scope](https://svmcm.wb.gov.in/page/about.php) and [FAQ](https://svmcm.wb.gov.in/page/faq.php) returned indexed material only. Prior reviewed ordinary historical conditions remain unchanged. The [contacts page](https://svmcm.wb.gov.in/page/contacts.php) was directly readable, including the Directorate of School Education. Refer uncertainty there or to the school. The .3 version is reserved in an existing isolated change test. The .4 digest pins the new nullable closing date. Follow the release checklist below before restoring any date.

## Historical public release svmcm-hs-2025-26.2 · superseded deadline evidence

All state rows below use the SVMCM portal of the Department of Higher Education, Government of West Bengal. They apply only to historical 2025–26 regular higher-secondary fresh preparation. General guidance and undated pages require reconfirmation for any other cycle. The prior .1 record left the closing date unset. The reopening notice and fresh schedule now agree on a past student deadline. Neither a current window nor an institution deadline was established.

| Source ID and official section | Evidence used | Review status and limit |
|---|---|---|
| [portal](https://svmcm.wb.gov.in/) · fresh reopening notice | 2025–26 fresh student applications through 18 December 2026 | Historical notice, current availability unverified |
| [application](https://svmcm.wb.gov.in/page/application_procedure.php) · schedule, Fresh 2025 and steps 1–4 | Published opening 28 November 2025, closing 18 December 2026. Register, complete form, upload, review and submit on official site. | Historical verified schedule. No extrapolation to institution or renewal. |
| [application](https://svmcm.wb.gov.in/page/application_procedure.php) · fresh uploads and income format | Both sides of Madhyamik and last examination marksheets, admission receipt, income certificate, domicile proof and first passbook page. School head declaration if qualifying year differs from 2025. | Published list, conditional declaration separate. Ask school if records coincide. No verified substitute or document inspection here. |
| [guidelines](https://svmcm.wb.gov.in/page/about.php) · scope, DSE HS table, concurrent awards and topper provisions | Regular XI–XII at a West Bengal institution. Ordinary Class 10 minimum 60%, annual family ceiling ₹2,50,000 and schedule rate ₹1,000/month. | Published general reference. Refer exceptions, study gaps, other scholarships, institutional and equivalence questions for individual review. |
| [faq](https://svmcm.wb.gov.in/page/faq.php) · criteria | West Bengal domicile prompt, distinct from school location | Official indexed excerpt only. Direct FAQ retrieval failed. Confirm with school, no automatic decision. |
| [help](https://svmcm.wb.gov.in/page/contacts.php) · Directorate of School Education and support | Official helpdesk for unresolved questions | Contact destination verified, no contact attempted |
| [national_referral](https://scholarships.gov.in/) · National Scholarship Portal student services | Government of India portal, separate from state route, no cycle asserted | Referral destination only, no candidate or alternative award verified |

The higher-secondary rate table mentions an equivalent examination, while the scope section names specific boards. For an unlisted board or an equivalence question, ask the official helpdesk. A family income certificate substitute was not verified. Applicants should verify the document list and submission route for their year before taking action.

The National Scholarship Portal displays its own academic year. JanSathi links to it as a referral. NMMSS fresh awards start at Class IX, with continuation for prior awardees in later classes. PM-USP CSSS documents college or university entry after Class XII. Neither is a generic fresh Class XI candidate. Minority and other post-matric pathways need separate cycle-specific review. [National Scholarship Portal](https://scholarships.gov.in/) · [Ministry of Education annual report, NMMSS](https://www.education.gov.in/sites/upload_files/mhrd/files/document-reports/MoE_AR_En.pdf#page=59) · [PM-USP CSSS 2025–26 FAQ](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/FAQs_PM_USP2526.pdf#page=1)

Reviewed leads excluded from matching include WBMDFC Aikyashree post-matric, which covers a separate student population, and West Bengal OASIS, which serves separate welfare pathways. The reviewed guidelines and registration material do not establish current application terms or a deadline for the profile in this walkthrough. The app does not solicit category information. [WBMDFC guidelines](https://dev.wbmdfcscholarship.in/main/pdf_view/691727770536.pdf#page=1) · [West Bengal OASIS](https://oasis.gov.in/)

## Refresh

Review public official notices, guidelines, application instructions and contacts for one named cycle. Compare the scheme, authority, dates, jurisdiction, scope and document lists. Record source sections, access date, applicability and unresolved conflicts. If a newer notice supersedes earlier guidance, document the reason. Bump the catalog version, retain the previous version in Git and update independent expected comparisons. Current schema deliberately accepts only unverified application status. Adding date-driven status requires a verified notice and tests for boundary dates and conflicting or missing sources.

Run the schema and source-host validation with `backend/.venv/Scripts/python.exe -m backend.knowledge.public_scholarships`. Validation is local. A reviewer still needs to confirm that linked passages support the statements before releasing changes. Restart the backend after reviewing and replacing the catalog.

### F.1 release checklist

1. Reopen the notice, schedule, guidelines, upload list, FAQ and contacts on their official hosts. Compare academic years, fresh and renewal, student and institution dates independently. Record failed access, conflicting text and exceptions above. Withhold uncertain claims.
2. Check every translated sentence, operator, document condition and destination. Update the JSON, scope gates, labels and version together. Recompute the pinned digest only after review with the command below. The pin detects unexpected file changes. It does not validate policy accuracy.
3. Run the [F.1 checks](step19-7f1/README.md) including stale actions, missing catalog, restart and multilingual PDF. Inspect exclusions before publishing. Recheck on each notice or release and before offering another cycle.

```powershell
& $py -c "from pathlib import Path; import hashlib; print(hashlib.sha256(Path('backend/knowledge/public_scholarships.json').read_bytes().replace(b'\r\n',b'\n')).hexdigest())"
```
