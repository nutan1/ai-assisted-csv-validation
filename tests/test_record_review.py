"""
Tests for src/record_review.py. Standard library only.
Run from the repository root:   python -m unittest discover -s tests -v
The queue rows below are TEST FIXTURES, not results.
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import gxp_classifier as g  # noqa: E402
import record_review as rr  # noqa: E402


def fixture_rows():
    base = {c: "" for c in g.REVIEW_COLUMNS}
    items = [("S02/Policies", "library", "non-GxP", "0.95", "HR policies.", "non-GxP result: second look required (risk R1)"),
             ("S03/Supplier Contacts", "library", "unsure", "0.50", "Could be approved supplier list.", "model answered unsure"),
             ("S03 (Supplier Management)", "site", "needs_review", "", "Roll-up by rule.", "libraries are split")]
    rows = []
    for item, level, cls, conf, reason, why in items:
        r = dict(base)
        r.update(item=item, level=level, ai_classification=cls, ai_confidence_min=conf, ai_reason=reason, why_review=why)
        rows.append(r)
    return rows


def write_queue(path, rows):
    rr.save_queue(path, g.REVIEW_COLUMNS, rows)


def scripted(answers):
    it = iter(answers)
    return lambda prompt: next(it)


class TestRecord(unittest.TestCase):
    def test_records_decision_and_leaves_ai_columns_untouched(self):
        rows = fixture_rows()
        before = [{c: r[c] for c in rr.AI_COLUMNS} for r in rows]
        rr.record(rows, "S02/Policies", "non-GxP, confirmed", "HR only", "Test Reviewer", "2026-12-25")
        after = [{c: r[c] for c in rr.AI_COLUMNS} for r in rows]
        self.assertEqual(before, after)
        self.assertEqual(rows[0]["human_decision"], "non-GxP, confirmed")
        self.assertEqual(rows[0]["reviewer"], "Test Reviewer")
        self.assertEqual(rows[0]["decision_date"], "2026-12-25")

    def test_other_rows_are_unchanged(self):
        rows = fixture_rows()
        rr.record(rows, "S02/Policies", "x", "y", "R", "2026-12-25")
        self.assertEqual(rows[1]["human_decision"], "")
        self.assertEqual(rows[2]["reviewer"], "")

    def test_existing_decision_is_not_overwritten(self):
        rows = fixture_rows()
        rr.record(rows, "S02/Policies", "first", "c1", "R", "2026-12-25")
        with self.assertRaisesRegex(ValueError, "already has a decision"):
            rr.record(rows, "S02/Policies", "second", "c2", "R", "2026-12-26")
        self.assertEqual(rows[0]["human_decision"], "first")

    def test_amend_keeps_the_history(self):
        rows = fixture_rows()
        rr.record(rows, "S02/Policies", "first", "c1", "Alex", "2026-12-25")
        rr.record(rows, "S02/Policies", "second", "c2", "Sam", "2026-12-26", amend=True)
        self.assertEqual(rows[0]["human_decision"], "second")
        self.assertEqual(rows[0]["reviewer"], "Sam")
        for text in ("first", "Alex", "2026-12-25", "c1", "Amended 2026-12-26", "c2"):
            self.assertIn(text, rows[0]["comment"])

    def test_unknown_item(self):
        with self.assertRaisesRegex(ValueError, "No such item"):
            rr.record(fixture_rows(), "S99/Nope", "x", "y", "R", "2026-12-25")

    def test_empty_decision_or_reviewer_rejected(self):
        with self.assertRaisesRegex(ValueError, "decision is required"):
            rr.record(fixture_rows(), "S02/Policies", "  ", "y", "R", "2026-12-25")
        with self.assertRaisesRegex(ValueError, "reviewer name"):
            rr.record(fixture_rows(), "S02/Policies", "x", "y", " ", "2026-12-25")

    def test_bad_date_rejected(self):
        with self.assertRaisesRegex(ValueError, "Date must look like"):
            rr.record(fixture_rows(), "S02/Policies", "x", "y", "R", "25/12/2026")

    def test_pending(self):
        rows = fixture_rows()
        rr.record(rows, "S02/Policies", "x", "y", "R", "2026-12-25")
        self.assertEqual([r["item"] for r in rr.pending(rows)], ["S03/Supplier Contacts", "S03 (Supplier Management)"])


class TestAllowedDecisions(unittest.TestCase):
    def rows(self):
        rows = fixture_rows()
        rows[0]["allowed_decisions"] = "High|Medium|Low"
        return rows

    def test_allowed_answer_is_accepted_and_canonical_case_is_stored(self):
        rows = self.rows()
        rr.record(rows, "S02/Policies", "  high ", "c", "R", "2026-12-25")
        self.assertEqual(rows[0]["human_decision"], "High")

    def test_other_answer_is_rejected(self):
        rows = self.rows()
        with self.assertRaisesRegex(ValueError, "Allowed answers: High, Medium, Low"):
            rr.record(rows, "S02/Policies", "critical", "c", "R", "2026-12-25")
        self.assertEqual(rows[0]["human_decision"], "")

    def test_items_without_a_list_accept_free_text(self):
        rows = self.rows()
        rr.record(rows, "S03/Supplier Contacts", "anything at all", "c", "R", "2026-12-25")
        self.assertEqual(rows[1]["human_decision"], "anything at all")

    def test_interactive_reasks_until_an_allowed_answer_is_typed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            rows = self.rows()
            rr.save_queue(p, g.REVIEW_COLUMNS + ["allowed_decisions"], rows)
            lines = []
            rr.review(p, "R", "2026-12-25", input_fn=scripted(["urgent", "medium", "because", "q"]), out=lines.append)
            self.assertIn("Allowed answers", "\n".join(lines))
            self.assertEqual(rr.load_queue(p)[1][0]["human_decision"], "Medium")

    def test_allowed_answers_are_shown_on_screen(self):
        lines = []
        rr.show_item(self.rows()[0], lines.append)
        self.assertIn("Allowed answers: High, Medium, Low", "\n".join(lines))


class TestFileHandling(unittest.TestCase):
    def test_comment_with_commas_and_quotes_survives_a_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            fields, rows = rr.load_queue(p)
            rr.record(rows, "S02/Policies", "non-GxP, confirmed", 'Says "HR only", no GxP, checked.', "R", "2026-12-25")
            rr.save_queue(p, fields, rows)
            _, again = rr.load_queue(p)
            self.assertEqual(again[0]["comment"], 'Says "HR only", no GxP, checked.')
            self.assertEqual(again[0]["human_decision"], "non-GxP, confirmed")

    def test_row_split_by_an_unquoted_comma_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            text = p.read_text(encoding="utf-8").replace("HR policies.", "HR policies, general.")
            p.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "more values than columns"):
                rr.load_queue(p)

    def test_missing_columns_reported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            p.write_text("item,level\nA,library\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing columns"):
                rr.load_queue(p)

    def test_utf8_bom_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
            self.assertEqual(len(rr.load_queue(p)[1]), 3)


class TestInteractive(unittest.TestCase):
    def run_review(self, answers, **kw):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            lines = []
            n = rr.review(p, "Test Reviewer", "2026-12-25", input_fn=scripted(answers), out=lines.append, **kw)
            return n, rr.load_queue(p)[1], "\n".join(lines)

    def test_decisions_typed_by_the_reviewer_are_saved(self):
        n, rows, _ = self.run_review(["d1", "c1", "d2", "c2", "d3", "c3"])
        self.assertEqual(n, 3)
        self.assertEqual([r["human_decision"] for r in rows], ["d1", "d2", "d3"])

    def test_skip_leaves_item_pending(self):
        n, rows, _ = self.run_review(["s", "d2", "c2", "s"])
        self.assertEqual(n, 1)
        self.assertEqual([r["human_decision"] for r in rows], ["", "d2", ""])

    def test_quit_keeps_what_was_saved(self):
        n, rows, out = self.run_review(["d1", "c1", "q"])
        self.assertEqual(n, 1)
        self.assertEqual(rows[0]["human_decision"], "d1")
        self.assertIn("Stopped", out)

    def test_empty_answer_asks_again(self):
        n, rows, out = self.run_review(["", "d1", "c1", "q"])
        self.assertEqual(rows[0]["human_decision"], "d1")
        self.assertIn("decision is required", out)

    def test_screen_shows_ai_proposal_but_no_suggested_decision(self):
        _, _, out = self.run_review(["q"])
        self.assertIn("AI proposed", out)
        self.assertIn("HR policies.", out)
        self.assertNotIn("suggest", out.lower())

    def test_amend_flow(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            rr.review(p, "A", "2026-12-25", input_fn=scripted(["first", "c1", "q"]), out=lambda *_: None)
            rr.review(p, "B", "2026-12-26", only_item="S02/Policies", amend=True,
                      input_fn=scripted(["second", "c2"]), out=lambda *_: None)
            row = rr.load_queue(p)[1][0]
            self.assertEqual((row["human_decision"], row["reviewer"]), ("second", "B"))
            self.assertIn("first", row["comment"])

    def test_nothing_to_review(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            rows = fixture_rows()
            for r in rows:
                rr.record(rows, r["item"], "x", "y", "R", "2026-12-25")
            write_queue(p, rows)
            lines = []
            self.assertEqual(rr.review(p, "R", "2026-12-25", input_fn=scripted([]), out=lines.append), 0)
            self.assertIn("Nothing left", "\n".join(lines))


class TestCommandLine(unittest.TestCase):
    def test_reviewer_required(self):
        self.assertEqual(rr.main(["--queue", "x.csv"]), 2)

    def test_missing_file_is_an_error(self):
        self.assertEqual(rr.main(["--queue", "no_such_file.csv", "--reviewer", "R"]), 2)

    def test_bad_date_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            self.assertEqual(rr.main(["--queue", str(p), "--reviewer", "R", "--date", "12/25/2026"]), 2)

    def test_status_runs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "q.csv"
            write_queue(p, fixture_rows())
            self.assertEqual(rr.main(["--queue", str(p), "--status"]), 0)


if __name__ == "__main__":
    unittest.main()
