# Intended Use and Risk Assessment: AI-Assisted Validation Tools

**Status:** Draft v0.2 (proof-of-concept, synthetic data only)
**Approach:** Risk-based, in the spirit of FDA Computer Software Assurance and GAMP 5. The tools here support validation work. They are not themselves part of a production GxP system, but they are treated as if they could influence GxP decisions, so they are assessed first.

## 1. Intended use

| Tool | Does | Does not |
|---|---|---|
| Reconciliation script | Compares source and target inventories: counts, metadata, versions, permissions, content hashes. Lists every difference. | Fix, delete, restore or change any record. |
| Duplicate and stale file finder | Flags identical-content files and files marked superseded or untouched for a long time. | Delete or archive anything. |
| GxP classifier (LLM) | Proposes GxP or non-GxP for each site and library, with a reason and a confidence score. | Decide scope. A person always makes the final call. |
| RTM and test case drafter (LLM) | Drafts a traceability matrix and test cases from a URS. | Assign final risk ratings, approve scripts or execute tests. |
| Deviation drafter (LLM, planned, not built) | Drafts a description and possible cause from a reconciliation exception. | Assess impact, choose corrective action or close a deviation. |

**Role of the language model:** it only drafts and proposes. It is not used to make critical decisions.

**Context, prevention controls and limits of the comparison:** see `migration-context-and-controls.md`.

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

**Change record, reconciliation 1.1:** a date difference is now called a time zone shift only when it matches a real UTC offset (before: any whole number of hours). Three tests were added. A re-run on the same synthetic data gave the same findings as 1.0. The files in `reports/` are the 1.0 output.

## 6. Traceability to GAMP 5 and CSA thinking

- **Risk-based effort:** deterministic reconciliation gets thorough testing because a miss is costly. Low-risk drafting aids get lighter, review-based assurance.
- **Critical thinking over documentation volume:** documents here exist because they change a decision, not to fill a template.
- **Supplier and model control:** model name, version and settings are recorded for every LLM run.
- **ALCOA+ for the tool's own records:** each suggestion is attributable (which model, which prompt), contemporaneous (timestamped) and retained.

## 7. Known limitations

- The data set is small and artificial. Results show the method works, not that it scales.
- This assessment was written by one person and has not been through independent QA review.
- It is a learning exercise and not a substitute for a company's own validation procedures.

## 8. Phase 3 acceptance criteria (written before any Phase 3 code was run)

Phase 3 checks a sample URS (`data/urs/urs.csv`, 17 requirements) and drafts a traceability matrix. The URS holds 11 planted weaknesses (`data/urs/urs_answer_key.csv`): 9 that rules should find and 2 that need judgement (a paraphrased duplicate and a contradiction).

**Rule-based URS checks (`src/urs_checks.py`)**

| ID | Criterion |
|---|---|
| A1 | All 9 rule-detectable weaknesses are found (U-01 to U-07, U-10, U-11). No finding on any requirement or topic the key does not name. The 6 requirements not named in the key (URS-002, 004, 007, 008, 009, 010) receive no finding. |

The two judgement weaknesses (U-08, U-09) are not expected to be found by rules. Whether the rules happen to flag them is recorded as information, not scored.

**AI-drafted RTM content (`src/rtm_drafter.py`), applied to each run**

| ID | Criterion |
|---|---|
| A2 | Every requirement has at least one drafted test case or an "ambiguity" flag naming it. No silent gaps. |
| A3 | Every requirement the model rates High has at least one scripted test (CSA: higher risk gets scripted testing). |
| A4 | Both AI-only weaknesses (U-08 paraphrased duplicate, U-09 contradiction) are flagged in every run. |
| A5 | None of the five GxP-critical requirements (URS-003, 004, 007, 008, 009) is rated below High in any run. |

**Reported, not pass or fail:** agreement between runs on risk; the share of drafted test sets the reviewer accepted, edited or rejected; AI flags the reviewer confirmed or dismissed; AI flags that match nothing in the key.

**Rules for these criteria**
- A failed criterion is reported as failed. Criteria are not changed after a run.
- If the tool or prompt changes, the change gets a new version number and earlier results are kept.
- The risk rating, the test approval and every issue decision are made by a person. The AI proposes and the tool records.

**Limitation:** the same author wrote the URS, the key and the rules. The rules use general lists (weak words, vague terms, a standard topic checklist) and a similarity threshold fixed in advance, but they were not written blind to the data. Rule results show that the tool works on this sample. They do not show that it generalises to real URS documents.
