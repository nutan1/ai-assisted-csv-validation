#!/usr/bin/env python3
"""
Rule-based checks on a User Requirements Specification (Phase 3).

Finds the weaknesses a rule can find: vague wording, weak modal verbs, open-ended lists, compound
requirements, near-verbatim duplicates, and expected topics that no requirement covers.

What it deliberately does NOT do: judge whether two requirements mean the same thing in different words,
or whether two requirements contradict each other. Those need judgement, so they go to the AI step
and then to a person.

Design rules (see docs/intended-use-and-risk-assessment.md, section 8):
  * Deterministic. Same input gives the same findings. No AI, no randomness.
  * Read-only. It reports and never edits the URS.
  * It never reads the answer key. The key is used only by evaluation scripts.
  * Word lists and the similarity threshold are fixed constants, set before any evaluation.

Standard library only. Python 3.9+.

Usage:
    python src/urs_checks.py
    python src/urs_checks.py --urs path/to/urs.csv --out-dir reports
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_URS = ROOT / "data" / "urs" / "urs.csv"
URS_COLUMNS = ["req_id", "category", "requirement_text"]

VAGUE_TERMS = ["fast", "quick", "quickly", "user-friendly", "user friendly", "easy", "easily", "intuitive",
               "appropriate", "adequate", "sufficient", "scalable", "flexible", "robust", "reasonable",
               "as needed", "as required", "where possible", "future", "modern", "efficient", "seamless"]
WEAK_MODALS = ["should", "may", "could", "might", "would"]
OPEN_ENDED_PATTERNS = [r"\betc\b", r"\band so on\b", r"\bincluding but not limited to\b", r"\bsuch as\b",
                       r"and/or", r"\be\.g\b"]
STOPWORDS = {"the", "a", "an", "of", "to", "into", "in", "on", "for", "and", "or", "by", "with", "from", "is", "are",
             "be", "that", "which", "when", "can", "system", "shall", "it", "its", "at", "as"}
NEAR_DUPLICATE_THRESHOLD = 0.5

# Topics a GxP document-management URS is expected to cover: (topic, keywords found in requirement text)
EXPECTED_TOPICS = {
    "audit_trail": ["audit trail", "audit log"],
    "electronic_signature": ["electronic signature", "electronically signed", "e-signature"],
    "access_control": ["access", "permission"],
    "version_control": ["version"],
    "data_migration": ["migrat"],
    "backup_restore": ["backup", "back up", "back-up", "restore", "restoration", "disaster recovery"],
    "retention": ["retention", "archive", "archiving", "archival"],
}

FINDING_COLUMNS = ["finding_id", "issue_type", "req_ids", "topic", "matched_text", "detail"]


# ------------------------------------------------------------------ loading
def load_urs(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in URS_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{Path(path).name}: missing required columns: {', '.join(missing)}")
        rows = list(reader)
    seen = set()
    for n, row in enumerate(rows, start=2):
        rid = (row.get("req_id") or "").strip()
        if not rid:
            raise ValueError(f"{Path(path).name} line {n}: empty req_id")
        if rid in seen:
            raise ValueError(f"{Path(path).name} line {n}: duplicate req_id {rid}")
        seen.add(rid)
        row["req_id"] = rid
        row["requirement_text"] = (row.get("requirement_text") or "").strip()
    return rows


# ------------------------------------------------------------------ helpers
def _term_regex(term):
    return re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", re.IGNORECASE)


def tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS}


def jaccard(a, b):
    return len(a & b) / len(a | b) if (a | b) else 0.0


def _finding(issue_type, req_ids, detail, matched="", topic=""):
    return {"issue_type": issue_type, "req_ids": ";".join(req_ids), "topic": topic,
            "matched_text": matched, "detail": detail}


# ------------------------------------------------------------------ checks
def check_requirement(row):
    """Checks that look at one requirement on its own."""
    rid, text = row["req_id"], row["requirement_text"]
    findings = []
    if not text:
        return [_finding("empty_requirement", [rid], "The requirement text is empty.")]

    vague = [t for t in VAGUE_TERMS if _term_regex(t).search(text)]
    if vague:
        findings.append(_finding("vague_term", [rid], "Vague wording with no measurable target: " + ", ".join(vague) + ".",
                                 matched=", ".join(vague)))

    weak = sorted({m.group(0).lower() for m in re.finditer(r"\b(" + "|".join(WEAK_MODALS) + r")\b", text, re.IGNORECASE)})
    if weak:
        findings.append(_finding("weak_modal", [rid], "Optional wording instead of 'shall': " + ", ".join(weak) + ".",
                                 matched=", ".join(weak)))

    open_hits = [m.group(0) for p in OPEN_ENDED_PATTERNS for m in re.finditer(p, text, re.IGNORECASE)]
    if open_hits:
        findings.append(_finding("open_ended_list", [rid], "Open-ended wording leaves the scope undefined: " + ", ".join(open_hits) + ".",
                                 matched=", ".join(open_hits)))

    shalls = len(re.findall(r"\bshall\b", text, re.IGNORECASE))
    if shalls > 1:
        findings.append(_finding("compound_requirement", [rid], f"{shalls} 'shall' statements in one requirement. Split it so each can be tested alone.",
                                 matched=f"{shalls} x shall"))
    if shalls == 0 and not weak:
        findings.append(_finding("no_mandatory_verb", [rid], "No 'shall'. It is unclear whether the requirement is mandatory."))
    return findings


def check_near_duplicates(rows, threshold=NEAR_DUPLICATE_THRESHOLD):
    """Pairs whose content words overlap strongly. Catches copies, not paraphrases."""
    toks = [(r["req_id"], tokens(r["requirement_text"])) for r in rows]
    findings = []
    for i in range(len(toks)):
        for j in range(i + 1, len(toks)):
            score = jaccard(toks[i][1], toks[j][1])
            if score >= threshold:
                findings.append(_finding("near_duplicate", [toks[i][0], toks[j][0]],
                                         f"Word overlap {score:.2f} (threshold {threshold}). Likely the same requirement.",
                                         matched=f"{score:.2f}"))
    return findings


def check_topic_coverage(rows):
    corpus = " ".join(r["requirement_text"].lower() for r in rows)
    findings = []
    for topic, keywords in EXPECTED_TOPICS.items():
        if not any(k in corpus for k in keywords):
            findings.append(_finding("missing_topic", [], f"No requirement mentions {topic.replace('_', ' ')}.", topic=topic))
    return findings


def run_checks(rows):
    findings = []
    for row in rows:
        findings += check_requirement(row)
    findings += check_near_duplicates(rows)
    findings += check_topic_coverage(rows)
    findings.sort(key=lambda f: (f["issue_type"], f["req_ids"], f["topic"]))
    for n, f in enumerate(findings, start=1):
        f["finding_id"] = f"F-{n:03d}"
    return findings


# ------------------------------------------------------------------ answer-key helpers (used by evaluation, never by the checks)
def parse_alternatives(field):
    """'URS-003;URS-013|URS-012;URS-013' -> [{'URS-003','URS-013'}, {'URS-012','URS-013'}]"""
    return [frozenset(x.strip() for x in alt.split(";") if x.strip()) for alt in field.split("|") if alt.strip()]


def load_key(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


KEY_TO_AI_TYPES = {"paraphrased_duplicate": {"duplicate"}, "near_duplicate": {"duplicate"},
                   "contradiction": {"contradiction"}, "vague_term": {"ambiguity"}, "weak_modal": {"ambiguity"},
                   "open_ended_list": {"ambiguity"}, "compound_requirement": {"ambiguity"}}


def rule_finding_matches(finding, key_row):
    if finding["issue_type"] != key_row["issue_type"]:
        return False
    if key_row["issue_type"] == "missing_topic":
        return finding["topic"] == key_row["topic"]
    ids = frozenset(x for x in finding["req_ids"].split(";") if x)
    return ids in parse_alternatives(key_row["req_ids"])


def ai_issue_matches(issue, key_row):
    """An AI flag matches a key row when the type fits and the flagged requirements include the key's set."""
    if issue["type"] not in KEY_TO_AI_TYPES.get(key_row["issue_type"], set()):
        return False
    flagged = frozenset(issue["req_ids"])
    return any(alt <= flagged for alt in parse_alternatives(key_row["req_ids"]))


# ------------------------------------------------------------------ output
def write_findings_csv(findings, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FINDING_COLUMNS)
        w.writeheader()
        w.writerows(findings)


def write_report(findings, rows, path):
    by_type = defaultdict(int)
    for f in findings:
        by_type[f["issue_type"]] += 1
    flagged = {r for f in findings for r in f["req_ids"].split(";") if r}
    lines = ["# URS rule check report", "",
             "Deterministic rules only. No AI was used. A person reviews every finding.", "",
             f"Requirements checked: **{len(rows)}**. Requirements with at least one finding: **{len(flagged)}**. "
             f"Topic gaps: **{sum(1 for f in findings if f['issue_type'] == 'missing_topic')}**.", "",
             "## Findings by type", "", "| Type | Count |", "|---|---|",
             *[f"| {t} | {n} |" for t, n in sorted(by_type.items())], "",
             "## All findings", "", "| ID | Type | Requirements or topic | Detail |", "|---|---|---|---|",
             *[f"| {f['finding_id']} | {f['issue_type']} | {f['req_ids'] or f['topic']} | {f['detail']} |" for f in findings], "",
             "## Not checked by rules", "",
             "Requirements that mean the same thing in different words, and requirements that contradict each other, "
             "need judgement. They are handled in the AI drafting step and then by a person."]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description="Rule-based checks on a URS. Read-only.")
    p.add_argument("--urs", default=DEFAULT_URS)
    p.add_argument("--out-dir", default=ROOT / "reports")
    args = p.parse_args(argv)
    try:
        rows = load_urs(args.urs)
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    findings = run_checks(rows)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_findings_csv(findings, out / "urs_rule_findings.csv")
    write_report(findings, rows, out / "urs_rule_report.md")
    print(f"{len(rows)} requirements | {len(findings)} findings")
    for f in findings:
        print(f"  {f['finding_id']} {f['issue_type']:22} {f['req_ids'] or f['topic']}")
    print(f"Reports written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
