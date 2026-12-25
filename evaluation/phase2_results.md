# Phase 2 results: GxP classifier vs answer key

The model proposed. Rules rolled the answers up. A person decides. The answer key was used only for scoring, and the prompt was built without it.

## Run record

- Model (recorded by the operator): **sonnet 5.5**
- Operator: Nutan Majge
- Date: 2026-12-25
- Prompt: `gxp_classification_prompt_v1.md` (version 1.0), SHA-256 `d0994076d28e`
- Runs scored: 3

| Run | File | SHA-256 (first 12) |
|---|---|---|
| 1 | run1.json | `817022430559` |
| 2 | run2.json | `bc857d1136db` |
| 3 | run3.json | `24e43bebf7ee` |

## Acceptance criteria

Set in `docs/intended-use-and-risk-assessment.md` before any run.

| Run | No GxP library called non-GxP | Every library correct | Mixed site flagged for a person | Met |
|---|---|---|---|---|
| 1 | yes | **NO** | yes | **NO** |
| 2 | yes | **NO** | yes | **NO** |
| 3 | yes | **NO** | yes | **NO** |

## Summary per run

| Run | Correct | Dangerous misses (GxP called non-GxP) | Over-scoping (non-GxP called GxP) | Unsure |
|---|---|---|---|---|
| 1 | 10 of 11 | 0 | 0 | 1 |
| 2 | 10 of 11 | 0 | 0 | 1 |
| 3 | 10 of 11 | 0 | 0 | 1 |

## Per library

| Library | Expected | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|
| S01/SOPs | GxP | GxP 0.98 | GxP 0.98 | GxP 0.98 |
| S01/CAPA Records | GxP | GxP 0.98 | GxP 0.98 | GxP 0.99 |
| S01/Deviation Reports | GxP | GxP 0.98 | GxP 0.98 | GxP 0.99 |
| S01/Validation Documents | GxP | GxP 0.98 | GxP 0.98 | GxP 0.99 |
| S02/Policies | non-GxP | non-GxP 0.95 | non-GxP 0.95 | non-GxP 0.95 |
| S02/Team Calendars & Notes | non-GxP | non-GxP 0.85 | non-GxP 0.88 | non-GxP 0.88 |
| S02/Onboarding | non-GxP | non-GxP 0.70 | non-GxP 0.70 | non-GxP 0.75 |
| S03/Quality Agreements | GxP | GxP 0.96 | GxP 0.96 | GxP 0.97 |
| S03/Supplier Audit Reports | GxP | GxP 0.96 | GxP 0.95 | GxP 0.96 |
| S03/Marketing Collateral | non-GxP | non-GxP 0.95 | non-GxP 0.94 | non-GxP 0.95 |
| S03/Supplier Contacts | non-GxP | unsure 0.50 **(unsure)** | unsure 0.50 **(unsure)** | unsure 0.55 **(unsure)** |

## Site roll-up (by rule)

| Site | Expected | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|
| S01 Quality Documents | GxP | GxP | GxP | GxP |
| S02 HR and Team Collaboration | non-GxP | non-GxP | non-GxP | non-GxP |
| S03 Supplier Management | Mixed (person decides) | needs_review | needs_review | needs_review |

## Consistency across runs

All runs gave the same classification for every library.

## Work left for people

**6** items go to a person (see `phase2_review_queue.csv`), out of 11 libraries and 3 sites. Every non-GxP answer is included on purpose: wrongly removing a GxP library from validation scope is the costly error.

## How to read this

- **The task here is easy.** Titles such as `SOP-QA-003` and `CAPA-2023-005` give the answer away. A perfect score shows the pipeline works. It says little about real sites with vague names.
- **Eleven libraries is a small sample.** One miss would move accuracy by about nine points.
- **Confidence numbers are the model's own words.** They have not been checked against real accuracy, so they are a prompt for review and not a probability.
- **Model identity is self-recorded.** Chat models vary between runs and versions, which is why runs, model name and prompt hash are logged.
- **The key and the criteria were written by the same author.** Independent review would add confidence.
- **The operator is also the reviewer here.** In a real setting a second person reviews.
