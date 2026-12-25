# Phase 1 results: reconciliation tool vs answer key

Run on the synthetic data (100 source documents, 98 target documents). The answer key was used only for this comparison, never by the tool.

## Summary

| Measure | Result |
|---|---|
| Planted issues detected | **10 of 10** |
| Source-to-target issues detected | 7 of 7 |
| Source-only issues (duplicates, superseded) detected | 3 of 3 |
| Findings that do not match a planted issue (false positives) | 0 |
| Precision | 100% |
| Unchanged documents wrongly flagged | 0 of 93 |
| Severity agrees with the key | 10 of 10 |

## Per issue

| Issue | Type | Detected | Tool severity | Key severity |
|---|---|---|---|---|
| ISS-01 | missing_document | yes | critical | critical |
| ISS-02 | version_history_lost | yes | major | major |
| ISS-03 | modified_by_overwritten | yes | major | major |
| ISS-04 | timezone_date_shift | yes | major | major |
| ISS-05 | content_hash_mismatch | yes | critical | critical |
| ISS-06 | permission_mismatch | yes | critical | critical |
| ISS-07 | unsupported_file_type | yes | minor | minor |
| ISS-08 | duplicate_file | yes | minor | minor |
| ISS-09 | duplicate_file | yes | minor | minor |
| ISS-10 | stale_superseded_document | yes | minor | minor |

## How to read this

- **Acceptance criteria** (set in `docs/intended-use-and-risk-assessment.md` before testing): all source-to-target issues detected, no unchanged document flagged, all source-only issues detected.
- **Severity agreement is weak evidence.** The tool's severity rules and the key were written by the same author, so agreement shows they are consistent, not that the ratings are right. A person sets real severity.
- **The data is small and planted.** 10 clean issues in 100 documents show the method works. They do not show how it performs on real, messy migrations, where defects overlap and nobody labels them.
- **A passing run is not validation.** Phase 5 assembles the full evidence.
