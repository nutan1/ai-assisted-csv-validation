#!/usr/bin/env python3
"""
Phase 3 evaluation of the rule-based URS checks against the answer key (criterion A1).

The answer key is read ONLY here. Writes evaluation/phase3_rules_results.md.

Usage:  python evaluation/evaluate_urs_checks.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import urs_checks as uc  # noqa: E402

DATA = ROOT / "data" / "urs"


def evaluate(findings, key_rows, rows):
    rule_keys = [k for k in key_rows if k["detectable_by"] == "rules"]
    ai_keys = [k for k in key_rows if k["detectable_by"] == "ai"]
    matched_ids = set()
    detected = []
    for k in rule_keys:
        hit = next((f for f in findings if uc.rule_finding_matches(f, k)), None)
        if hit:
            matched_ids.add(hit["finding_id"])
        detected.append((k, hit))
    unmatched = [f for f in findings if f["finding_id"] not in matched_ids]
    ai_only_flagged_by_rules = [(k, next((f for f in findings if uc.rule_finding_matches(f, k)), None)) for k in ai_keys]

    named = set()
    for k in key_rows:
        for alt in uc.parse_alternatives(k["req_ids"]):
            named |= alt
    clean = [r["req_id"] for r in rows if r["req_id"] not in named]
    clean_flagged = sorted({r for f in findings for r in f["req_ids"].split(";") if r in clean})
    return detected, unmatched, ai_only_flagged_by_rules, clean, clean_flagged


def main():
    rows = uc.load_urs(DATA / "urs.csv")
    key_rows = uc.load_key(DATA / "urs_answer_key.csv")
    findings = uc.run_checks(rows)
    detected, unmatched, ai_only, clean, clean_flagged = evaluate(findings, key_rows, rows)

    n_det = sum(1 for _, h in detected if h)
    met = n_det == len(detected) and not unmatched and not clean_flagged
    lines = [
        "# Phase 3 results: rule-based URS checks vs answer key", "",
        "Run on `data/urs/urs.csv` (17 requirements). The answer key was used only for this comparison, never by the checks.", "",
        "## Criterion A1", "",
        "Set in `docs/intended-use-and-risk-assessment.md`, section 8, before the first run.", "",
        "| Measure | Result |", "|---|---|",
        f"| Rule-detectable weaknesses found | **{n_det} of {len(detected)}** |",
        f"| Findings that match nothing in the key (false positives) | {len(unmatched)} |",
        f"| Requirements not named in the key that received a finding | {len(clean_flagged)} of {len(clean)} |",
        f"| **A1 met** | **{'yes' if met else 'NO'}** |", "",
        "## Per weakness", "", "| Weakness | Type | Where | Found |", "|---|---|---|---|",
        *[f"| {k['issue_id']} | {k['issue_type']} | {k['req_ids'] or k['topic']} | {'yes' if h else '**NO**'} |" for k, h in detected], "",
        "## Not expected from rules (information only)", "",
        "| Weakness | Type | Where | Flagged by rules anyway |", "|---|---|---|---|",
        *[f"| {k['issue_id']} | {k['issue_type']} | {k['req_ids'].replace('|', ' or ')} | {'yes' if h else 'no'} |" for k, h in ai_only], "",
        "A paraphrased duplicate and a contradiction need judgement. They are left to the AI step and a person.", ""]
    if unmatched:
        lines += ["## Findings that match nothing in the key", "",
                  *[f"- {f['finding_id']} {f['issue_type']}: {f['req_ids'] or f['topic']} ({f['detail']})" for f in unmatched], ""]
    lines += [
        "## How to read this", "",
        "- **The same author wrote the URS, the key and the rules.** The rules use general word lists and a threshold fixed in advance, "
        "but they were not written blind to the data. This shows the tool works on this sample. It does not show it generalises.",
        "- **Rules catch what is visible on the page.** Copies, weak words and missing topics are easy. Meaning is not.",
        "- **A person reviews every finding.** A rule can be wrong, for example when a requirement deliberately uses an "
        "open list."]
    out = ROOT / "evaluation" / "phase3_rules_results.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Rule-detectable found {n_det}/{len(detected)} | false positives {len(unmatched)} | "
          f"unnamed requirements flagged {len(clean_flagged)}/{len(clean)}")
    print("A1 MET" if met else "A1 NOT MET")
    print(f"Written to {out}")
    return 0 if met else 1


if __name__ == "__main__":
    sys.exit(main())
