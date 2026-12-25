#!/usr/bin/env python3
"""
Record a person's review of the classifier's review queue (Phase 2; the seed of Phase 4).

The queue file lists what the AI proposed and why a person must look. This tool asks the reviewer
for a decision and a comment, one item at a time, and saves them next to the AI's output.

Rules it enforces:
  * It never writes a decision for you. Every decision is typed by the reviewer.
  * It never changes the AI columns (what the AI said stays exactly as scored).
  * It will not overwrite an existing decision. A change needs --amend, and the earlier decision,
    reviewer, date and comment are kept inside the new comment.
  * Each item is saved as soon as it is entered, so quitting loses nothing.

Standard library only. Python 3.9+.

Usage:
    python src/record_review.py --status
    python src/record_review.py --reviewer "Your Name"
    python src/record_review.py --reviewer "Your Name" --amend "S03/Supplier Contacts"
"""
import argparse
import csv
import sys
from datetime import date as date_cls
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_QUEUE = ROOT / "evaluation" / "phase2_review_queue.csv"
AI_COLUMNS = ["item", "level", "ai_classification", "ai_confidence_min", "ai_reason", "why_review"]
HUMAN_COLUMNS = ["reviewer", "human_decision", "decision_date", "comment"]


def load_queue(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        missing = [c for c in AI_COLUMNS + HUMAN_COLUMNS if c not in fields]
        if missing:
            raise ValueError(f"{Path(path).name}: missing columns: {', '.join(missing)}")
        rows = list(reader)
    for n, row in enumerate(rows, start=2):
        if None in row:
            raise ValueError(f"{Path(path).name} line {n}: more values than columns. "
                             "A comma inside a comment may have split the row. Wrap the comment in double quotes.")
        for col in fields:
            if row.get(col) is None:
                row[col] = ""
    return fields, rows


def save_queue(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


class InvalidDecision(ValueError):
    """The decision is not one of the answers allowed for this item."""


def check_allowed(row, decision):
    """If the item lists allowed answers (column allowed_decisions, separated by |), the decision must be one of them."""
    allowed = [a.strip() for a in (row.get("allowed_decisions") or "").split("|") if a.strip()]
    if not allowed:
        return decision.strip()
    for a in allowed:
        if a.lower() == decision.strip().lower():
            return a
    raise InvalidDecision("Allowed answers: " + ", ".join(allowed) + ".")


def check_date(value):
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Date must look like 2026-12-25 (got {value!r}).")
    return value


def pending(rows):
    return [r for r in rows if not r["human_decision"].strip()]


def record(rows, item, decision, comment, reviewer, when, amend=False):
    """Write one human decision into the matching row. Touches only the four human columns."""
    row = next((r for r in rows if r["item"] == item), None)
    if row is None:
        raise ValueError(f"No such item: {item!r}")
    decision, reviewer, comment = decision.strip(), reviewer.strip(), comment.strip()
    if not decision:
        raise ValueError("A decision is required.")
    decision = check_allowed(row, decision)
    if not reviewer:
        raise ValueError("A reviewer name is required.")
    check_date(when)
    if row["human_decision"].strip():
        if not amend:
            raise ValueError(f"{item} already has a decision by {row['reviewer']} on {row['decision_date']}. "
                             "To change it, use --amend. The earlier decision is kept in the comment.")
        comment = (f"[Amended {when}. Earlier decision: '{row['human_decision']}' by {row['reviewer']} "
                   f"on {row['decision_date']}. Earlier comment: {row['comment']}] {comment}").strip()
    row["reviewer"], row["human_decision"], row["decision_date"], row["comment"] = reviewer, decision, when, comment
    return row


def show_item(row, out=print):
    out("")
    out("=" * 70)
    out(f"Item:            {row['item']}  ({row['level']})")
    out(f"AI proposed:     {row['ai_classification']}   lowest confidence {row['ai_confidence_min'] or 'n/a'}")
    out(f"AI reason:       {row['ai_reason']}")
    out(f"Why you review:  {row['why_review']}")
    if (row.get("allowed_decisions") or "").strip():
        out(f"Allowed answers: {row['allowed_decisions'].replace('|', ', ')}")
    if row["human_decision"].strip():
        out(f"Current decision: {row['human_decision']} ({row['reviewer']}, {row['decision_date']})")
    out("=" * 70)


def review(path, reviewer, when, only_item=None, amend=False, input_fn=input, out=print):
    fields, rows = load_queue(path)
    todo = [r for r in rows if r["item"] == only_item] if only_item else pending(rows)
    if only_item and not todo:
        raise ValueError(f"No such item: {only_item!r}")
    if not todo:
        out("Nothing left to review. Every item has a decision.")
        return 0
    out(f"{len(todo)} item(s) to review. You are the reviewer: type your own decision for each.")
    out("At the decision prompt, type s to skip an item or q to quit. Progress is saved after every item.")
    done = 0
    for row in todo:
        show_item(row, out)
        while True:
            decision = input_fn("Your decision (s = skip, q = quit): ").strip()
            if decision.lower() == "q":
                out(f"Stopped. {done} saved.")
                return done
            if decision.lower() == "s":
                break
            if not decision:
                out("A decision is required. Type it, or s to skip.")
                continue
            try:
                check_allowed(row, decision)
            except InvalidDecision as e:
                out(f"Not accepted. {e}")
                continue
            comment = input_fn("Your comment (why): ")
            try:
                record(rows, row["item"], decision, comment, reviewer, when, amend=amend)
            except ValueError as e:
                out(f"Not saved: {e}")
                break
            save_queue(path, fields, rows)
            out("Saved.")
            done += 1
            break
    left = len(pending(load_queue(path)[1]))
    out(f"\nDone for now. {done} saved, {left} item(s) still without a decision.")
    return done


def status(path, out=print):
    _, rows = load_queue(path)
    for r in rows:
        mark = f"{r['human_decision']} ({r['reviewer']}, {r['decision_date']})" if r["human_decision"].strip() else "PENDING"
        out(f"{r['item']:40} {mark}")
    out(f"{len(pending(rows))} of {len(rows)} pending.")


def main(argv=None):
    p = argparse.ArgumentParser(description="Record a person's review of the classifier's review queue.")
    p.add_argument("--queue", default=DEFAULT_QUEUE)
    p.add_argument("--reviewer", help="your name, recorded next to each decision")
    p.add_argument("--date", default=date_cls.today().isoformat(), help="decision date, YYYY-MM-DD (default today)")
    p.add_argument("--status", action="store_true", help="show which items have a decision")
    p.add_argument("--amend", metavar="ITEM", help="change an existing decision for this item")
    args = p.parse_args(argv)
    try:
        if args.status:
            status(args.queue)
            return 0
        if not args.reviewer:
            print("ERROR: --reviewer \"Your Name\" is required.", file=sys.stderr)
            return 2
        check_date(args.date)
        review(args.queue, args.reviewer, args.date, only_item=args.amend, amend=bool(args.amend))
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
