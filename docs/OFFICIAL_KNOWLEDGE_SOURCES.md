# Reviewed public scholarship sources

The public catalog `svmcm-hs-2025-26.1` covers fresh higher-secondary preparation for Swami Vivekananda Merit-cum-Means Scholarship (SVMCM). The Department of Higher Education, Government of West Bengal maintains the portal. The reviewed pages label the 2025 intake as session 2025–26. The catalog records the published opening of 28 November 2025 and leaves the closing date unset. Current application status is unverified. [SVMCM portal](https://svmcm.wb.gov.in/) · [Application schedule](https://svmcm.wb.gov.in/page/application_procedure.php)

| Source section | Use |
|---|---|
| [Guidelines, scope and rates](https://svmcm.wb.gov.in/page/about.php) | Regular Classes XI–XII at West Bengal institutions, ordinary marks floor of 60%, annual family income ceiling of ₹2,50,000, higher-secondary published rate of ₹1,000 per month. Board topper exceptions and concurrent government awards require review. |
| [FAQs](https://svmcm.wb.gov.in/page/faq.php) | West Bengal domicile, ordinary marks and income conditions, previous sanctioned award for renewal. |
| [Application procedure, fresh upload list and edit guidance](https://svmcm.wb.gov.in/page/application_procedure.php) | Registration, form, uploads, submission on the official portal and institutional help. Includes family income certificate format and issuing authorities. |
| [Official contacts](https://svmcm.wb.gov.in/page/contacts.php) | Route unresolved cases to the published helpdesk or relevant directorate. |

The higher-secondary rate table mentions an equivalent examination, while the scope section names specific boards. For an unlisted board or an equivalence question, ask the official helpdesk. A family income certificate substitute was not verified. Applicants should verify the document list and submission route for their year before taking action.

The National Scholarship Portal displays its own academic year. JanSathi links to it as a referral. NMMSS fresh awards start at Class IX, with continuation for prior awardees in later classes. PM-USP CSSS documents college or university entry after Class XII. Neither is a generic fresh Class XI candidate. Minority and other post-matric pathways need separate cycle-specific review. [National Scholarship Portal](https://scholarships.gov.in/) · [Ministry of Education annual report, NMMSS](https://www.education.gov.in/sites/upload_files/mhrd/files/document-reports/MoE_AR_En.pdf#page=59) · [PM-USP CSSS 2025–26 FAQ](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/FAQs_PM_USP2526.pdf#page=1)

Reviewed leads excluded from matching include WBMDFC Aikyashree post-matric, which covers a separate student population, and West Bengal OASIS, which serves separate welfare pathways. The reviewed guidelines and registration material do not establish current application terms or a deadline for the profile in this walkthrough. The app does not solicit category information. [WBMDFC guidelines](https://dev.wbmdfcscholarship.in/main/pdf_view/691727770536.pdf#page=1) · [West Bengal OASIS](https://oasis.gov.in/)

## Refresh

Review public official notices, guidelines, application instructions and contacts for one named cycle. Compare the scheme, authority, dates, jurisdiction, scope and document lists. Record source sections, access date, applicability and unresolved conflicts. If a newer notice supersedes earlier guidance, document the reason. Bump the catalog version, retain the previous version in Git and update independent expected comparisons. Current schema deliberately accepts only unverified application status. Adding date-driven status requires a verified notice and tests for boundary dates and conflicting or missing sources.

Run the schema and source-host validation with `backend/.venv/Scripts/python.exe -m backend.knowledge.public_scholarships`. Validation is local. A reviewer still needs to confirm that linked passages support the statements before releasing changes. Restart the backend after reviewing and replacing the catalog.
