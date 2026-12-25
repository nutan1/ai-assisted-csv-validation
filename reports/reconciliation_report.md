# Reconciliation report

Tool version 1.0. Deterministic rules only. No AI was used to produce this report.

| Input | SHA-256 (first 12) |
|---|---|
| source_inventory.csv | `b2eb06b11020` |
| target_inventory.csv | `2b86403b905f` |
| migration_log.csv | `316b7d82f3ef` |

Source documents: **100**. Target documents: **98**. Documents with at least one source-to-target difference: **7**. Migration log warnings (informational, not findings): 3.

## Findings by severity

| Severity | Count |
|---|---|
| critical | 3 |
| major | 3 |
| minor | 4 |

## Findings by type

| Type | Count |
|---|---|
| content_hash_mismatch | 1 |
| duplicate_file | 2 |
| missing_document | 1 |
| modified_by_overwritten | 1 |
| permission_mismatch | 1 |
| stale_superseded_document | 1 |
| timezone_date_shift | 1 |
| unsupported_file_type | 1 |
| version_history_lost | 1 |

## All findings

A person reviews every row. Fill in the review columns in `reconciliation_findings.csv`. The tool does not change, delete or restore anything.

| ID | Severity | Type | Documents | Detail |
|---|---|---|---|---|
| F-001 | major | version_history_lost | SOP-QA-007 Supplier Qualification.docx | Source version 5, target version 1. |
| F-002 | critical | missing_document | CAPA-2023-005 Seal failure.docx | No migration log entry for this document, and it is absent from the target. |
| F-003 | major | modified_by_overwritten | DEV-2023-003 Wrong batch label.docx | Replaced by the migration account 'svc-migration'. |
| F-004 | major | timezone_date_shift | VAL-006 RTM - LIMS.xlsx | created_date moved -5 hours (the calendar day changed). Looks like a time zone shift. |
| F-005 | critical | content_hash_mismatch | VAL-009 Test Evidence Log - MES.xlsx | Content hash differs. Size 3212 KB to 1606 KB. |
| F-006 | critical | permission_mismatch | QA-AGR-02 Birch Plastics Quality Agreement.pdf | Permission group differs between source and target. |
| F-007 | minor | unsupported_file_type | AUD-2015-01 Legacy Audit Tracker.wk4 | Log: Unsupported file type .wk4. Item skipped. |
| F-008 | minor | duplicate_file | SOP-QA-003 Deviation Management.docx<br>SOP-QA-003 Deviation Management (copy).docx | 2 documents share identical content. |
| F-009 | minor | duplicate_file | Onboarding Checklist - Analyst.docx<br>Onboarding Checklist - Analyst (copy).docx | 2 documents share identical content. |
| F-010 | minor | stale_superseded_document | QA-AGR-03 Cedar Sterilization Quality Agreement (SUPERSEDED v1).pdf | File name contains the marker 'superseded'. Last modified 2017-04-02T14:30:00Z. |
