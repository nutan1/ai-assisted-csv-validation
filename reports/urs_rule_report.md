# URS rule check report

Deterministic rules only. No AI was used. A person reviews every finding.

Requirements checked: **17**. Requirements with at least one finding: **8**. Topic gaps: **2**.

## Findings by type

| Type | Count |
|---|---|
| compound_requirement | 1 |
| missing_topic | 2 |
| near_duplicate | 1 |
| open_ended_list | 1 |
| vague_term | 3 |
| weak_modal | 1 |

## All findings

| ID | Type | Requirements or topic | Detail |
|---|---|---|---|
| F-001 | compound_requirement | URS-014 | 3 'shall' statements in one requirement. Split it so each can be tested alone. |
| F-002 | missing_topic | backup_restore | No requirement mentions backup restore. |
| F-003 | missing_topic | retention | No requirement mentions retention. |
| F-004 | near_duplicate | URS-001;URS-017 | Word overlap 1.00 (threshold 0.5). Likely the same requirement. |
| F-005 | open_ended_list | URS-016 | Open-ended wording leaves the scope undefined: etc. |
| F-006 | vague_term | URS-005 | Vague wording with no measurable target: fast. |
| F-007 | vague_term | URS-006 | Vague wording with no measurable target: user-friendly. |
| F-008 | vague_term | URS-011 | Vague wording with no measurable target: scalable, future. |
| F-009 | weak_modal | URS-015 | Optional wording instead of 'shall': should. |

## Not checked by rules

Requirements that mean the same thing in different words, and requirements that contradict each other, need judgement. They are handled in the AI drafting step and then by a person.
