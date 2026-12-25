# Phase 3 human review summary (measured)

> **Not a human review.** All 54 decisions were made by Claude Opus 5.6 as a stand-in, at the project owner's request, because this is a demonstration project. Wherever the text below says "a person", read "the AI stand-in". These numbers are not evidence of human oversight or of how often a human agrees with the AI.

These are counts of decisions a person made in `phase3_review_queue.csv`. They replace the earlier estimates for AI-assisted RTM drafting.

## Risk ratings

- Reviewed: **17**.
- Runs agreed with each other on 14 of them. The person kept the AI rating on **14** (100%) and changed it on **0**.
- Runs disagreed on 3. The person chose the final rating for each.

## Drafted test sets (one decision per requirement)

- Reviewed: **14**. Accepted as drafted: **8** (57%). Edited: **3**. Rejected: **3**.

## Issues

- Reviewed: **23**. Confirmed as real: **23**. Dismissed: **0**.
- Found by rules only: confirmed 3, dismissed 0.
- Flagged by AI only: confirmed 14, dismissed 0 (dismissed AI-only flags are false alarms the person had to clear).
- Found by both: confirmed 6, dismissed 0.

## How to read this

- One reviewer, one sitting, one small URS. The numbers describe this exercise, not typical performance.
- Accepting a draft is a judgement. A reviewer who accepts everything would show a high rate and little review. Read the comments, not only the counts.
- 'Edit' means the person changed the draft. The queue comment says what.
