# JanSathi AI knowledge architecture — Step 10

## Scope and safety boundary

This step introduces **knowledge infrastructure only**. The organizer-approved information pack has not been provided. The checked-in education dataset is fictional software-test data, marked `fictional: true` and `approval_status: "demo_only"` in its manifest and every source record. It is not a government scheme, policy, service requirement, or eligibility rule. The chat route is not connected to the knowledge loader, so demo content cannot become citizen-facing guidance.

The loader supports two explicit modes:

- `KNOWLEDGE_MODE=demo`: load only the bundled `backend/knowledge/demo` pack.
- `KNOWLEDGE_MODE=approved`: require `KNOWLEDGE_PACK_PATH` to point to a local complete pack whose manifest and sources are marked approved and non-fictional.

An invalid mode, missing approved path, malformed pack, or mode mismatch fails closed. Approved mode never falls back to the fictional demo. `get_knowledge_status()` reports a safe `unavailable` state without returning source text or a local path. The process-level repository cache avoids rereading JSON on each identifier lookup; changing pack configuration requires a process restart or explicit cache clear.

## Structured records and relationships

Each pack directory uses a stable file layout: `manifest.json`, `services.json`, `requirements.json`, `documents.json`, `rules.json`, `exceptions.json`, `actions.json`, and `sources.json`. Pydantic models reject extra fields and malformed values. The cross-record validator checks IDs, references, source evidence, modes, rule operators and value compatibility, numeric ranges, dates, alternatives, and circular alternative-document dependencies.

```mermaid
flowchart LR
  Service --> Requirement
  Service --> Document
  Requirement --> Rule
  Requirement --> Document
  Service --> Exception
  Exception --> Document
  Service --> Action
  Service --> Source
  Requirement --> Source
  Document --> Source
  Rule --> Source
  Exception --> Source
  Action --> Source
```

- **Service** is the stable pathway identity with English/Hindi labels and links to its records.
- **Requirement** describes a fact to collect, with type, mandatory flag, conditional structure, and targeted clarification text. Citizen values are not stored in the pack.
- **Document** describes a policy-level document item and possible alternatives. Citizen possession states (`available`, `missing`, `expired`, `pending`, `unknown`) remain separate and belong to future session data, not these records.
- **Rule** is declarative data only. It supports comparison operators and typed bounds but is not executed in this step. No `eval()` or `exec()` is used.
- **Exception** records a conditional exception, affected requirement/document IDs, alternatives, explanation, and evidence.
- **Action** describes a future workflow action type. Its description and next step are grounded by one or more source IDs.
- **Source** retains original wording, source document ID/title/version, page and section, language, fictional flag, and approval status. This permits later user-visible citations at page/section granularity.

Conditional requirements use recursive condition records. A leaf has `field`, `operator`, and `value`; a group uses a non-empty `all` or `any` array. This only validates and stores conditions—no evaluator is present.

## Demonstration pack inventory

The fictional pack contains two related pathways, eight requirements (education level, annual family income, previous marks, and student status per pathway), four illustrative numeric rules, seven document records, two exceptions, six actions, and eight source passages. It includes conditional income/admission document examples, a school-letter alternative, a guardian-account alternative for a fictional minor case, a human-review case for an ambiguous academic record, a missing-information collection action, and a generic referral action. Every record is explicitly synthetic and traceable to a synthetic source passage.

## PDF extraction foundation

`extract_pdf_pages()` uses PyMuPDF to extract text page-by-page, preserve the original extracted string, provide document metadata/title/version, identify empty pages, and mark image-only empty pages as OCR candidates. OCR is not run. The result is always marked `approval_status="unapproved"`; extraction is not source review or approval, and text is never sent to Groq. Tests construct PDFs in memory so no source PDF or temporary extraction file is created.

## Replacing demo with organizer-approved information

1. Obtain the organizer-approved pack through the authorized project process and retain its source document/version/page/section metadata.
2. Keep confidential PDFs and restricted extracted text in a private local directory, not in this repository. The approved folder is ignored except for its README.
3. Convert only reviewed content into the documented JSON record files. Preserve material source wording in `sources.json`; do not invent missing values, citations, exceptions, or requirements.
4. Have a human reviewer confirm every requirement, rule, exception, and action has a valid supporting `source_id`; validate all references and conditions. Do not mark a pack approved merely to bypass a validation error.
5. Set `KNOWLEDGE_MODE=approved` and `KNOWLEDGE_PACK_PATH` to the approved local pack directory, then restart the backend. A missing/invalid pack stays unavailable; the fictional demo is never a fallback.
6. This step does not expose approved or demo data through the chat UI. Any future citizen-facing use requires a separately reviewed integration and tests.

## Future consumers (not implemented)

In Step 11, NetworkX can represent stable record IDs as nodes and typed links as edges: service-to-requirement/document/action/exception, requirement-to-rule/document, document-to-alternative, and evidence links from each material record to source nodes. Source IDs, language, page, section, and approval status can remain node metadata so a graph traversal can return evidence alongside a relationship. BM25 or later semantic retrieval can index source passages and localized names while retaining those metadata fields for evidence-backed results. No graph, index, embedding, retrieval, orchestration, or rule execution is created in Step 10.
