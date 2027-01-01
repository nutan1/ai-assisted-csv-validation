#!/usr/bin/env python3
"""
Reconciliation tool for a SharePoint-style migration (Phase 1).

Compares a SOURCE inventory (before migration) with a TARGET inventory (after migration)
and lists every difference. It also scans the source for duplicate and superseded files.

Design rules (see docs/intended-use-and-risk-assessment.md):
  * Deterministic rules only. No AI, no randomness. Same inputs give the same report.
  * Read-only. The tool never changes, deletes or restores anything. Inputs are only opened for reading.
  * It reports. People decide. Every finding has empty review columns for the human decision.
  * It never reads the answer key. The key is used only by evaluation/evaluate_phase1.py.

Standard library only. Python 3.9+.

Usage:
    python src/reconcile.py
    python src/reconcile.py --source A.csv --target B.csv --log C.csv --out-dir reports
"""
import argparse
import csv
import hashlib
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

TOOL_VERSION = "1.1"
DATE_FMT = "%Y-%m-%dT%H:%M:%SZ"
MIGRATION_ACCOUNTS = {"svc-migration"}
# Sizes, in hours, of UTC offsets in real use. Any other date difference is not called a time zone shift.
UTC_OFFSET_HOURS = {1, 2, 3, 3.5, 4, 4.5, 5, 5.5, 5.75, 6, 6.5, 7, 8, 8.75, 9, 9.5, 10, 10.5, 11, 12, 12.75, 13, 13.75, 14}
STALE_MARKERS = ("superseded", "obsolete", "deprecated", "do not use")

REQUIRED_COLUMNS = ["doc_id", "site_id", "site_name", "library", "file_name", "file_type", "size_kb", "version",
                    "created_by", "created_date", "modified_by", "modified_date", "permission_group", "content_hash"]
# Plain fields where any difference is reported as metadata_changed
OTHER_FIELDS = ["site_id", "site_name", "library", "file_name", "file_type"]

SEVERITY = {
    "missing_document": "critical",
    "content_hash_mismatch": "critical",
    "permission_mismatch": "critical",
    "version_history_lost": "major",
    "version_changed": "major",
    "modified_by_overwritten": "major",
    "created_by_overwritten": "major",
    "modified_by_changed": "major",
    "created_by_changed": "major",
    "timezone_date_shift": "major",
    "date_changed": "major",
    "date_unparseable": "major",
    "unexpected_document": "major",
    "metadata_changed": "major",
    "size_changed": "minor",
    "unsupported_file_type": "minor",
    "migration_error_skipped": "major",
    "duplicate_file": "minor",
    "stale_superseded_document": "minor",
}

SUGGESTED_ACTION = {
    "missing_document": "Investigate, restore from source, document a deviation.",
    "content_hash_mismatch": "Re-migrate from source, verify the hash, document a deviation.",
    "permission_mismatch": "Compare with the source permission, restore it, assess whether the file was accessed.",
    "version_history_lost": "Restore version history or document a justified deviation.",
    "version_changed": "Confirm why the version number differs. Check the history.",
    "modified_by_overwritten": "Restore original author attribution (ALCOA: attributable).",
    "created_by_overwritten": "Restore original author attribution (ALCOA: attributable).",
    "modified_by_changed": "Confirm whether the change is legitimate. Check the audit trail.",
    "created_by_changed": "Confirm whether the change is legitimate. Check the audit trail.",
    "timezone_date_shift": "Correct the date and check whether other records were shifted.",
    "date_changed": "Confirm whether the change is legitimate. Check the audit trail.",
    "date_unparseable": "Check the date value in the source and target.",
    "unexpected_document": "Find out where the document came from and whether it belongs here.",
    "metadata_changed": "Confirm whether the change is intended.",
    "size_changed": "Confirm the size change is explained, for example by format conversion.",
    "unsupported_file_type": "Business decides: convert to a supported format or archive with justification.",
    "migration_error_skipped": "Review the log error, decide whether to retry or exclude with justification.",
    "duplicate_file": "Document owner decides which copy is kept. Nothing is deleted automatically.",
    "stale_superseded_document": "Quality decides: archive or retain. Retention rules apply.",
}

FINDING_COLUMNS = ["finding_id", "category", "issue_type", "severity", "site_id", "library", "doc_ids", "file_names",
                   "source_value", "target_value", "detail", "suggested_human_action",
                   "reviewer", "human_decision", "decision_date", "comment"]


# ------------------------------------------------------------------ loading
def load_inventory(path):
    """Read an inventory CSV into {doc_id: row}. Fails loudly on bad input rather than guessing."""
    path = Path(path)
    with open(path, newline="", encoding="utf-8-sig") as f:   # utf-8-sig also copes with a BOM
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name}: missing required columns: {', '.join(missing)}")
        rows = list(reader)
    index = {}
    for n, row in enumerate(rows, start=2):
        doc_id = (row.get("doc_id") or "").strip()
        if not doc_id:
            raise ValueError(f"{path.name} line {n}: empty doc_id")
        if doc_id in index:
            raise ValueError(f"{path.name} line {n}: duplicate doc_id {doc_id}")
        index[doc_id] = row
    return index


def load_log(path):
    """Read the migration log into {doc_id: [(level, message), ...]}. A missing path gives an empty log."""
    log = defaultdict(list)
    if path is None:
        return log
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            log[row["doc_id"]].append((row["level"].upper(), row["message"]))
    return log


def file_fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


# ------------------------------------------------------------------ helpers
def _finding(category, issue_type, rows, source_value="", target_value="", detail=""):
    first = rows[0]
    return {
        "category": category, "issue_type": issue_type, "severity": SEVERITY[issue_type],
        "site_id": first["site_id"], "library": first["library"],
        "doc_ids": ";".join(r["doc_id"] for r in rows), "file_names": ";".join(r["file_name"] for r in rows),
        "source_value": source_value, "target_value": target_value, "detail": detail,
        "suggested_human_action": SUGGESTED_ACTION[issue_type],
        "reviewer": "", "human_decision": "", "decision_date": "", "comment": "",
    }


def _parse_date(value):
    try:
        return datetime.strptime(value, DATE_FMT)
    except (TypeError, ValueError):
        return None


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ source vs target
def compare(source, target, log=None, migration_accounts=MIGRATION_ACCOUNTS):
    """Return findings for every difference between source and target."""
    log = log if log is not None else {}
    findings = []

    for doc_id in sorted(source):
        s = source[doc_id]
        t = target.get(doc_id)
        if t is None:
            findings.append(_missing(s, log.get(doc_id, [])))
            continue

        # version
        sv, tv = _to_int(s["version"]), _to_int(t["version"])
        if s["version"] != t["version"]:
            if sv is not None and tv is not None and tv < sv:
                findings.append(_finding("reconciliation", "version_history_lost", [s], s["version"], t["version"],
                                         f"Source version {sv}, target version {tv}."))
            else:
                findings.append(_finding("reconciliation", "version_changed", [s], s["version"], t["version"],
                                         "Target version differs from source."))

        # people
        for field in ("modified_by", "created_by"):
            if s[field] != t[field]:
                if t[field] in migration_accounts:
                    kind, why = f"{field}_overwritten", f"Replaced by the migration account '{t[field]}'."
                else:
                    kind, why = f"{field}_changed", "Different person in target."
                findings.append(_finding("reconciliation", kind, [s], s[field], t[field], why))

        # dates
        for field in ("created_date", "modified_date"):
            if s[field] != t[field]:
                sd, td = _parse_date(s[field]), _parse_date(t[field])
                if sd is None or td is None:
                    findings.append(_finding("reconciliation", "date_unparseable", [s], s[field], t[field],
                                             f"{field}: a value is not in the format {DATE_FMT}."))
                    continue
                seconds = int((td - sd).total_seconds())
                if abs(seconds) / 3600 in UTC_OFFSET_HOURS:
                    day = "the calendar day changed" if sd.date() != td.date() else "same calendar day"
                    findings.append(_finding("reconciliation", "timezone_date_shift", [s], s[field], t[field],
                                             f"{field} moved {seconds / 3600:+g} hours ({day}). Looks like a time zone shift."))
                else:
                    findings.append(_finding("reconciliation", "date_changed", [s], s[field], t[field],
                                             f"{field} differs by {seconds} seconds, which does not match a time zone offset."))

        # permissions
        if s["permission_group"] != t["permission_group"]:
            findings.append(_finding("reconciliation", "permission_mismatch", [s], s["permission_group"],
                                     t["permission_group"], "Permission group differs between source and target."))

        # content and size
        if s["content_hash"] != t["content_hash"]:
            findings.append(_finding("reconciliation", "content_hash_mismatch", [s], s["content_hash"],
                                     t["content_hash"], f"Content hash differs. Size {s['size_kb']} KB to {t['size_kb']} KB."))
        elif s["size_kb"] != t["size_kb"]:
            findings.append(_finding("reconciliation", "size_changed", [s], s["size_kb"], t["size_kb"],
                                     "Size differs but the content hash is the same."))

        # everything else
        for field in OTHER_FIELDS:
            if s[field] != t[field]:
                findings.append(_finding("reconciliation", "metadata_changed", [s], s[field], t[field],
                                         f"Field '{field}' differs."))

    for doc_id in sorted(target):
        if doc_id not in source:
            t = target[doc_id]
            findings.append(_finding("reconciliation", "unexpected_document", [t], "", t["file_name"],
                                     "Present in target but not in source."))
    return findings


def _missing(s, entries):
    levels = [lvl for lvl, _ in entries]
    messages = " ".join(msg for _, msg in entries)
    if "ERROR" in levels:
        kind = "unsupported_file_type" if "unsupported" in messages.lower() else "migration_error_skipped"
        return _finding("reconciliation", kind, [s], s["file_name"], "(absent)", f"Log: {messages}")
    if entries:
        note = f"Log says: {messages} Yet the document is absent from the target."
    else:
        note = "No migration log entry for this document, and it is absent from the target."
    return _finding("reconciliation", "missing_document", [s], s["file_name"], "(absent)", note)


# ------------------------------------------------------------------ source-only checks
def find_duplicates(source):
    """Group documents with identical content hashes. One finding per group, so a person chooses which copy stays."""
    groups = defaultdict(list)
    for doc_id in sorted(source):
        groups[source[doc_id]["content_hash"]].append(source[doc_id])
    return [_finding("source_analysis", "duplicate_file", rows, rows[0]["content_hash"], "",
                     f"{len(rows)} documents share identical content.")
            for _, rows in sorted(groups.items()) if len(rows) > 1]


def find_stale(source):
    """Flag documents whose name carries an explicit superseded or obsolete marker.

    A date-only rule is deliberately not used: on the synthetic data a five-year rule would flag 35 of 100
    documents, mostly noise. Retention rules decide real staleness, not this tool.
    """
    findings = []
    for doc_id in sorted(source):
        row = source[doc_id]
        name = row["file_name"].lower()
        hit = next((m for m in STALE_MARKERS if m in name), None)
        if hit:
            findings.append(_finding("source_analysis", "stale_superseded_document", [row], row["modified_date"], "",
                                     f"File name contains the marker '{hit}'. Last modified {row['modified_date']}."))
    return findings


# ------------------------------------------------------------------ orchestration and output
def run(source_path, target_path, log_path=None):
    source, target, log = load_inventory(source_path), load_inventory(target_path), load_log(log_path)
    findings = compare(source, target, log) + find_duplicates(source) + find_stale(source)
    findings.sort(key=lambda f: (f["category"], f["doc_ids"], f["issue_type"]))
    for n, f in enumerate(findings, start=1):
        f["finding_id"] = f"F-{n:03d}"
    return source, target, log, findings


def write_csv(findings, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FINDING_COLUMNS)
        w.writeheader()
        w.writerows(findings)


def write_markdown(findings, path, source, target, log, fingerprints):
    by_sev = defaultdict(int)
    by_type = defaultdict(int)
    for f in findings:
        by_sev[f["severity"]] += 1
        by_type[f["issue_type"]] += 1
    flagged_docs = {d for f in findings if f["category"] == "reconciliation" for d in f["doc_ids"].split(";")}
    warns = sum(1 for entries in log.values() for lvl, _ in entries if lvl == "WARN")
    lines = [
        "# Reconciliation report",
        "",
        f"Tool version {TOOL_VERSION}. Deterministic rules only. No AI was used to produce this report.",
        "",
        "| Input | SHA-256 (first 12) |", "|---|---|",
        *[f"| {name} | `{fp}` |" for name, fp in fingerprints.items()],
        "",
        f"Source documents: **{len(source)}**. Target documents: **{len(target)}**. "
        f"Documents with at least one source-to-target difference: **{len(flagged_docs)}**. "
        f"Migration log warnings (informational, not findings): {warns}.",
        "",
        "## Findings by severity", "", "| Severity | Count |", "|---|---|",
        *[f"| {s} | {by_sev[s]} |" for s in ("critical", "major", "minor") if by_sev[s]],
        "",
        "## Findings by type", "", "| Type | Count |", "|---|---|",
        *[f"| {t} | {n} |" for t, n in sorted(by_type.items())],
        "",
        "## All findings", "",
        "A person reviews every row. Fill in the review columns in `reconciliation_findings.csv`. "
        "The tool does not change, delete or restore anything.", "",
        "| ID | Severity | Type | Documents | Detail |", "|---|---|---|---|---|",
    ]
    for f in findings:
        names = f["file_names"].replace("|", "/").replace(";", "<br>")
        lines.append(f"| {f['finding_id']} | {f['severity']} | {f['issue_type']} | {names} | {f['detail'].replace('|', '/')} |")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    p = argparse.ArgumentParser(description="Compare source and target inventories of a migration. Read-only.")
    p.add_argument("--source", default=root / "data/synthetic/source_inventory.csv")
    p.add_argument("--target", default=root / "data/synthetic/target_inventory.csv")
    p.add_argument("--log", default=root / "data/synthetic/migration_log.csv")
    p.add_argument("--out-dir", default=root / "reports")
    args = p.parse_args(argv)
    try:
        source, target, log, findings = run(args.source, args.target, args.log)
    except (OSError, ValueError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    fingerprints = {Path(x).name: file_fingerprint(x) for x in (args.source, args.target, args.log)}
    write_csv(findings, out / "reconciliation_findings.csv")
    write_markdown(findings, out / "reconciliation_report.md", source, target, log, fingerprints)
    print(f"Source {len(source)} | Target {len(target)} | Findings {len(findings)}")
    for f in findings:
        print(f"  {f['finding_id']} [{f['severity']:8}] {f['issue_type']:26} {f['file_names']}")
    print(f"Reports written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
