# Intended Use and Risk Assessment: AI-Assisted Validation Tools

**Status:** Draft v0.1 (proof-of-concept, synthetic data only)
**Approach:** Risk-based, in the spirit of FDA Computer Software Assurance and GAMP 5. The tools here support validation work. They are not themselves part of a production GxP system, but they are treated as if they could influence GxP decisions, so they are assessed first.

## 1. Intended use

| Tool | Does | Does not |
|---|---|---|
| Reconciliation script | Compares source and target inventories: counts, metadata, versions, permissions, content hashes. Lists every difference. | Fix, delete, restore or change any record. |
| Duplicate and stale file finder | Flags identical-content files and files marked superseded or untouched for a long time. | Delete or archive anything. |
| GxP classifier (LLM) | Proposes GxP or non-GxP for each site and library, with a reason and a confidence score. | Decide scope. A person always makes the final call. |
| RTM and test case drafter (LLM) | Drafts a traceability matrix and test cases from a URS. | Assign final risk ratings, approve scripts or execute tests. |
| Deviation drafter (LLM) | Drafts a description and possible cause from a reconciliation exception. | Assess impact, choose corrective action or close a deviation. |

**Users:** validation specialists, with QA review.
**Data:** synthetic only in this repository. Any real use would require an approved environment, data masking and a formal assessment of the model supplier.

## 2. Out of scope

- Electronic signatures and approvals (always human)
- Any decision on patient safety, product quality or data integrity impact
- Writing to, deleting from or modifying any source or target system
- Use on real GxP data

## 3. Risk assessment

Scale: Severity (H/M/L) x Likelihood (H/M/L) gives the initial risk. Controls reduce likelihood or improve detection. Residual risk is what remains.

| ID | Failure mode | Effect | Sev | Lik | Initial | Controls | Residual |
|---|---|---|---|---|---|---|---|
| R1 | Classifier labels a GxP site as non-GxP | Site left out of validation scope. Regulated records unvalidated. | H | M | **High** | Human reviews every classification, and every non-GxP result gets a second look. Confidence threshold. Accuracy measured against the answer key before use. | Low |
| R2 | Reconciliation misses a real difference | Data integrity defect passes unnoticed | H | L | **Medium** | Deterministic rules, not AI. Tested against 10 planted issues. Edge cases tested. | Low |
| R3 | Reconciliation reports a false difference | Wasted effort | L | M | Low | Human reviews exceptions. | Low |
| R4 | LLM invents a requirement or test that does not match the URS | Misleading traceability | M | M | **Medium** | Every draft reviewed by a person. Drafts carry the URS reference. Gap check by rule. | Low |
| R5 | LLM output varies between runs or model versions | Results cannot be reproduced | M | M | **Medium** | Record model, version, prompt and settings. Fixed prompts under version control. Re-test on any change. | Low |
| R6 | Reviewer accepts AI output without real review (automation bias) | Errors approved | H | M | **High** | Log each AI suggestion next to the human decision. Track acceptance rate. Include seeded errors in review exercises. | Medium |
| R7 | Confidential data sent to an external model | Confidentiality breach | H | L | **Medium** | Synthetic data only here. Masking and approved environment required for any real use. | Low |
| R8 | AI tool silently deletes or changes a record | Loss of regulated data | H | L | **Medium** | Tools are read-only by design. Nothing in the code writes to source or target. | Low |
| R9 | Draft deviation understates severity | Deviation under-prioritised | H | M | **High** | Severity assigned by a person. AI text is a draft only. | Low |

R6 is the risk to watch most closely. It remains **Medium** after controls, because it depends on how people behave, not on code.

## 4. Acceptance criteria (set before testing)

| Tool | Criterion |
|---|---|
| Reconciliation script | Detects all 7 source-to-target planted issues (ISS-01 to ISS-07). No unchanged document flagged. |
| Duplicate and stale finder | Detects all 3 source-only planted issues (ISS-08 to ISS-10). |
| GxP classifier | Correct on all clear library-level cases. The mixed site is correctly flagged for human decision. Any miss on a GxP library is a failure of the criterion, regardless of overall accuracy. |
| RTM and test drafter | Every URS requirement appears in the RTM. All drafts are reviewed. The percentage corrected is measured and reported. |

Setting the criteria first prevents me from adjusting the bar after seeing the results.

## 5. Planned verification

| Item | Evidence | Phase |
|---|---|---|
| Reconciliation | 35 automated tests, a mutation check, and a run against the synthetic data compared to `answer_key.csv` (`evaluation/phase1_results.md`) | 1 |
| Classifier | Accuracy table against `site_classification_key.csv` and `library_classification_key.csv`, with failures listed | 2 |
| RTM drafter | Coverage check and correction log | 3 |
| Human review log | Sample log showing AI suggestion vs decision | 4 |
| Summary | Validation summary report for the toolset | 5 |

## 6. Traceability to GAMP 5 and CSA thinking

- **Risk-based effort:** deterministic reconciliation gets thorough testing because a miss is costly. Low-risk drafting aids get lighter, review-based assurance.
- **Critical thinking over documentation volume:** documents here exist because they change a decision, not to fill a template.
- **Supplier and model control:** model name, version and settings are recorded for every LLM run.
- **ALCOA+ for the tool's own records:** each suggestion is attributable (which model, which prompt), contemporaneous (timestamped) and retained.

## 7. Known limitations

- The data set is small and artificial. Results show the method works, not that it scales.
- This assessment was written by one person and has not been through independent QA review.
- It is a learning exercise and not a substitute for a company's own validation procedures.
