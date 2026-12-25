# Phase 3 results: rule-based URS checks vs answer key

Run on `data/urs/urs.csv` (17 requirements). The answer key was used only for this comparison, never by the checks.

## Criterion A1

Set in `docs/intended-use-and-risk-assessment.md`, section 8, before the first run.

| Measure | Result |
|---|---|
| Rule-detectable weaknesses found | **9 of 9** |
| Findings that match nothing in the key (false positives) | 0 |
| Requirements not named in the key that received a finding | 0 of 6 |
| **A1 met** | **yes** |

## Per weakness

| Weakness | Type | Where | Found |
|---|---|---|---|
| U-01 | vague_term | URS-005 | yes |
| U-02 | vague_term | URS-006 | yes |
| U-03 | vague_term | URS-011 | yes |
| U-04 | weak_modal | URS-015 | yes |
| U-05 | open_ended_list | URS-016 | yes |
| U-06 | compound_requirement | URS-014 | yes |
| U-07 | near_duplicate | URS-001;URS-017 | yes |
| U-10 | missing_topic | backup_restore | yes |
| U-11 | missing_topic | retention | yes |

## Not expected from rules (information only)

| Weakness | Type | Where | Flagged by rules anyway |
|---|---|---|---|
| U-08 | paraphrased_duplicate | URS-003;URS-012 | no |
| U-09 | contradiction | URS-003;URS-013 or URS-012;URS-013 | no |

A paraphrased duplicate and a contradiction need judgement. They are left to the AI step and a person.

## How to read this

- **The same author wrote the URS, the key and the rules.** The rules use general word lists and a threshold fixed in advance, but they were not written blind to the data. This shows the tool works on this sample. It does not show it generalises.
- **Rules catch what is visible on the page.** Copies, weak words and missing topics are easy. Meaning is not.
- **A person reviews every finding.** A rule can be wrong, for example when a requirement deliberately uses an open list.
