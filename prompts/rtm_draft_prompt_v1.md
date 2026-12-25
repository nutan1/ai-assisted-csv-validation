# RTM drafting request (prompt version 1.0)

You are helping a computer system validation specialist work on a traceability matrix for a SharePoint Online migration. The requirements below are fictional example data.

## Task

1. For each requirement, suggest a risk level.
2. For each requirement, draft test cases.
3. Review the requirements as a set and report duplicates, contradictions and gaps.

## Risk levels

- **High:** a failure could affect patient safety, product quality or the integrity of GxP records, for example records that are lost, altered or unattributable, or unauthorised access to regulated records.
- **Medium:** supports a GxP process, but a failure would be noticed and could be corrected without harming records.
- **Low:** convenience or comfort, with no effect on GxP records or product quality.

## Testing approach (computer software assurance)

- **scripted:** written steps with an expected result, used for higher-risk requirements.
- **unscripted:** a short exploratory charter for lower-risk requirements. Still give an expected result.

## Rules

- Give 1 to 3 test cases per requirement, with 3 to 6 short steps each.
- Every test case needs an expected result that someone could check.
- If a requirement cannot be tested as written, give no test cases for it and report it in `urs_issues` as `ambiguity`.
- In `urs_issues`, report duplicates, contradictions, ambiguities and gaps. Name the requirement IDs involved. Report only what you actually find. An empty list is acceptable.
- Use only the information given. Give each risk reason in one sentence.
- A person will review everything. The person decides each risk level and approves every test.

## Output format

Reply with one JSON object and nothing else, in this shape:

```
{"requirements": [{"req_id": "<id exactly as given>", "risk": "High" or "Medium" or "Low", "risk_reason": "<one sentence>", "test_cases": [{"title": "<short title>", "type": "scripted" or "unscripted", "steps": ["<step>", "<step>"], "expected_result": "<what you should see>"}]}],
 "urs_issues": [{"type": "duplicate" or "contradiction" or "ambiguity" or "gap" or "other", "req_ids": ["<id>", "<id>"], "detail": "<one or two sentences>"}]}
```

Include every requirement exactly once.

## Requirements

### URS-001 (Document management)

The system shall allow authorised users to upload controlled documents to a GxP library.

### URS-002 (Document management)

The system shall require document type, document owner and effective date to be entered before a document can be saved to a GxP library.

### URS-003 (Version control)

The system shall maintain the version history of every document and prevent standard users from deleting previous versions.

### URS-004 (Audit trail)

The system shall keep an audit trail that records the user, the date and time, and the action for every creation, modification and deletion of a document.

### URS-005 (Performance)

The system shall be fast when users open documents.

### URS-006 (Usability)

The system shall be user-friendly.

### URS-007 (Security)

The system shall restrict access to each GxP library to users who belong to an approved access group.

### URS-008 (Electronic signature)

The system shall capture the signer's name, the date and time, and the meaning of the signature (review or approval) each time a document is electronically signed.

### URS-009 (Data migration)

The system shall retain the metadata and version history of every document migrated from the on-premises sites, with no document lost or altered.

### URS-010 (Search)

The system shall allow users to search documents by title, document type and owner.

### URS-011 (Scalability)

The system shall be scalable to support future business needs.

### URS-012 (Version control)

The system shall keep every earlier version of a document and stop standard users from removing them.

### URS-013 (Document management)

The system shall allow users to permanently delete any version of a document.

### URS-014 (Reporting)

The system shall display the approval status of each document, shall notify the document owner by email when approval is complete and shall produce a monthly report of documents awaiting approval.

### URS-015 (Notifications)

The system should notify reviewers by email when a document is assigned to them.

### URS-016 (Document management)

The system shall support the file types used in the quality system (PDF, DOCX, XLSX, etc.).

### URS-017 (Document management)

The system shall allow authorised users to upload controlled documents into a GxP library.

Reply with the JSON object only.
