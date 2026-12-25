# AI-Assisted Computer System Validation: SharePoint Migration (Proof of Concept)

A small, public proof-of-concept showing how AI can support computer system validation (CSV) of a GxP SharePoint Online migration, **with people keeping every decision that matters**.

I have validated systems such as SAP, Veeva Vault, TrackWise and SharePoint Online in medical device and pharma settings. This repository applies what I know about CSA and GAMP 5 to a new question: where can AI help, where must a human decide, and how do you prove the AI tool itself is fit for its purpose?

> **Synthetic data only.** Every site, document, name and number here is invented. Nothing comes from a current or former employer. This is a learning and demonstration project, not a validated tool and not for use in a regulated environment.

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
| Explain mismatches, draft deviations | LLM | Person assesses impact and closes |

Anything that can be checked with a rule is checked with a rule, so results repeat exactly. AI is used only for ambiguous, language-heavy work.

## Roadmap

- [x] **Phase 0:** Scenario, synthetic data and answer key (`data/`)
- [x] **Phase 0:** Intended use and risk assessment for the AI tool (`docs/`)
- [ ] **Phase 1:** Reconciliation script, with tests and a report
- [ ] **Phase 2:** GxP classifier, accuracy measured against the key
- [ ] **Phase 3:** RTM and test case drafting from a sample URS
- [ ] **Phase 4:** Human review log (AI suggestion vs human decision)
- [ ] **Phase 5:** Validation summary report, and replace estimates in the dashboard with measured results

## Repository layout

```
data/
  generate_synthetic_data.py    builds all data from a fixed seed
  synthetic/                    generated CSV files
docs/
  intended-use-and-risk-assessment.md
  synthetic-data-design.md
src/                            added from Phase 1
tests/                          added from Phase 1
evaluation/                     added from Phase 2
```

## Getting started

You need Python 3.9 or later. Check with `python3 --version` (on Windows, `python --version`). If it is missing, install it from python.org. No extra packages are needed for Phase 0.

```
git clone <your-repo-url>
cd ai-assisted-csv-validation
python3 data/generate_synthetic_data.py
```

The script rebuilds `data/synthetic/` and ends with a self-check. If that check passes, the planted issues match the real differences between the source and target files.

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
