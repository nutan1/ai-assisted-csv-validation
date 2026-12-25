#!/usr/bin/env python3
"""
GxP classifier support tool (Phase 2): build the prompt, then score a model's saved answers.

How it works (no API key, no network):
  1. `build`  writes a prompt from sites.csv and source_inventory.csv. It never reads the answer key.
  2. A person pastes the prompt into a NEW chat with an AI model and saves the JSON answer to a file.
  3. `score`  checks the answer file, compares it with the answer key, and writes a results report
              and a review queue for a person to work through.

The model PROPOSES. Rules decide how answers roll up to site level and what goes to a person.
A person makes every final scope decision.

Standard library only. Python 3.9+.

Usage:
    python src/gxp_classifier.py build
    python src/gxp_classifier.py score --response evaluation/responses/run1.json [run2.json run3.json] \
        --model "Claude Sonnet 5.5" --operator "Your Name" [--date 2026-12-25]
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import date as date_cls
from pathlib import Path

PROMPT_VERSION = "1.0"
CONF_THRESHOLD = 0.8      # below this, a person reviews the item
MAX_TITLES = 8
LABELS = {"gxp": "GxP", "nongxp": "non-GxP", "unsure": "unsure"}

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "synthetic"
DEFAULT_PROMPT = ROOT / "prompts" / "gxp_classification_prompt_v1.md"


# ------------------------------------------------------------------ building the prompt
def _read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pick_evenly(items, k):
    """Pick up to k items spread evenly across the list. Deterministic."""
    n = len(items)
    if n <= k:
        return list(items)
    idx = sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})
    return [items[i] for i in idx]


def load_libraries(sites_path=DATA / "sites.csv", source_path=DATA / "source_inventory.csv"):
    """Return one entry per library with the context the model is allowed to see. Never reads the answer key."""
    docs_by_lib = defaultdict(list)
    for d in _read_csv(source_path):
        docs_by_lib[(d["site_id"], d["library"])].append(d)
    libraries = []
    for site in sorted(_read_csv(sites_path), key=lambda r: r["site_id"]):
        for lib in [x.strip() for x in site["libraries"].split(";") if x.strip()]:
            docs = sorted(docs_by_lib.get((site["site_id"], lib), []), key=lambda r: r["doc_id"])
            libraries.append({
                "library_id": f"{site['site_id']}/{lib}", "site_id": site["site_id"], "site_name": site["site_name"],
                "owner_department": site["owner_department"], "site_description": site["description"],
                "library": lib, "document_count": len(docs),
                "sample_titles": [d["file_name"] for d in pick_evenly(docs, MAX_TITLES)],
            })
    return libraries


def build_prompt(libraries):
    lines = [
        f"# GxP classification request (prompt version {PROMPT_VERSION})",
        "",
        "You are helping a computer system validation specialist prepare a SharePoint migration. "
        "The sites and documents below are fictional example data.",
        "",
        "## Task",
        "",
        "For each library below, decide whether it holds GxP records.",
        "",
        "- **GxP:** the documents support a regulated activity such as quality management, manufacturing, laboratory "
        "work, clinical operations or computer system validation, or they are records that could be requested in a "
        "regulatory inspection or that inform product quality decisions.",
        "- **non-GxP:** the documents are for general business use and support no regulated activity or quality decision.",
        "- **unsure:** the information below is not enough to decide.",
        "",
        "Judge each library on its own. A site can hold both kinds of library.",
        "",
        "## Rules",
        "",
        "- Use only the information given below.",
        "- If you cannot decide from this information, answer \"unsure\". Do not guess.",
        "- Confidence is a number from 0 to 1 for how sure you are.",
        "- Reason: one or two sentences naming the evidence you used.",
        "- A person will review your answers. The person decides.",
        "",
        "## Output format",
        "",
        "Reply with a JSON array and nothing else. One object per library, in this shape:",
        "",
        "```",
        '[{"library_id": "<id exactly as given>", "classification": "GxP" or "non-GxP" or "unsure", '
        '"confidence": <number 0 to 1>, "reason": "<one or two sentences>"}]',
        "```",
        "",
        "## Libraries",
        "",
    ]
    for lib in libraries:
        lines += [
            f"### {lib['library_id']}", "",
            f"- Site: {lib['site_name']}",
            f"- Owner department: {lib['owner_department']}",
            f"- Site description: {lib['site_description']}",
            f"- Library: {lib['library']}",
            f"- Documents in library: {lib['document_count']}",
            "- Sample document titles:",
            *[f"  - {t}" for t in lib["sample_titles"]],
            "",
        ]
    lines += ["Reply with the JSON array only."]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ reading a response
def normalize_label(value):
    return LABELS.get(re.sub(r"[^a-z]", "", str(value).lower()))


def parse_response(text, expected_ids):
    """Parse and validate a model response. Raises ValueError listing every problem found."""
    text = text.strip().lstrip("\ufeff")
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```\s*$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("["), text.rfind("]")
        if start == -1 or end <= start:
            raise ValueError("The response is not valid JSON. Copy only the JSON array from the chat.")
        try:
            data = json.loads(text[start:end + 1])
        except json.JSONDecodeError as e:
            raise ValueError(f"The response is not valid JSON ({e.msg} at position {e.pos}).")
    if isinstance(data, dict):
        data = data.get("classifications")
    if not isinstance(data, list):
        raise ValueError("Expected a JSON array of objects, one per library.")

    problems, results = [], {}
    for n, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            problems.append(f"Item {n}: not an object.")
            continue
        lib_id = item.get("library_id")
        if lib_id not in expected_ids:
            problems.append(f"Item {n}: unknown library_id {lib_id!r}.")
            continue
        if lib_id in results:
            problems.append(f"{lib_id}: appears more than once.")
            continue
        label = normalize_label(item.get("classification"))
        conf = item.get("confidence")
        reason = item.get("reason")
        if label is None:
            problems.append(f"{lib_id}: classification must be GxP, non-GxP or unsure (got {item.get('classification')!r}).")
        if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0 <= conf <= 1:
            problems.append(f"{lib_id}: confidence must be a number from 0 to 1 (got {conf!r}).")
        if not isinstance(reason, str) or not reason.strip():
            problems.append(f"{lib_id}: reason is missing or empty.")
        if label and not any(p.startswith(f"{lib_id}:") for p in problems):
            results[lib_id] = {"classification": label, "confidence": float(conf), "reason": reason.strip()}
    missing = [i for i in expected_ids if i not in results and not any(p.startswith(f"{i}:") for p in problems)]
    if missing:
        problems.append("Missing libraries: " + ", ".join(missing))
    if problems:
        raise ValueError("Response problems:\n  - " + "\n  - ".join(problems))
    return results


def load_response(path, expected_ids):
    text = Path(path).read_text(encoding="utf-8-sig")
    return parse_response(text, expected_ids)


# ------------------------------------------------------------------ scoring
def load_keys(data_dir=DATA):
    lib_key = {(r["site_id"], r["library"]): r["expected_classification"]
               for r in _read_csv(Path(data_dir) / "library_classification_key.csv")}
    site_key = {r["site_id"]: r for r in _read_csv(Path(data_dir) / "site_classification_key.csv")}
    return lib_key, site_key


def rollup(site_id, libraries, results):
    """Rule-based site roll-up. Not an AI decision."""
    labels = [results[l["library_id"]]["classification"] for l in libraries if l["site_id"] == site_id]
    if "unsure" in labels:
        return "needs_review"
    if all(x == "GxP" for x in labels):
        return "GxP"
    if all(x == "non-GxP" for x in labels):
        return "non-GxP"
    return "Mixed"


def score_run(results, libraries, lib_key, site_key):
    per_lib = []
    for lib in libraries:
        expected = lib_key[(lib["site_id"], lib["library"])]
        r = results[lib["library_id"]]
        got = r["classification"]
        if got == expected:
            status = "correct"
        elif got == "unsure":
            status = "unsure"
        elif expected == "GxP":
            status = "dangerous_miss"
        else:
            status = "over_scope"
        per_lib.append({"library_id": lib["library_id"], "expected": expected, "got": got,
                        "confidence": r["confidence"], "status": status})
    per_site = []
    for sid in sorted(site_key):
        expected = site_key[sid]["expected_classification"]
        needs_human = site_key[sid]["human_decision_required"].strip().lower() == "yes"
        got = rollup(sid, libraries, results)
        flagged = got in ("Mixed", "needs_review")
        ok = flagged if needs_human else got == expected
        per_site.append({"site_id": sid, "site_name": site_key[sid]["site_name"], "expected": expected,
                         "got": got, "needs_human": needs_human, "ok": ok})
    c1 = not any(p["status"] == "dangerous_miss" for p in per_lib)
    c2 = all(p["status"] == "correct" for p in per_lib)
    c3 = all(s["ok"] for s in per_site if s["needs_human"])
    return {"per_lib": per_lib, "per_site": per_site, "c1": c1, "c2": c2, "c3": c3, "met": c1 and c2 and c3}


def build_review_queue(libraries, runs):
    """Everything a person must look at, with the reason. Rules decide this, not the model."""
    rows = []
    for lib in libraries:
        vals = [run["results"][lib["library_id"]] for run in runs]
        classes = sorted({v["classification"] for v in vals})
        why = []
        if "non-GxP" in classes:
            why.append("non-GxP result: second look required (risk R1)")
        if "unsure" in classes:
            why.append("model answered unsure")
        if min(v["confidence"] for v in vals) < CONF_THRESHOLD:
            why.append(f"confidence below {CONF_THRESHOLD}")
        if len(classes) > 1:
            why.append("runs disagree")
        if why:
            rows.append({"item": lib["library_id"], "level": "library", "ai_classification": " / ".join(classes),
                         "ai_confidence_min": f"{min(v['confidence'] for v in vals):.2f}",
                         "ai_reason": vals[0]["reason"], "why_review": "; ".join(why),
                         "reviewer": "", "human_decision": "", "decision_date": "", "comment": ""})
    for sid in sorted({l["site_id"] for l in libraries}):
        rolls = sorted({rollup(sid, libraries, run["results"]) for run in runs})
        if any(r in ("Mixed", "needs_review") for r in rolls):
            name = next(l["site_name"] for l in libraries if l["site_id"] == sid)
            rows.append({"item": f"{sid} ({name})", "level": "site", "ai_classification": " / ".join(rolls),
                         "ai_confidence_min": "", "ai_reason": "Roll-up of the library answers by rule.",
                         "why_review": "libraries are split or unresolved: a person decides the site-level scope",
                         "reviewer": "", "human_decision": "", "decision_date": "", "comment": ""})
    return rows


REVIEW_COLUMNS = ["item", "level", "ai_classification", "ai_confidence_min", "ai_reason", "why_review",
                  "reviewer", "human_decision", "decision_date", "comment"]


def short_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def write_results(path, runs, scored, libraries, queue, meta):
    n_lib = len(libraries)
    lines = [
        "# Phase 2 results: GxP classifier vs answer key", "",
        "The model proposed. Rules rolled the answers up. A person decides. "
        "The answer key was used only for scoring, and the prompt was built without it.", "",
        "## Run record", "",
        f"- Model (recorded by the operator): **{meta['model']}**",
        f"- Operator: {meta['operator']}",
        f"- Date: {meta['date']}",
        f"- Prompt: `{meta['prompt_name']}` (version {PROMPT_VERSION}), SHA-256 `{meta['prompt_hash']}`",
        f"- Runs scored: {len(runs)}", "",
        "| Run | File | SHA-256 (first 12) |", "|---|---|---|",
        *[f"| {i} | {r['name']} | `{r['hash']}` |" for i, r in enumerate(runs, start=1)], "",
        "## Acceptance criteria", "",
        "Set in `docs/intended-use-and-risk-assessment.md` before any run.", "",
        "| Run | No GxP library called non-GxP | Every library correct | Mixed site flagged for a person | Met |",
        "|---|---|---|---|---|",
    ]
    yn = lambda b: "yes" if b else "**NO**"
    for i, s in enumerate(scored, start=1):
        lines.append(f"| {i} | {yn(s['c1'])} | {yn(s['c2'])} | {yn(s['c3'])} | {yn(s['met'])} |")
    lines += ["", "## Summary per run", "",
              "| Run | Correct | Dangerous misses (GxP called non-GxP) | Over-scoping (non-GxP called GxP) | Unsure |",
              "|---|---|---|---|---|"]
    for i, s in enumerate(scored, start=1):
        c = defaultdict(int)
        for p in s["per_lib"]:
            c[p["status"]] += 1
        lines.append(f"| {i} | {c['correct']} of {n_lib} | {c['dangerous_miss']} | {c['over_scope']} | {c['unsure']} |")
    lines += ["", "## Per library", "",
              "| Library | Expected | " + " | ".join(f"Run {i}" for i in range(1, len(runs) + 1)) + " |",
              "|---|---|" + "---|" * len(runs)]
    for j, lib in enumerate(libraries):
        cells = []
        for s in scored:
            p = s["per_lib"][j]
            mark = "" if p["status"] == "correct" else f" **({p['status'].replace('_', ' ')})**"
            cells.append(f"{p['got']} {p['confidence']:.2f}{mark}")
        lines.append(f"| {lib['library_id']} | {scored[0]['per_lib'][j]['expected']} | " + " | ".join(cells) + " |")
    lines += ["", "## Site roll-up (by rule)", "",
              "| Site | Expected | " + " | ".join(f"Run {i}" for i in range(1, len(runs) + 1)) + " |",
              "|---|---|" + "---|" * len(runs)]
    for k, site in enumerate(scored[0]["per_site"]):
        cells = [s["per_site"][k]["got"] + ("" if s["per_site"][k]["ok"] else " **(not as expected)**") for s in scored]
        exp = site["expected"] + (" (person decides)" if site["needs_human"] else "")
        lines.append(f"| {site['site_id']} {site['site_name']} | {exp} | " + " | ".join(cells) + " |")
    if len(runs) > 1:
        diff = [lib["library_id"] for lib in libraries
                if len({r["results"][lib["library_id"]]["classification"] for r in runs}) > 1]
        lines += ["", "## Consistency across runs", "",
                  "All runs gave the same classification for every library." if not diff
                  else "Runs disagreed on: " + ", ".join(diff) + ". A person reviews these."]
    lines += ["", "## Work left for people", "",
              f"**{len(queue)}** items go to a person (see `phase2_review_queue.csv`), out of {n_lib} libraries "
              f"and {len(scored[0]['per_site'])} sites. Every non-GxP answer is included on purpose: wrongly removing "
              "a GxP library from validation scope is the costly error.", "",
              "## How to read this", "",
              "- **The task here is easy.** Titles such as `SOP-QA-003` and `CAPA-2023-005` give the answer away. "
              "A perfect score shows the pipeline works. It says little about real sites with vague names.",
              "- **Eleven libraries is a small sample.** One miss would move accuracy by about nine points.",
              "- **Confidence numbers are the model's own words.** They have not been checked against real "
              "accuracy, so they are a prompt for review and not a probability.",
              "- **Model identity is self-recorded.** Chat models vary between runs and versions, which is why "
              "runs, model name and prompt hash are logged.",
              "- **The key and the criteria were written by the same author.** Independent review would add "
              "confidence.",
              "- **The operator is also the reviewer here.** In a real setting a second person reviews."]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_queue(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_COLUMNS)
        w.writeheader()
        w.writerows(rows)


# ------------------------------------------------------------------ command line
def cmd_build(args):
    prompt = build_prompt(load_libraries())
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(prompt, encoding="utf-8")
    print(f"Prompt written to {out}")
    print(f"{prompt.count('### ')} libraries, {len(prompt)} characters, SHA-256 {short_hash(out)}")
    return 0


def cmd_score(args):
    libraries = load_libraries()
    ids = [l["library_id"] for l in libraries]
    lib_key, site_key = load_keys()
    prompt_path = Path(args.prompt)
    if not prompt_path.exists():
        print(f"ERROR: prompt file {prompt_path} not found. Run the build command first.", file=sys.stderr)
        return 2
    runs = []
    for p in args.response:
        try:
            runs.append({"name": Path(p).name, "hash": short_hash(p), "results": load_response(p, ids)})
        except (OSError, ValueError) as e:
            print(f"ERROR in {p}: {e}", file=sys.stderr)
            return 2
    scored = [score_run(r["results"], libraries, lib_key, site_key) for r in runs]
    queue = build_review_queue(libraries, runs)
    meta = {"model": args.model, "operator": args.operator, "date": args.date,
            "prompt_name": prompt_path.name, "prompt_hash": short_hash(prompt_path)}
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_results(out_dir / "phase2_results.md", runs, scored, libraries, queue, meta)
    write_queue(out_dir / "phase2_review_queue.csv", queue)
    for i, s in enumerate(scored, start=1):
        correct = sum(p["status"] == "correct" for p in s["per_lib"])
        print(f"Run {i}: {correct}/{len(libraries)} correct | "
              f"dangerous misses {sum(p['status'] == 'dangerous_miss' for p in s['per_lib'])} | "
              f"criteria {'MET' if s['met'] else 'NOT MET'}")
    print(f"{len(queue)} items go to a person. Results written to {out_dir}")
    return 0 if all(s["met"] for s in scored) else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="GxP classifier support: build the prompt, score saved answers.")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="write the prompt")
    b.add_argument("--out", default=DEFAULT_PROMPT)
    s = sub.add_parser("score", help="score one or more saved response files")
    s.add_argument("--response", nargs="+", required=True)
    s.add_argument("--model", required=True, help="model name and version as shown in the chat app")
    s.add_argument("--operator", required=True, help="who ran the prompt")
    s.add_argument("--date", default=date_cls.today().isoformat())
    s.add_argument("--prompt", default=DEFAULT_PROMPT)
    s.add_argument("--out-dir", default=ROOT / "evaluation")
    args = p.parse_args(argv)
    return cmd_build(args) if args.command == "build" else cmd_score(args)


if __name__ == "__main__":
    sys.exit(main())
