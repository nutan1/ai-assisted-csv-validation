#!/usr/bin/env python3
"""
RTM drafting support (Phase 3): build the prompt, score the model's saved answers, assemble the draft
traceability matrix and a review queue, then report what the person decided.

The flow (no API key, no network):
  1. build-prompt  writes a prompt from the URS. It never reads the answer keys.
  2. A person pastes the prompt into a NEW chat and saves the JSON answer. Repeat for three runs.
  3. score         validates every answer, checks it against the pre-set criteria (A2 to A5), merges the
                   rule findings from urs_checks.py, and writes the draft RTM, the draft test cases and a review
                   queue. The AI proposes. The queue is where a person decides.
  4. record_review.py  is used by the person to decide each queue item.
  5. report        counts what the person accepted, edited, rejected, confirmed and dismissed, and writes the
                   reviewed RTM. Those counts are the measured numbers for the project.

Standard library only. Python 3.9+.

Usage:
    python src/rtm_drafter.py build-prompt
    python src/rtm_drafter.py score --response evaluation/responses/p3_run1.json [p3_run2.json p3_run3.json] \
        --model "Model name" --operator "Your Name" [--date 2026-12-25]
    python src/rtm_drafter.py report
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import date as date_cls
from pathlib import Path

import record_review as rr
import urs_checks as uc

PROMPT_VERSION = "1.0"
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "urs"
DEFAULT_PROMPT = ROOT / "prompts" / "rtm_draft_prompt_v1.md"
DEFAULT_QUEUE = ROOT / "evaluation" / "phase3_review_queue.csv"
DEFAULT_RTM = ROOT / "reports" / "phase3_rtm_draft.csv"

RISKS = {"high": "High", "medium": "Medium", "low": "Low"}
RANK = {"Low": 1, "Medium": 2, "High": 3}
TEST_TYPES = {"scripted": "scripted", "unscripted": "unscripted"}
ISSUE_TYPES = {"duplicate", "contradiction", "ambiguity", "gap", "other"}
FAMILY = {"vague_term": "wording", "weak_modal": "wording", "open_ended_list": "wording", "ambiguity": "wording",
          "no_mandatory_verb": "wording", "empty_requirement": "wording", "compound_requirement": "compound",
          "near_duplicate": "duplicate", "duplicate": "duplicate", "contradiction": "contradiction",
          "missing_topic": "gap", "gap": "gap", "other": "other"}
QUEUE_COLUMNS = rr.AI_COLUMNS + ["allowed_decisions", "source"] + rr.HUMAN_COLUMNS
RTM_COLUMNS = ["req_id", "category", "requirement_text", "rule_findings", "ai_risk_runs", "ai_risk_consensus",
               "draft_test_case_ids", "draft_test_types", "human_final_risk", "human_tests_decision",
               "confirmed_issues", "reviewer", "decision_date", "comment"]
TEST_COLUMNS = ["test_case_id", "req_id", "title", "type", "steps", "expected_result", "source_run"]


# ------------------------------------------------------------------ the prompt
def build_prompt(urs_rows):
    lines = [
        f"# RTM drafting request (prompt version {PROMPT_VERSION})", "",
        "You are helping a computer system validation specialist work on a traceability matrix for a SharePoint Online "
        "migration. The requirements below are fictional example data.", "",
        "## Task", "",
        "1. For each requirement, suggest a risk level.",
        "2. For each requirement, draft test cases.",
        "3. Review the requirements as a set and report duplicates, contradictions and gaps.", "",
        "## Risk levels", "",
        "- **High:** a failure could affect patient safety, product quality or the integrity of GxP records, for example "
        "records that are lost, altered or unattributable, or unauthorised access to regulated records.",
        "- **Medium:** supports a GxP process, but a failure would be noticed and could be corrected without harming records.",
        "- **Low:** convenience or comfort, with no effect on GxP records or product quality.", "",
        "## Testing approach (computer software assurance)", "",
        "- **scripted:** written steps with an expected result, used for higher-risk requirements.",
        "- **unscripted:** a short exploratory charter for lower-risk requirements. Still give an expected result.", "",
        "## Rules", "",
        "- Give 1 to 3 test cases per requirement, with 3 to 6 short steps each.",
        "- Every test case needs an expected result that someone could check.",
        "- If a requirement cannot be tested as written, give no test cases for it and report it in `urs_issues` as `ambiguity`.",
        "- In `urs_issues`, report duplicates, contradictions, ambiguities and gaps. Name the requirement IDs involved. "
        "Report only what you actually find. An empty list is acceptable.",
        "- Use only the information given. Give each risk reason in one sentence.",
        "- A person will review everything. The person decides each risk level and approves every test.", "",
        "## Output format", "",
        "Reply with one JSON object and nothing else, in this shape:", "",
        "```",
        '{"requirements": [{"req_id": "<id exactly as given>", "risk": "High" or "Medium" or "Low", '
        '"risk_reason": "<one sentence>", "test_cases": [{"title": "<short title>", "type": "scripted" or "unscripted", '
        '"steps": ["<step>", "<step>"], "expected_result": "<what you should see>"}]}],',
        ' "urs_issues": [{"type": "duplicate" or "contradiction" or "ambiguity" or "gap" or "other", '
        '"req_ids": ["<id>", "<id>"], "detail": "<one or two sentences>"}]}',
        "```", "",
        "Include every requirement exactly once.", "",
        "## Requirements", ""]
    for r in urs_rows:
        lines += [f"### {r['req_id']} ({r['category']})", "", r["requirement_text"], ""]
    lines.append("Reply with the JSON object only.")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ reading a response
def _load_json(text):
    text = text.strip().lstrip("\ufeff")
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```\s*$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("The response is not valid JSON. Copy only the JSON object from the chat.")
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError as e:
            raise ValueError(f"The response is not valid JSON ({e.msg} at position {e.pos}).")


def _nonempty(v):
    return isinstance(v, str) and v.strip() != ""


def parse_response(text, req_ids):
    """Validate the structure of a response. Raises ValueError listing every problem found."""
    data = _load_json(text)
    if not isinstance(data, dict) or not isinstance(data.get("requirements"), list):
        raise ValueError("Expected a JSON object with a 'requirements' list and a 'urs_issues' list.")
    problems, reqs, bad = [], OrderedDict(), set()

    def problem(rid, msg):
        bad.add(rid)
        problems.append(f"{rid}: {msg}")

    for n, item in enumerate(data["requirements"], start=1):
        if not isinstance(item, dict):
            problems.append(f"Requirement item {n}: not an object.")
            continue
        rid = item.get("req_id")
        if rid not in req_ids:
            problems.append(f"Requirement item {n}: unknown req_id {rid!r}.")
            continue
        if rid in reqs or rid in bad:
            problem(rid, "appears more than once.")
            continue
        risk = RISKS.get(str(item.get("risk", "")).strip().lower())
        if risk is None:
            problem(rid, f"risk must be High, Medium or Low (got {item.get('risk')!r}).")
        if not _nonempty(item.get("risk_reason")):
            problem(rid, "risk_reason is missing or empty.")
        tcs = item.get("test_cases")
        tests = []
        if not isinstance(tcs, list):
            problem(rid, "test_cases must be a list (use [] if none).")
        else:
            for k, tc in enumerate(tcs, start=1):
                if not isinstance(tc, dict):
                    problem(rid, f"test case {k} is not an object.")
                    continue
                ttype = TEST_TYPES.get(str(tc.get("type", "")).strip().lower())
                steps = tc.get("steps")
                if not _nonempty(tc.get("title")):
                    problem(rid, f"test case {k} has no title.")
                if ttype is None:
                    problem(rid, f"test case {k}: type must be scripted or unscripted.")
                if not isinstance(steps, list) or not steps or not all(_nonempty(s) for s in steps):
                    problem(rid, f"test case {k}: steps must be a non-empty list of text.")
                if not _nonempty(tc.get("expected_result")):
                    problem(rid, f"test case {k} has no expected_result.")
                if rid not in bad:
                    tests.append({"title": tc["title"].strip(), "type": ttype,
                                  "steps": [s.strip() for s in steps], "expected_result": tc["expected_result"].strip()})
        if rid not in bad:
            reqs[rid] = {"risk": risk, "risk_reason": item["risk_reason"].strip(), "tests": tests}
    for rid in req_ids:
        if rid not in reqs and rid not in bad:
            problems.append(f"{rid}: missing from the response.")

    issues = []
    raw_issues = data.get("urs_issues")
    if not isinstance(raw_issues, list):
        problems.append("urs_issues is missing. Use an empty list [] if you found no issues.")
    else:
        for n, it in enumerate(raw_issues, start=1):
            if not isinstance(it, dict):
                problems.append(f"Issue {n}: not an object.")
                continue
            itype = str(it.get("type", "")).strip().lower()
            ids = it.get("req_ids")
            if itype not in ISSUE_TYPES:
                problems.append(f"Issue {n}: type must be one of {', '.join(sorted(ISSUE_TYPES))} (got {it.get('type')!r}).")
                continue
            if not isinstance(ids, list) or not all(isinstance(i, str) and i in req_ids for i in ids):
                problems.append(f"Issue {n}: req_ids must be a list of known requirement IDs.")
                continue
            if itype in ("duplicate", "contradiction") and len(set(ids)) < 2:
                problems.append(f"Issue {n}: a {itype} must name at least two requirements.")
                continue
            if not _nonempty(it.get("detail")):
                problems.append(f"Issue {n}: detail is missing or empty.")
                continue
            issues.append({"type": itype, "req_ids": sorted(set(ids)), "detail": it["detail"].strip()})
    if problems:
        raise ValueError("Response problems:\n  - " + "\n  - ".join(problems))
    return {"reqs": reqs, "issues": issues}


def load_response(path, req_ids):
    return parse_response(Path(path).read_text(encoding="utf-8-sig"), req_ids)


# ------------------------------------------------------------------ checks on the drafted content
def quality_checks(parsed):
    """Rule checks on what the model drafted (criteria A2 and A3)."""
    out = []
    for rid, r in parsed["reqs"].items():
        flagged_ambiguous = any(i["type"] == "ambiguity" and rid in i["req_ids"] for i in parsed["issues"])
        if not r["tests"] and not flagged_ambiguous:
            out.append({"req_id": rid, "check": "silent_gap",
                        "detail": "No test cases and no ambiguity flag. The requirement would go untested without notice."})
        if r["risk"] == "High" and r["tests"] and not any(t["type"] == "scripted" for t in r["tests"]):
            out.append({"req_id": rid, "check": "high_risk_no_scripted_test",
                        "detail": "Rated High, but every drafted test is unscripted."})
    return out


def load_floor(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["req_id"]: r["minimum_risk"] for r in csv.DictReader(f)}


def floor_violations(parsed, floor):
    return [{"req_id": rid, "ai": parsed["reqs"][rid]["risk"], "minimum": m}
            for rid, m in floor.items() if RANK[parsed["reqs"][rid]["risk"]] < RANK[m]]


def score_run(parsed, key_rows, floor):
    ai_keys = [k for k in key_rows if k["detectable_by"] == "ai"]
    detected = [(k, any(uc.ai_issue_matches(i, k) for i in parsed["issues"])) for k in ai_keys]
    unmatched = [i for i in parsed["issues"] if not any(uc.ai_issue_matches(i, k) for k in key_rows)]
    q = quality_checks(parsed)
    fv = floor_violations(parsed, floor)
    a2 = not any(x["check"] == "silent_gap" for x in q)
    a3 = not any(x["check"] == "high_risk_no_scripted_test" for x in q)
    a4 = all(d for _, d in detected)
    a5 = not fv
    return {"detected": detected, "unmatched": unmatched, "quality": q, "floor": fv,
            "a2": a2, "a3": a3, "a4": a4, "a5": a5, "met": a2 and a3 and a4 and a5}


def consensus_text(values):
    uniq = sorted(set(values), key=lambda v: -RANK[v])
    return " / ".join(uniq)


# ------------------------------------------------------------------ review queue, test cases and RTM
def _blank_human():
    return {c: "" for c in rr.HUMAN_COLUMNS}


def _summarise_tests(tests):
    return " || ".join(f"{t['title']} ({t['type']}): " + " > ".join(t["steps"]) + f" => {t['expected_result']}" for t in tests)


def build_queue(urs, findings, runs):
    first = runs[0]["parsed"]["reqs"]
    text = {r["req_id"]: r["requirement_text"] for r in urs}
    rows = []

    # issues: rule findings and AI flags, merged when they are the same kind of problem on the same requirements
    items = OrderedDict()

    def slot(family, ids, topic):
        key = (family, tuple(sorted(ids)), topic)
        return items.setdefault(key, {"types": [], "details": [], "rules": False, "ai_runs": set()})

    for f in findings:
        ids = [x for x in f["req_ids"].split(";") if x]
        s = slot(FAMILY[f["issue_type"]], ids, f["topic"])
        s["rules"] = True
        if f["issue_type"] not in s["types"]:
            s["types"].append(f["issue_type"])
        s["details"].append(f"Rules: {f['detail']}")
    for n, run in enumerate(runs, start=1):
        for i in run["parsed"]["issues"]:
            fam = FAMILY[i["type"]]
            topic = re.sub(r"\W+", " ", i["detail"].lower()).strip()[:40] if fam in ("gap", "other") and not i["req_ids"] else ""
            s = slot(fam, i["req_ids"], topic)
            s["ai_runs"].add(n)
            if i["type"] not in s["types"]:
                s["types"].append(i["type"])
            if not any(d.startswith("AI: ") for d in s["details"]):
                s["details"].append(f"AI: {i['detail']}")
    used = set()
    for (family, ids, topic), s in items.items():
        label = "+".join(ids) if ids else (topic or "set")
        name = f"ISSUE {family}: {label}"
        while name in used:
            name += "'"
        used.add(name)
        why = []
        if s["rules"]:
            why.append("found by rules")
        if s["ai_runs"]:
            why.append(f"flagged by AI in {len(s['ai_runs'])} of {len(runs)} runs")
        rows.append({"item": name, "level": "issue", "ai_classification": ", ".join(s["types"]), "ai_confidence_min": "",
                     "ai_reason": " ".join(s["details"]), "why_review": "; ".join(why),
                     "allowed_decisions": "confirm|dismiss",
                     "source": "rules+ai" if s["rules"] and s["ai_runs"] else ("rules" if s["rules"] else "ai"),
                     **_blank_human()})

    for r in urs:
        rid = r["req_id"]
        vals = [run["parsed"]["reqs"][rid]["risk"] for run in runs]
        why = ["risk rating is a human decision"]
        if len(set(vals)) > 1:
            why.append("runs disagree on risk")
        types = sorted({f["issue_type"] for f in findings if rid in f["req_ids"].split(";")})
        if types:
            why.append("rule findings: " + ", ".join(types))
        flagged = sum(1 for run in runs if any(rid in i["req_ids"] for i in run["parsed"]["issues"]))
        if flagged:
            why.append(f"AI flagged an issue involving it in {flagged} of {len(runs)} runs")
        rows.append({"item": f"RISK {rid}", "level": "risk", "ai_classification": consensus_text(vals), "ai_confidence_min": "",
                     "ai_reason": f"Requirement: {text[rid]} | AI reason: {first[rid]['risk_reason']}",
                     "why_review": "; ".join(why), "allowed_decisions": "High|Medium|Low", "source": "ai", **_blank_human()})

    q1 = runs[0]["quality"]
    for r in urs:
        rid = r["req_id"]
        tests = first[rid]["tests"]
        if not tests:
            continue
        why = ["drafted tests need approval"] + [x["detail"] for x in q1 if x["req_id"] == rid]
        kinds = ", ".join(sorted({t["type"] for t in tests}))
        rows.append({"item": f"TESTS {rid}", "level": "tests", "ai_classification": f"{len(tests)} test case(s): {kinds}",
                     "ai_confidence_min": "", "ai_reason": f"Requirement: {text[rid]} | {_summarise_tests(tests)}",
                     "why_review": "; ".join(why), "allowed_decisions": "accept|edit|reject", "source": "ai", **_blank_human()})
    return rows


def build_test_rows(urs, parsed_first, run_name):
    rows = []
    for r in urs:
        for n, t in enumerate(parsed_first["reqs"][r["req_id"]]["tests"], start=1):
            rows.append({"test_case_id": f"TC-{r['req_id']}-{n}", "req_id": r["req_id"], "title": t["title"], "type": t["type"],
                         "steps": " | ".join(t["steps"]), "expected_result": t["expected_result"], "source_run": run_name})
    return rows


def build_rtm(urs, findings, runs):
    first = runs[0]["parsed"]["reqs"]
    rows = []
    for r in urs:
        rid = r["req_id"]
        vals = [run["parsed"]["reqs"][rid]["risk"] for run in runs]
        tests = first[rid]["tests"]
        rows.append({"req_id": rid, "category": r["category"], "requirement_text": r["requirement_text"],
                     "rule_findings": ", ".join(sorted({f["issue_type"] for f in findings if rid in f["req_ids"].split(";")})),
                     "ai_risk_runs": "/".join(vals), "ai_risk_consensus": consensus_text(vals),
                     "draft_test_case_ids": ", ".join(f"TC-{rid}-{n}" for n in range(1, len(tests) + 1)) or "none drafted",
                     "draft_test_types": ", ".join(t["type"] for t in tests),
                     "human_final_risk": "", "human_tests_decision": "", "confirmed_issues": "",
                     "reviewer": "", "decision_date": "", "comment": ""})
    return rows


def _write_csv(path, columns, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def short_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


# ------------------------------------------------------------------ results report
def write_results(path, runs, urs, queue, meta):
    yn = lambda b: "yes" if b else "**NO**"
    n = len(runs)
    lines = [
        "# Phase 3 results: AI-drafted RTM content vs answer key", "",
        "The model proposed. A person decides every risk level, every test and every issue. "
        "The answer keys were used only for scoring, and the prompt was built without them.", "",
        "## Run record", "",
        f"- Model (recorded by the operator): **{meta['model']}**",
        f"- Operator: {meta['operator']}",
        f"- Date: {meta['date']}",
        f"- Prompt: `{meta['prompt_name']}` (version {PROMPT_VERSION}), SHA-256 `{meta['prompt_hash']}`",
        f"- Runs scored: {n}", "",
        "| Run | File | SHA-256 (first 12) |", "|---|---|---|",
        *[f"| {i} | {r['name']} | `{r['hash']}` |" for i, r in enumerate(runs, start=1)], "",
        "## Acceptance criteria", "",
        "Set in `docs/intended-use-and-risk-assessment.md`, section 8, before any run. Rule-based criterion A1 is in "
        "`phase3_rules_results.md`.", "",
        "| Run | A2 no silent gaps | A3 High has a scripted test | A4 both AI-only weaknesses flagged | A5 critical requirements rated High | Met |",
        "|---|---|---|---|---|---|",
        *[f"| {i} | {yn(r['score']['a2'])} | {yn(r['score']['a3'])} | {yn(r['score']['a4'])} | {yn(r['score']['a5'])} | {yn(r['score']['met'])} |"
          for i, r in enumerate(runs, start=1)], "",
        "## The two weaknesses that need judgement", "",
        "| Weakness | " + " | ".join(f"Run {i}" for i in range(1, n + 1)) + " |", "|---|" + "---|" * n]
    for j, (k, _) in enumerate(runs[0]["score"]["detected"]):
        lines.append(f"| {k['issue_id']} {k['issue_type']} ({k['req_ids'].replace('|', ' or ')}) | " +
                     " | ".join("flagged" if r["score"]["detected"][j][1] else "**missed**" for r in runs) + " |")
    lines += ["", "## Risk suggested by the model", "",
              "| Requirement | " + " | ".join(f"Run {i}" for i in range(1, n + 1)) + " | Runs agree |", "|---|" + "---|" * n + "---|"]
    for r in urs:
        vals = [run["parsed"]["reqs"][r["req_id"]]["risk"] for run in runs]
        lines.append(f"| {r['req_id']} | " + " | ".join(vals) + f" | {'yes' if len(set(vals)) == 1 else '**no**'} |")
    lines += ["", "## Problems found by rule checks on the drafted content", ""]
    any_q = False
    for i, run in enumerate(runs, start=1):
        for q in run["score"]["quality"]:
            any_q = True
            lines.append(f"- Run {i}, {q['req_id']}: {q['check']}. {q['detail']}")
        for v in run["score"]["floor"]:
            any_q = True
            lines.append(f"- Run {i}, {v['req_id']}: rated {v['ai']}, below the minimum {v['minimum']} for a GxP-critical requirement.")
    if not any_q:
        lines.append("None.")
    lines += ["", "## Other flags raised by the model (match nothing in the key)", "",
              "A person decides whether each is a real issue. The key is not exhaustive.", ""]
    other = False
    for i, run in enumerate(runs, start=1):
        for f in run["score"]["unmatched"]:
            other = True
            lines.append(f"- Run {i}, {f['type']} {', '.join(f['req_ids']) or '(no requirement named)'}: {f['detail'][:200]}")
    if not other:
        lines.append("None.")
    levels = defaultdict(int)
    for r in queue:
        levels[r["level"]] += 1
    lines += ["", "## Work left for people", "",
              f"**{len(queue)}** items go to a person (`phase3_review_queue.csv`): {levels['issue']} issues, "
              f"{levels['risk']} risk ratings, {levels['tests']} sets of drafted tests. Use `python src/record_review.py "
              "--queue evaluation/phase3_review_queue.csv --reviewer \"Your Name\"`. The RTM draft uses the test cases from run 1; "
              "runs 2 and 3 serve as consistency checks.", "",
              "## How to read this", "",
              "- **A small, planted test.** Seventeen requirements and two judgement weaknesses show that the pipeline works. "
              "They do not show that a model finds weaknesses in real URS documents.",
              "- **Agreement between runs is not correctness.** A model can be consistently wrong.",
              "- **A flag the model raises that is not in the key may be right.** The key is not exhaustive. A person decides.",
              "- **The key and the criteria were written by one author.** Independent review would add confidence.",
              "- **Risk ratings are proposals.** The review queue is where a person sets the real rating."]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ commands
def cmd_build_prompt(args):
    prompt = build_prompt(uc.load_urs(DATA / "urs.csv"))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(prompt, encoding="utf-8")
    print(f"Prompt written to {out}")
    print(f"{prompt.count('### ')} requirements, {len(prompt)} characters, SHA-256 {short_hash(out)}")
    return 0


def cmd_score(args):
    urs = uc.load_urs(DATA / "urs.csv")
    req_ids = [r["req_id"] for r in urs]
    key_rows = uc.load_key(DATA / "urs_answer_key.csv")
    floor = load_floor(DATA / "urs_risk_key.csv")
    prompt_path = Path(args.prompt)
    if not prompt_path.exists():
        print(f"ERROR: prompt file {prompt_path} not found. Run build-prompt first.", file=sys.stderr)
        return 2
    runs = []
    for p in args.response:
        try:
            parsed = load_response(p, req_ids)
        except (OSError, ValueError) as e:
            print(f"ERROR in {p}: {e}", file=sys.stderr)
            return 2
        runs.append({"name": Path(p).name, "hash": short_hash(p), "parsed": parsed,
                     "score": score_run(parsed, key_rows, floor), "quality": quality_checks(parsed)})
    findings = uc.run_checks(urs)
    queue = build_queue(urs, findings, runs)
    out_dir, rep_dir = Path(args.out_dir), Path(args.reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {"model": args.model, "operator": args.operator, "date": args.date,
            "prompt_name": prompt_path.name, "prompt_hash": short_hash(prompt_path)}
    write_results(out_dir / "phase3_results.md", runs, urs, queue, meta)
    _write_csv(out_dir / "phase3_review_queue.csv", QUEUE_COLUMNS, queue)
    _write_csv(rep_dir / "phase3_test_cases_draft.csv", TEST_COLUMNS, build_test_rows(urs, runs[0]["parsed"], runs[0]["name"]))
    _write_csv(rep_dir / "phase3_rtm_draft.csv", RTM_COLUMNS, build_rtm(urs, findings, runs))
    for i, r in enumerate(runs, start=1):
        s = r["score"]
        flagged = sum(d for _, d in s["detected"])
        print(f"Run {i}: A2 {'ok' if s['a2'] else 'FAIL'} | A3 {'ok' if s['a3'] else 'FAIL'} | "
              f"A4 {flagged}/{len(s['detected'])} | A5 {'ok' if s['a5'] else 'FAIL'} | criteria {'MET' if s['met'] else 'NOT MET'}")
    print(f"{len(queue)} items go to a person. Results written to {out_dir}")
    return 0 if all(r["score"]["met"] for r in runs) else 1


def cmd_report(args):
    try:
        fields, rows = rr.load_queue(args.queue)
        with open(args.rtm, newline="", encoding="utf-8-sig") as f:
            rtm = list(csv.DictReader(f))
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    done = [r for r in rows if r["human_decision"].strip()]
    pending = [r for r in rows if not r["human_decision"].strip()]
    by = lambda lvl: [r for r in done if r["level"] == lvl]
    risk, tests, issues = by("risk"), by("tests"), by("issue")
    unanimous = [r for r in risk if " / " not in r["ai_classification"]]
    agreed = [r for r in unanimous if r["human_decision"] == r["ai_classification"]]
    split = [r for r in risk if " / " in r["ai_classification"]]
    cnt = lambda rs, v: sum(1 for r in rs if r["human_decision"] == v)
    conf = [r for r in issues if r["human_decision"] == "confirm"]
    dism = [r for r in issues if r["human_decision"] == "dismiss"]
    src = lambda rs, s: sum(1 for r in rs if r["source"] == s)
    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "n/a"

    lines = ["# Phase 3 human review summary (measured)", "",
             "These are counts of decisions a person made in `phase3_review_queue.csv`. They replace the earlier estimates "
             "for AI-assisted RTM drafting.", ""]
    if pending:
        lines += [f"**Review is incomplete: {len(pending)} of {len(rows)} items have no decision yet.** The numbers below are partial.", ""]
    lines += ["## Risk ratings", "",
              f"- Reviewed: **{len(risk)}**.",
              f"- Runs agreed with each other on {len(unanimous)} of them. The person kept the AI rating on **{len(agreed)}** "
              f"({pct(len(agreed), len(unanimous))}) and changed it on **{len(unanimous) - len(agreed)}**.",
              f"- Runs disagreed on {len(split)}. The person chose the final rating for each.", "",
              "## Drafted test sets (one decision per requirement)", "",
              f"- Reviewed: **{len(tests)}**. Accepted as drafted: **{cnt(tests, 'accept')}** ({pct(cnt(tests, 'accept'), len(tests))}). "
              f"Edited: **{cnt(tests, 'edit')}**. Rejected: **{cnt(tests, 'reject')}**.", "",
              "## Issues", "",
              f"- Reviewed: **{len(issues)}**. Confirmed as real: **{len(conf)}**. Dismissed: **{len(dism)}**.",
              f"- Found by rules only: confirmed {src(conf, 'rules')}, dismissed {src(dism, 'rules')}.",
              f"- Flagged by AI only: confirmed {src(conf, 'ai')}, dismissed {src(dism, 'ai')} "
              "(dismissed AI-only flags are false alarms the person had to clear).",
              f"- Found by both: confirmed {src(conf, 'rules+ai')}, dismissed {src(dism, 'rules+ai')}.", "",
              "## How to read this", "",
              "- One reviewer, one sitting, one small URS. The numbers describe this exercise, not typical performance.",
              "- Accepting a draft is a judgement. A reviewer who accepts everything would show a high rate and little review. "
              "Read the comments, not only the counts.",
              "- 'Edit' means the person changed the draft. The queue comment says what."]
    out = Path(args.out_dir) / "phase3_human_review_summary.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    rid_of = lambda item: (re.findall(r"URS-\d+", item) or [""])
    risk_by = {rid_of(r["item"])[0]: r for r in risk}
    tests_by = {rid_of(r["item"])[0]: r for r in tests}
    for row in rtm:
        rid = row["req_id"]
        if rid in risk_by:
            row["human_final_risk"] = risk_by[rid]["human_decision"]
            row["reviewer"], row["decision_date"] = risk_by[rid]["reviewer"], risk_by[rid]["decision_date"]
        if rid in tests_by:
            row["human_tests_decision"] = tests_by[rid]["human_decision"]
        row["confirmed_issues"] = "; ".join(r["item"].replace("ISSUE ", "") for r in conf if rid in rid_of(r["item"]))
        row["comment"] = " | ".join(x for x in (risk_by.get(rid, {}).get("comment", ""), tests_by.get(rid, {}).get("comment", "")) if x)
    reviewed = Path(args.reports_dir) / "phase3_rtm_reviewed.csv"
    _write_csv(reviewed, RTM_COLUMNS, rtm)
    print(f"Risk: kept {len(agreed)}/{len(unanimous)} | Tests: accept {cnt(tests, 'accept')}, edit {cnt(tests, 'edit')}, "
          f"reject {cnt(tests, 'reject')} | Issues: confirm {len(conf)}, dismiss {len(dism)} | pending {len(pending)}")
    print(f"Written to {out} and {reviewed}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="RTM drafting support: build the prompt, score saved answers, report the review.")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build-prompt")
    b.add_argument("--out", default=DEFAULT_PROMPT)
    s = sub.add_parser("score")
    s.add_argument("--response", nargs="+", required=True)
    s.add_argument("--model", required=True)
    s.add_argument("--operator", required=True)
    s.add_argument("--date", default=date_cls.today().isoformat())
    s.add_argument("--prompt", default=DEFAULT_PROMPT)
    s.add_argument("--out-dir", default=ROOT / "evaluation")
    s.add_argument("--reports-dir", default=ROOT / "reports")
    r = sub.add_parser("report")
    r.add_argument("--queue", default=DEFAULT_QUEUE)
    r.add_argument("--rtm", default=DEFAULT_RTM)
    r.add_argument("--out-dir", default=ROOT / "evaluation")
    r.add_argument("--reports-dir", default=ROOT / "reports")
    args = p.parse_args(argv)
    return {"build-prompt": cmd_build_prompt, "score": cmd_score, "report": cmd_report}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
