# Phase 3 design: sample URS and answer key

## The URS
`data/urs/urs.csv` has 17 requirements for the fictional SharePoint Online quality document libraries (upload, metadata, version history, audit trail, access control, electronic signature, migration integrity, search, notifications, file types). It is synthetic and was written for this project.

## Planted weaknesses (`data/urs/urs_answer_key.csv`, U-01 to U-11)

| Detectable by | Weaknesses |
|---|---|
| Rules (9) | Three vague terms (URS-005, 006, 011), one "should" instead of "shall" (015), one open-ended list "etc." (016), one compound requirement with three shalls (014), one near-copy (URS-001 and 017), two missing topics (backup and restore, retention) |
| AI only (2) | A paraphrased duplicate (URS-012 repeats URS-003 in other words) and a contradiction (URS-013 lets users delete versions that URS-003 protects) |

Six requirements (URS-002, 004, 007, 008, 009, 010) have no planted weakness, to measure false positives.

## Risk floor
`data/urs/urs_risk_key.csv` sets a minimum rating of High for URS-003, 004, 007, 008, 009: version history, audit trail, access control, electronic signature and migration integrity. These are the records and controls Part 11 and Annex 11 care about most. Criterion A5 fails a run that rates any of them lower. Rating other requirements High is allowed.

## Matching rules
- A rule finding matches a key row on type and requirement IDs.
- The key can list alternatives with `|` (for example the contradiction is accepted as URS-003 with 013 or URS-012 with 013), parsed by `parse_alternatives`.
- An AI flag matches when its type family fits and it names at least the key's requirement IDs (a superset counts). Flags matching nothing are listed as "unmatched", not scored. A person decides if they are real.

## Why rules first
Vague words, "should", "etc.", three shalls and a missing topic are checked exactly and repeat identically. A model is only needed for meaning: two requirements saying the same thing, or two that conflict.

## Limits
The same author wrote the URS, the key and the rules. The requirements are short and clean. The rule constants (word lists, 0.5 overlap threshold, expected topics) were fixed before the evaluation and not changed after seeing results. Passing here does not show the rules work on a real 300-line URS.
