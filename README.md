# AI-Assisted Computer System Validation: SharePoint Migration (Proof of Concept)

A small, public proof-of-concept showing how AI can support computer system validation (CSV) of a GxP SharePoint Online migration, **with people keeping every decision that matters**.

I have validated systems such as SAP, Veeva Vault, TrackWise and SharePoint Online in medical device and pharma settings. This repository applies what I know about CSA and GAMP 5 to a new question: where can AI help, where must a human decide, and how do you prove the AI tool itself is fit for its purpose?

> **Synthetic data only.** Every site, document, name and number here is invented. Nothing comes from a current or former employer. This is a learning and demonstration project, not a validated tool and not for use in a regulated environment.

**Live pages:** [home page](https://nutan1.github.io/ai-assisted-csv-validation/) (introduction, three demos, a sample LIMS risk assessment and the measured results from this project) and [dashboard](https://nutan1.github.io/ai-assisted-csv-validation/dashboard/) (where AI helps across the CSV lifecycle). There is also an [interactive URS review](https://nutan1.github.io/ai-assisted-csv-validation/urs-checker/): adjust the rules to an SOP, compare your own ratings with three AI runs (or let AI go first), then review every item. The page does not contact an AI service. It shows the three saved Phase 3 runs, or replies the visitor pastes in. The [reviewer test](https://nutan1.github.io/ai-assisted-csv-validation/reviewer-test/) shows 10 saved AI drafts, some with an error planted on purpose, and reports how many the reviewer catches.

## The scenario

Three fictional on-premises SharePoint sites are migrated to SharePoint Online. Some content is GxP, some is not, and one site is a mix.

| Site | Content | Why it is in the set |
|---|---|---|
| Quality Documents (45 docs) | SOPs, CAPAs, deviations, validation records | Clearly GxP. Main target of migration verification. |
| HR and Team Collaboration (30 docs) | Policies, meeting notes, onboarding | Clearly non-GxP. Tests whether it is correctly left out of scope. |
| Supplier Management (25 docs) | Quality agreements and audit reports next to brochures and contact lists | Mixed. A person has to decide the split. |

The migrated data contains **10 planted issues** (missing file, lost version history, overwritten author, shifted date, corrupted content, widened permissions, unsupported file type, two duplicates, one superseded document). The answer key lists them, so each tool can be tested against known truth.

## Approach: rules first, AI second, human decides

| Task | Method | Human role |
|---|---|---|
| Compare source and target (counts, metadata, versions, permissions, hashes) | Deterministic script | Reviews every exception, samples the passes |
| Find duplicates and stale files | Deterministic script | Owner decides what happens to each file |
| Propose GxP or non-GxP per site and library | LLM, with reason and confidence | QA makes the final call |
| Draft traceability matrix and test cases | LLM from the URS | Validation lead reviews, QA approves |
| Explain mismatches, draft deviations (planned, not built) | LLM | Person assesses impact and closes |

Anything that can be checked with a rule is checked with a rule, so results repeat exactly. AI is used only for ambiguous, language-heavy work.

## Roadmap

- [x] **Phase 0:** Scenario, synthetic data and answer key (`data/`)
- [x] **Phase 0:** Intended use and risk assessment for the AI tool (`docs/`)
- [x] **Phase 1:** Reconciliation script, with tests and a report (`src/`, `tests/`, `evaluation/phase1_results.md`)
- [x] **Phase 2:** GxP classifier: prompt, three model runs scored, human review recorded (`evaluation/phase2_results.md`, `evaluation/phase2_review_queue.csv`)
- [ ] **Phase 3:** RTM and test case drafting from a sample URS (tooling, rule checks and three scored model runs done; review simulated by an AI stand-in, human review pending)
- [ ] **Phase 4:** Human review log (AI suggestion vs human decision)
- [ ] **Phase 5:** Validation summary report, and replace estimates in the dashboard with measured results

## Repository layout

```
index.html                      website home page (GitHub Pages)
preview.png                     picture shown when the home page link is shared
reviewer-test/                  page that measures how many planted errors a reviewer catches (errors.js holds the answers)
urs-checker/
  index.html                    page: rules, three AI runs, human and AI compared, review report
  rules.js                      browser version of src/urs_checks.py
  ai.js                         browser version of the AI steps in src/rtm_drafter.py
  app.js                        page logic
  data.js                       rule word lists and invented sample URS documents
data/
  generate_synthetic_data.py    builds all data from a fixed seed
  synthetic/                    generated CSV files
docs/
  migration-context-and-controls.md
  intended-use-and-risk-assessment.md
  sap-sod-risk-example.md
  synthetic-data-design.md
  phase2-how-to-run.md
  phase3-urs-design.md
  phase3-how-to-run.md
src/
  reconcile.py                  Phase 1: read-only source vs target comparison
  gxp_classifier.py             Phase 2: builds the prompt, scores saved model answers
  record_review.py              Phase 2/3: records a person's decision on each review item
  urs_checks.py                 Phase 3: rule checks on a URS (vague words, duplicates, gaps)
  rtm_drafter.py                Phase 3: builds the RTM prompt, scores model answers, builds the reviewed RTM
prompts/
  gxp_classification_prompt_v1.md   the exact Phase 2 prompt (version-controlled)
  rtm_draft_prompt_v1.md            the exact Phase 3 prompt
tests/
  test_reconcile.py             38 automated tests
  test_gxp_classifier.py        39 automated tests
  test_record_review.py         28 automated tests
  test_urs_checks.py            40 automated tests
  test_rtm_drafter.py           53 automated tests
  test_reviewer_test_page.py    4 automated tests (planted errors are valid)
  test_urs_checker_page.py      3 automated tests (page data matches the Python rules)
evaluation/
  evaluate_phase1.py            compares findings with the answer key
  evaluate_urs_checks.py        Phase 3: compares rule findings with the URS key
  phase3_rules_results.md       Phase 3 rule results (measured)
  phase1_results.md             measured results
  phase2_results.md             Phase 2 scored results (3 runs)
  phase2_review_queue.csv       AI proposals next to the human decisions
  phase3_results.md             Phase 3 scored results (3 runs)
  phase3_review_queue.csv       Phase 3 AI proposals next to the AI stand-in's decisions
  phase3_human_review_summary.md  counts of those decisions (simulated review, not human)
  responses/                    saved model answers (Phases 2 and 3)
reports/                        reconciliation and URS rule reports, drafted tests, draft and reviewed RTM
dashboard/
  index.html                    one-page guide to AI across the CSV lifecycle, with the measured results
```

## Getting started

You need Python 3.9 or later. Check with `python3 --version` (on Windows, `python --version`). If it is missing, install it from python.org. No extra packages are needed for any phase.

```
git clone <your-repo-url>
cd ai-assisted-csv-validation
python3 data/generate_synthetic_data.py
```

The script rebuilds `data/synthetic/` and ends with a self-check. If that check passes, the planted issues match the real differences between the source and target files.

Then run the Phase 1 tool, its tests and the evaluation:

```
python3 src/reconcile.py
python3 -m unittest discover -s tests
python3 evaluation/evaluate_phase1.py
```

Phase 2 needs a person to run the prompt in an AI chat and then record their own review decisions with `src/record_review.py`. The steps are in `docs/phase2-how-to-run.md`.

On Windows, use `python` instead of `python3` if `python3` is not recognised. The tests print one line starting with `ERROR:`. That is an expected message from a test that feeds the tool a bad file on purpose.

## Phase 1 result (measured, synthetic data)

The reconciliation tool found **10 of 10** planted issues with **0 false positives** and flagged **0 of 93** unchanged documents. The tests were also checked by deliberately breaking the tool four ways, and each break was caught. Details and caveats are in `evaluation/phase1_results.md`. This shows the method works on a small, clean data set. It does not show performance on real migrations.

## Phase 2 result (measured, synthetic data)

The same prompt (version 1.0) was given to an AI chat model, recorded as sonnet 5.5, in three separate new chats. It classified 11 libraries as GxP, non-GxP or unsure.

- **Stable:** all three runs gave the same classification for every library.
- **Safe:** no GxP library was ever called non-GxP.
- **One exception, every run:** 10 of 11 libraries matched the answer key. The eleventh, Supplier Contacts, was "unsure" in all three runs (confidence 0.50 to 0.55).
- **Criteria not met, and reported as such:** the acceptance criteria were set before the runs and require every library to be correct. "Unsure" does not count as correct, because a person must then decide. The criteria were not changed afterwards.
- **People decided:** 6 items went to a person. The reviewer kept Supplier Contacts in validation scope until the site owner confirms it, which differs from the answer key. The key was left unchanged and the disagreement is recorded in the review comment.

Details and caveats are in `evaluation/phase2_results.md`. This shows the pipeline works and that the model hesitates where a person would. It is not evidence that AI classifies GxP reliably: the task is easy (titles give the answer away), there are only 11 libraries, one model was used, and the key and criteria were written by the same author.

## Phase 3 result so far (measured, synthetic data)

**Rule checks.** The rule checks on the sample URS (17 requirements) found **9 of 9** planted weaknesses that a rule can detect, with **0 false positives** and no finding on any of the 6 requirements that have no planted weakness. They correctly do **not** find the two meaning-level weaknesses (a paraphrased duplicate and a contradiction). Those are left for the AI, whose criteria were written before any run (`docs/intended-use-and-risk-assessment.md`, section 8). The Phase 3 tools were also checked by deliberately breaking them ten ways, and each break was caught.

**AI runs.** The same prompt (version 1.0) was given to an AI chat model, recorded as opus 5.6, three times. All three runs met criteria A2 to A5:

- **No silent gaps:** every requirement had drafted tests or was flagged as ambiguous.
- **Scripted tests for high risk:** every requirement rated High with drafted tests had at least one scripted test.
- **Both meaning-level weaknesses flagged** in every run.
- **Critical requirements rated High** in every run.
- **Not fully stable:** the runs gave different risk ratings for 3 of 17 requirements (URS-001, URS-010 and URS-017).
- **One formatting repair:** the run 2 reply was not valid JSON. Only missing backslashes before quotation marks were added, and the raw reply is kept in commit `a13b914`.

**Review: simulated, not human.** All 54 review items were decided by an AI (Claude Opus 5.6) standing in as reviewer, and are labelled that way. They are not evidence of human oversight, or of how often a person agrees with the AI. A human review is still to be done.

Details and caveats are in `evaluation/phase3_results.md` and `evaluation/phase3_human_review_summary.md`. The URS is small, the weaknesses were planted, and one author wrote the URS, the key and the criteria.

## Worked example: SAP segregation of duties (concept)

A short risk-based example using Understand, Assess, Control and Assure: [docs/sap-sod-risk-example.md](docs/sap-sod-risk-example.md). It is illustrative and has not been tested in this project.

## Principles

1. **Validate the AI tool like any GxP-relevant tool.** Intended use, risk assessment, acceptance criteria written before testing, test evidence.
2. **Measured and estimated are labelled differently.** No estimate is presented as a result.
3. **Every AI output is reviewed, and every decision is logged.**
4. **No real or confidential data goes to any model.**

## Limitations

- 100 documents show that the method works. They do not show that it scales or that accuracy holds on real, messy content.
- Planted defects are cleaner than real ones. Real migrations produce surprises no one planted.
- LLM results can vary between model versions. Phase 2 records the model, version and settings used.
- This is not legal or regulatory advice, and it has not been reviewed by a quality unit.

## Author

Nutan Majge, Computer System Validation Lead. Frameworks referenced: FDA Computer Software Assurance guidance, GAMP 5, 21 CFR Part 11, EU Annex 11, ALCOA+.
