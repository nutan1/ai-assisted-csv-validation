#!/usr/bin/env python3
"""
Phase 1 evaluation: compare the reconciliation tool's findings with the answer key.

The answer key is read ONLY here. The tool itself never sees it.
Writes evaluation/phase1_results.md.

Usage:  python evaluation/evaluate_phase1.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import reconcile  # noqa: E402

DATA = ROOT / "data" / "synthetic"


def evaluate(findings, key_rows):
    """Match each planted issue to a finding with the same type that includes the key's document."""
    matched_findings = set()
    results = []
    for issue in key_rows:
        hit = None
        for f in findings:
            if f["issue_type"] == issue["issue_type"] and issue["doc_id"] in f["doc_ids"].split(";"):
                hit = f
                break
        if hit:
            matched_findings.add(hit["finding_id"])
        results.append((issue, hit))
    false_positives = [f for f in findings if f["finding_id"] not in matched_findings]
    return results, false_positives


def main():
    source, target, log, findings = reconcile.run(DATA / "source_inventory.csv", DATA / "target_inventory.csv",
                                                  DATA / "migration_log.csv")
    with open(DATA / "answer_key.csv", newline="", encoding="utf-8") as f:
        key_rows = list(csv.DictReader(f))
    results, false_positives = evaluate(findings, key_rows)

    detected = sum(1 for _, hit in results if hit)
    total = len(key_rows)
    sev_agree = sum(1 for issue, hit in results if hit and hit["severity"] == issue["severity"])
    rec = [(i, h) for i, h in results if "reconciliation" in i["detectable_by"]]
    src = [(i, h) for i, h in results if i["detectable_by"] == "source_inventory_analysis"]
    precision = (len(findings) - len(false_positives)) / len(findings) if findings else 0.0

    # Documents that were NOT changed: how many received a source-to-target finding?
    planted_recon_docs = {i["doc_id"] for i, _ in rec}
    unchanged = [d for d in source if d not in planted_recon_docs]
    unchanged_flagged = {d for f in findings if f["category"] == "reconciliation"
                         for d in f["doc_ids"].split(";") if d in unchanged}

    lines = [
        "# Phase 1 results: reconciliation tool vs answer key", "",
        "Run on the synthetic data (100 source documents, 98 target documents). "
        "The answer key was used only for this comparison, never by the tool.", "",
        "## Summary", "",
        "| Measure | Result |", "|---|---|",
        f"| Planted issues detected | **{detected} of {total}** |",
        f"| Source-to-target issues detected | {sum(1 for _, h in rec if h)} of {len(rec)} |",
        f"| Source-only issues (duplicates, superseded) detected | {sum(1 for _, h in src if h)} of {len(src)} |",
        f"| Findings that do not match a planted issue (false positives) | {len(false_positives)} |",
        f"| Precision | {precision:.0%} |",
        f"| Unchanged documents wrongly flagged | {len(unchanged_flagged)} of {len(unchanged)} |",
        f"| Severity agrees with the key | {sev_agree} of {detected} |", "",
        "## Per issue", "",
        "| Issue | Type | Detected | Tool severity | Key severity |", "|---|---|---|---|---|",
    ]
    for issue, hit in results:
        lines.append(f"| {issue['issue_id']} | {issue['issue_type']} | {'yes' if hit else '**NO**'} | "
                     f"{hit['severity'] if hit else '-'} | {issue['severity']} |")
    if false_positives:
        lines += ["", "## False positives", ""] + [f"- {f['finding_id']} {f['issue_type']}: {f['file_names']}"
                                                      for f in false_positives]
    lines += [
        "", "## How to read this", "",
        "- **Acceptance criteria** (set in `docs/intended-use-and-risk-assessment.md` before testing): "
        "all source-to-target issues detected, no unchanged document flagged, all source-only issues detected.",
        "- **Severity agreement is weak evidence.** The tool's severity rules and the key were written by the same "
        "author, so agreement shows they are consistent, not that the ratings are right. A person sets real severity.",
        "- **The data is small and planted.** 10 clean issues in 100 documents show the method works. "
        "They do not show how it performs on real, messy migrations, where defects overlap and nobody labels them.",
        "- **A passing run is not validation.** Phase 5 assembles the full evidence.",
    ]
    out = ROOT / "evaluation" / "phase1_results.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Detected {detected}/{total} | false positives {len(false_positives)} | "
          f"unchanged docs flagged {len(unchanged_flagged)}/{len(unchanged)}")
    print(f"Written to {out}")
    ok = detected == total and not false_positives and not unchanged_flagged
    print("ACCEPTANCE CRITERIA MET" if ok else "ACCEPTANCE CRITERIA NOT MET")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
