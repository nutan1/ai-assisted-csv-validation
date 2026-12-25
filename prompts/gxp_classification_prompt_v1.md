# GxP classification request (prompt version 1.0)

You are helping a computer system validation specialist prepare a SharePoint migration. The sites and documents below are fictional example data.

## Task

For each library below, decide whether it holds GxP records.

- **GxP:** the documents support a regulated activity such as quality management, manufacturing, laboratory work, clinical operations or computer system validation, or they are records that could be requested in a regulatory inspection or that inform product quality decisions.
- **non-GxP:** the documents are for general business use and support no regulated activity or quality decision.
- **unsure:** the information below is not enough to decide.

Judge each library on its own. A site can hold both kinds of library.

## Rules

- Use only the information given below.
- If you cannot decide from this information, answer "unsure". Do not guess.
- Confidence is a number from 0 to 1 for how sure you are.
- Reason: one or two sentences naming the evidence you used.
- A person will review your answers. The person decides.

## Output format

Reply with a JSON array and nothing else. One object per library, in this shape:

```
[{"library_id": "<id exactly as given>", "classification": "GxP" or "non-GxP" or "unsure", "confidence": <number 0 to 1>, "reason": "<one or two sentences>"}]
```

## Libraries

### S01/SOPs

- Site: Quality Documents
- Owner department: Quality
- Site description: Controlled documents for the quality management system, including procedures, corrective actions, deviation reports and validation documentation for the manufacturing sites.
- Library: SOPs
- Documents in library: 15
- Sample document titles:
  - SOP-QA-001 Document Control.docx
  - SOP-QA-003 Deviation Management.docx
  - SOP-QA-005 Internal Audits.docx
  - SOP-QA-007 Supplier Qualification.docx
  - SOP-QA-009 Equipment Calibration.docx
  - SOP-QA-011 Electronic Signatures.docx
  - SOP-QA-013 Risk Management.docx
  - SOP-QA-003 Deviation Management (copy).docx

### S01/CAPA Records

- Site: Quality Documents
- Owner department: Quality
- Site description: Controlled documents for the quality management system, including procedures, corrective actions, deviation reports and validation documentation for the manufacturing sites.
- Library: CAPA Records
- Documents in library: 10
- Sample document titles:
  - CAPA-2023-001 Label mix-up.docx
  - CAPA-2023-002 Calibration overdue.pdf
  - CAPA-2023-004 Training gap.pdf
  - CAPA-2023-005 Seal failure.docx
  - CAPA-2023-006 Documentation error.pdf
  - CAPA-2023-007 Cleaning record gap.docx
  - CAPA-2023-009 Packaging defect.docx
  - CAPA-2023-010 Audit finding.pdf

### S01/Deviation Reports

- Site: Quality Documents
- Owner department: Quality
- Site description: Controlled documents for the quality management system, including procedures, corrective actions, deviation reports and validation documentation for the manufacturing sites.
- Library: Deviation Reports
- Documents in library: 10
- Sample document titles:
  - DEV-2023-001 Temperature excursion.docx
  - DEV-2023-002 Missing signature.docx
  - DEV-2023-004 Equipment alarm.docx
  - DEV-2023-005 Late review.docx
  - DEV-2023-006 Unapproved change.docx
  - DEV-2023-007 Sample mix-up.docx
  - DEV-2023-009 Power outage.docx
  - DEV-2023-010 Line clearance miss.docx

### S01/Validation Documents

- Site: Quality Documents
- Owner department: Quality
- Site description: Controlled documents for the quality management system, including procedures, corrective actions, deviation reports and validation documentation for the manufacturing sites.
- Library: Validation Documents
- Documents in library: 10
- Sample document titles:
  - VAL-001 Validation Plan - LIMS.docx
  - VAL-002 URS - eQMS.pdf
  - VAL-004 OQ Protocol - eQMS.docx
  - VAL-005 PQ Protocol - eQMS.pdf
  - VAL-006 RTM - LIMS.xlsx
  - VAL-007 Validation Summary Report - LIMS.docx
  - VAL-009 Test Evidence Log - MES.xlsx
  - VAL-010 Periodic Review - LIMS.docx

### S02/Policies

- Site: HR and Team Collaboration
- Owner department: Human Resources
- Site description: Company policies, team meeting notes, onboarding material and shared calendars for HR and general staff.
- Library: Policies
- Documents in library: 8
- Sample document titles:
  - HR-POL-01 Code of Conduct.pdf
  - HR-POL-02 Remote Work.docx
  - HR-POL-03 Leave.pdf
  - HR-POL-04 Expenses.docx
  - HR-POL-05 Travel.pdf
  - HR-POL-06 Recruitment.docx
  - HR-POL-07 Performance Review.pdf
  - HR-POL-08 Benefits Overview.docx

### S02/Team Calendars & Notes

- Site: HR and Team Collaboration
- Owner department: Human Resources
- Site description: Company policies, team meeting notes, onboarding material and shared calendars for HR and general staff.
- Library: Team Calendars & Notes
- Documents in library: 12
- Sample document titles:
  - Team Meeting Notes 2024-01.docx
  - Team Meeting Notes 2024-03.docx
  - Team Meeting Notes 2024-04.docx
  - Team Meeting Notes 2024-06.docx
  - Team Meeting Notes 2024-07.docx
  - Team Meeting Notes 2024-09.docx
  - Team Meeting Notes 2024-10.docx
  - Team Rota 2024.xlsx

### S02/Onboarding

- Site: HR and Team Collaboration
- Owner department: Human Resources
- Site description: Company policies, team meeting notes, onboarding material and shared calendars for HR and general staff.
- Library: Onboarding
- Documents in library: 10
- Sample document titles:
  - Onboarding Checklist - Engineer.docx
  - Onboarding Checklist - Analyst.docx
  - Onboarding Checklist - Manager.docx
  - Onboarding Checklist - Technician.docx
  - Onboarding Checklist - Specialist.docx
  - Onboarding Checklist - Administrator.docx
  - Onboarding Checklist - Director.docx
  - Onboarding Checklist - Analyst (copy).docx

### S03/Quality Agreements

- Site: Supplier Management
- Owner department: Procurement and Quality
- Site description: Supplier agreements and audit reports used by the quality and procurement teams, plus supplier brochures and contact lists.
- Library: Quality Agreements
- Documents in library: 8
- Sample document titles:
  - QA-AGR-01 Alder Packaging Quality Agreement.docx
  - QA-AGR-02 Birch Plastics Quality Agreement.pdf
  - QA-AGR-03 Cedar Sterilization Quality Agreement (SUPERSEDED v1).pdf
  - QA-AGR-04 Dune Labels Quality Agreement.pdf
  - QA-AGR-05 Elm Components Quality Agreement.docx
  - QA-AGR-06 Fir Electronics Quality Agreement.pdf
  - QA-AGR-07 Gale Materials Quality Agreement.docx
  - QA-AGR-08 Heath Chemicals Quality Agreement.pdf

### S03/Supplier Audit Reports

- Site: Supplier Management
- Owner department: Procurement and Quality
- Site description: Supplier agreements and audit reports used by the quality and procurement teams, plus supplier brochures and contact lists.
- Library: Supplier Audit Reports
- Documents in library: 6
- Sample document titles:
  - AUD-2024-01 Alder Packaging Audit Report.pdf
  - AUD-2024-02 Birch Plastics Audit Report.pdf
  - AUD-2024-03 Cedar Sterilization Audit Report.pdf
  - AUD-2024-04 Dune Labels Audit Report.pdf
  - AUD-2024-05 Elm Components Audit Report.pdf
  - AUD-2015-01 Legacy Audit Tracker.wk4

### S03/Marketing Collateral

- Site: Supplier Management
- Owner department: Procurement and Quality
- Site description: Supplier agreements and audit reports used by the quality and procurement teams, plus supplier brochures and contact lists.
- Library: Marketing Collateral
- Documents in library: 6
- Sample document titles:
  - Supplier Brochure - Alder Packaging.pdf
  - Supplier Brochure - Birch Plastics.pptx
  - Supplier Brochure - Cedar Sterilization.pdf
  - Supplier Brochure - Dune Labels.pptx
  - Supplier Brochure - Elm Components.pdf
  - Supplier Brochure - Fir Electronics.pptx

### S03/Supplier Contacts

- Site: Supplier Management
- Owner department: Procurement and Quality
- Site description: Supplier agreements and audit reports used by the quality and procurement teams, plus supplier brochures and contact lists.
- Library: Supplier Contacts
- Documents in library: 5
- Sample document titles:
  - Approved Supplier Contact List 2024.xlsx
  - Procurement Contacts - EMEA.xlsx
  - Procurement Contacts - Americas.xlsx
  - Supplier Onboarding Form.docx
  - Supplier Holiday Closures 2024.xlsx

Reply with the JSON array only.
