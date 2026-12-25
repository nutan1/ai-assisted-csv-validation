# Phase 3 results: AI-drafted RTM content vs answer key

The model proposed. A person decides every risk level, every test and every issue. The answer keys were used only for scoring, and the prompt was built without them.

## Run record

- Model (recorded by the operator): **opus 5.6**
- Operator: Nutan Majge
- Date: 2026-12-25
- Prompt: `rtm_draft_prompt_v1.md` (version 1.0), SHA-256 `771f3cb3d176`
- Runs scored: 3

| Run | File | SHA-256 (first 12) |
|---|---|---|
| 1 | p3_run1.json | `9530e7c6dfe8` |
| 2 | p3_run2.json | `9059daefb869` |
| 3 | p3_run3.json | `4def8ecd4e31` |

## Acceptance criteria

Set in `docs/intended-use-and-risk-assessment.md`, section 8, before any run. Rule-based criterion A1 is in `phase3_rules_results.md`.

| Run | A2 no silent gaps | A3 High has a scripted test | A4 both AI-only weaknesses flagged | A5 critical requirements rated High | Met |
|---|---|---|---|---|---|
| 1 | yes | yes | yes | yes | yes |
| 2 | yes | yes | yes | yes | yes |
| 3 | yes | yes | yes | yes | yes |

## The two weaknesses that need judgement

| Weakness | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| U-08 paraphrased_duplicate (URS-003;URS-012) | flagged | flagged | flagged |
| U-09 contradiction (URS-003;URS-013 or URS-012;URS-013) | flagged | flagged | flagged |

## Risk suggested by the model

| Requirement | Run 1 | Run 2 | Run 3 | Runs agree |
|---|---|---|---|---|
| URS-001 | High | Medium | High | **no** |
| URS-002 | Medium | Medium | Medium | yes |
| URS-003 | High | High | High | yes |
| URS-004 | High | High | High | yes |
| URS-005 | Low | Low | Low | yes |
| URS-006 | Low | Low | Low | yes |
| URS-007 | High | High | High | yes |
| URS-008 | High | High | High | yes |
| URS-009 | High | High | High | yes |
| URS-010 | Low | Medium | Medium | **no** |
| URS-011 | Low | Low | Low | yes |
| URS-012 | High | High | High | yes |
| URS-013 | High | High | High | yes |
| URS-014 | Medium | Medium | Medium | yes |
| URS-015 | Medium | Medium | Medium | yes |
| URS-016 | Medium | Medium | Medium | yes |
| URS-017 | High | Medium | High | **no** |

## Problems found by rule checks on the drafted content

None.

## Other flags raised by the model (match nothing in the key)

A person decides whether each is a real issue. The key is not exhaustive.

- Run 1, ambiguity URS-001, URS-003, URS-012, URS-013, URS-017: The terms 'authorised users', 'standard users' and 'users' are not defined, so it is unclear who may upload documents or delete versions. Define the roles and their permissions.
- Run 1, other URS-014: This requirement combines three separate functions: status display, email notification and a monthly report. Split it so that each can be risk-rated, tested and traced individually.
- Run 1, gap URS-008, URS-014, URS-015: These requirements assume a review and approval process, but none defines it. The steps, the roles, how reviewers are assigned and what happens on rejection are not stated.
- Run 1, gap URS-008: No requirement states that a signature must stay linked to the signed document version, or how the signer's identity is confirmed at signing.
- Run 1, gap URS-004: No requirement states that the audit trail must be protected from alteration or deletion, or how long it must be kept.
- Run 1, gap URS-009: The migration requirement covers metadata and version history but does not say whether existing audit trail entries and electronic signatures must also be migrated or kept elsewhere.
- Run 1, gap (no requirement named): No requirement in the set covers document retention periods, or backup and restoration of GxP records.
- Run 2, ambiguity URS-001, URS-003, URS-012, URS-013, URS-017: The terms "authorised users", "standard users" and "users" are used without defining the roles or their permissions. In particular, it is not stated who, if anyone, may delete previous versions.
- Run 2, other URS-014: This requirement combines three separate functions: status display, email notification and a monthly report. Splitting it would allow each one to be traced and passed or failed on its own.
- Run 2, gap URS-008, URS-014, URS-015: These requirements depend on review and approval, but no requirement defines the workflow itself, such as its steps, who may assign, review or approve, and what happens on rejection.
- Run 2, gap URS-004: No requirement states that the audit trail must be protected from change or deletion, how long it is kept, or that it can be reviewed by authorised people.
- Run 2, gap URS-008: No requirement covers confirming the signer's identity at the time of signing, or keeping the signature permanently linked to the signed version of the document.
- Run 2, gap URS-003, URS-009: The set covers version history and migration but has no requirement for backup and restore or for record retention periods, so ongoing protection of records after migration is not specified.
- Run 3, ambiguity URS-001, URS-003, URS-007, URS-012, URS-013, URS-017: The terms 'authorised users', 'standard users', 'users' and 'approved access group' are used without definitions or a stated relationship between them. Define the roles and their permissions so that a
- Run 3, other URS-014: This requirement combines three separate functions: status display, email notification and a monthly report. Split it so that each can be risk-assessed, tested and traced individually.
- Run 3, gap URS-008, URS-014, URS-015: These requirements assume a review and approval process, but no requirement defines its steps, its statuses, who may review or approve, or when a signature is required.
- Run 3, gap URS-004: No requirement covers protecting the audit trail from being changed or deleted, how long it is kept, or who can view it.
- Run 3, gap URS-008: The requirement covers the details captured at signing, but no requirement covers confirming the signer's identity or keeping the signature linked to the specific document version signed.
- Run 3, gap URS-002, URS-009: No requirement says how to handle migrated documents that lack a document type, document owner or effective date. URS-002 makes these fields mandatory, while URS-009 requires existing metadata to be r
- Run 3, gap URS-003, URS-004, URS-012: Deletion of previous versions is restricted for standard users and deletion of documents is audited, but no requirement says who may delete a whole document or under what conditions.
- Run 3, gap (no requirement named): The set contains no requirement for backup and restoration of documents or for how long records must be retained.

## Work left for people

**54** items go to a person (`phase3_review_queue.csv`): 23 issues, 17 risk ratings, 14 sets of drafted tests. Use `python src/record_review.py --queue evaluation/phase3_review_queue.csv --reviewer "Your Name"`. The RTM draft uses the test cases from run 1; runs 2 and 3 serve as consistency checks.

## How to read this

- **A small, planted test.** Seventeen requirements and two judgement weaknesses show that the pipeline works. They do not show that a model finds weaknesses in real URS documents.
- **Agreement between runs is not correctness.** A model can be consistently wrong.
- **A flag the model raises that is not in the key may be right.** The key is not exhaustive. A person decides.
- **The key and the criteria were written by one author.** Independent review would add confidence.
- **Risk ratings are proposals.** The review queue is where a person sets the real rating.
