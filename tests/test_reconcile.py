"""
Tests for src/reconcile.py. Standard library only.

Run from the repository root:   python -m unittest discover -s tests -v

Two groups:
  * Unit tests on tiny hand-made inventories, including edge cases.
  * Tests on the synthetic data set, compared with the answer key.
"""
import csv
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evaluation"))
import reconcile  # noqa: E402
import evaluate_phase1  # noqa: E402

DATA = ROOT / "data" / "synthetic"


def doc(doc_id="DOC-1", **over):
    base = {"doc_id": doc_id, "site_id": "S01", "site_name": "Quality", "library": "SOPs", "file_name": f"{doc_id}.docx",
            "file_type": ".docx", "size_kb": "100", "version": "3", "created_by": "Alex Morgan",
            "created_date": "2020-01-01T10:00:00Z", "modified_by": "Priya Shah", "modified_date": "2021-01-01T10:00:00Z",
            "permission_group": "QA-Team", "content_hash": "abc123"}
    base.update(over)
    return base


def inv(*docs):
    return {d["doc_id"]: d for d in docs}


def types(findings):
    return [f["issue_type"] for f in findings]


class TestSourceToTarget(unittest.TestCase):
    def test_identical_inventories_give_no_findings(self):
        d = doc()
        self.assertEqual(reconcile.compare(inv(d), inv(dict(d))), [])

    def test_empty_inventories(self):
        self.assertEqual(reconcile.compare({}, {}), [])

    def test_version_decrease_is_lost_history(self):
        f = reconcile.compare(inv(doc()), inv(doc(version="1")))
        self.assertEqual(types(f), ["version_history_lost"])

    def test_version_increase_is_not_called_lost_history(self):
        f = reconcile.compare(inv(doc()), inv(doc(version="9")))
        self.assertEqual(types(f), ["version_changed"])

    def test_modified_by_replaced_by_migration_account(self):
        f = reconcile.compare(inv(doc()), inv(doc(modified_by="svc-migration")))
        self.assertEqual(types(f), ["modified_by_overwritten"])

    def test_modified_by_changed_to_another_person(self):
        f = reconcile.compare(inv(doc()), inv(doc(modified_by="Jordan Lee")))
        self.assertEqual(types(f), ["modified_by_changed"])

    def test_whole_hour_shift_is_timezone_shift(self):
        f = reconcile.compare(inv(doc()), inv(doc(created_date="2020-01-01T05:00:00Z")))
        self.assertEqual(types(f), ["timezone_date_shift"])
        self.assertIn("-5 hours", f[0]["detail"])

    def test_half_hour_offset_is_timezone_shift(self):
        f = reconcile.compare(inv(doc(modified_date="2022-01-01T10:00:00Z")),
                              inv(doc(modified_date="2022-01-01T15:30:00Z")))
        self.assertEqual(types(f), ["timezone_date_shift"])

    def test_thirty_day_difference_is_not_called_timezone(self):
        f = reconcile.compare(inv(doc(modified_date="2022-01-01T10:00:00Z")),
                              inv(doc(modified_date="2022-01-31T10:00:00Z")))
        self.assertEqual(types(f), ["date_changed"])

    def test_largest_real_offset_is_the_limit(self):
        s = inv(doc(modified_date="2022-01-01T00:00:00Z"))
        self.assertEqual(types(reconcile.compare(s, inv(doc(modified_date="2022-01-01T14:00:00Z")))),
                         ["timezone_date_shift"])
        self.assertEqual(types(reconcile.compare(s, inv(doc(modified_date="2022-01-01T15:00:00Z")))),
                         ["date_changed"])

    def test_shift_across_midnight_is_noted(self):
        f = reconcile.compare(inv(doc(created_date="2020-01-01T02:30:00Z")),
                              inv(doc(created_date="2019-12-31T21:30:00Z")))
        self.assertIn("calendar day changed", f[0]["detail"])

    def test_odd_minute_difference_is_not_called_timezone(self):
        f = reconcile.compare(inv(doc()), inv(doc(modified_date="2021-01-01T10:07:00Z")))
        self.assertEqual(types(f), ["date_changed"])

    def test_unparseable_date_is_reported_not_crashed(self):
        f = reconcile.compare(inv(doc()), inv(doc(created_date="01/01/2020")))
        self.assertEqual(types(f), ["date_unparseable"])

    def test_permission_change(self):
        f = reconcile.compare(inv(doc()), inv(doc(permission_group="All-Employees")))
        self.assertEqual(types(f), ["permission_mismatch"])

    def test_hash_mismatch_reports_once_even_if_size_also_differs(self):
        f = reconcile.compare(inv(doc()), inv(doc(content_hash="zzz", size_kb="50")))
        self.assertEqual(types(f), ["content_hash_mismatch"])

    def test_size_only_difference_is_minor(self):
        f = reconcile.compare(inv(doc()), inv(doc(size_kb="101")))
        self.assertEqual(types(f), ["size_changed"])
        self.assertEqual(f[0]["severity"], "minor")

    def test_missing_with_no_log_entry(self):
        f = reconcile.compare(inv(doc()), {})
        self.assertEqual(types(f), ["missing_document"])
        self.assertIn("No migration log entry", f[0]["detail"])

    def test_missing_although_log_says_migrated(self):
        f = reconcile.compare(inv(doc()), {}, {"DOC-1": [("INFO", "Item migrated.")]})
        self.assertEqual(types(f), ["missing_document"])
        self.assertIn("Yet the document is absent", f[0]["detail"])

    def test_missing_with_unsupported_type_error(self):
        f = reconcile.compare(inv(doc()), {}, {"DOC-1": [("ERROR", "Unsupported file type .wk4. Item skipped.")]})
        self.assertEqual(types(f), ["unsupported_file_type"])

    def test_missing_with_other_error(self):
        f = reconcile.compare(inv(doc()), {}, {"DOC-1": [("ERROR", "Access denied.")]})
        self.assertEqual(types(f), ["migration_error_skipped"])

    def test_extra_document_in_target(self):
        f = reconcile.compare({}, inv(doc()))
        self.assertEqual(types(f), ["unexpected_document"])

    def test_multiple_differences_on_one_document_are_all_reported(self):
        f = reconcile.compare(inv(doc()), inv(doc(version="1", permission_group="All-Employees")))
        self.assertEqual(sorted(types(f)), ["permission_mismatch", "version_history_lost"])


class TestSourceOnly(unittest.TestCase):
    def test_duplicates_grouped_once(self):
        a, b, c = doc("A", content_hash="h1"), doc("B", content_hash="h1"), doc("C", content_hash="h2")
        f = reconcile.find_duplicates(inv(a, b, c))
        self.assertEqual(len(f), 1)
        self.assertEqual(f[0]["doc_ids"], "A;B")

    def test_three_copies_make_one_group(self):
        f = reconcile.find_duplicates(inv(doc("A", content_hash="h"), doc("B", content_hash="h"), doc("C", content_hash="h")))
        self.assertEqual(len(f), 1)

    def test_superseded_marker_is_case_insensitive(self):
        f = reconcile.find_stale(inv(doc("A", file_name="Agreement (Superseded v1).pdf")))
        self.assertEqual(types(f), ["stale_superseded_document"])

    def test_old_date_alone_is_not_flagged(self):
        f = reconcile.find_stale(inv(doc("A", modified_date="2010-01-01T00:00:00Z")))
        self.assertEqual(f, [])


class TestInputHandling(unittest.TestCase):
    def _write(self, folder, name, header, rows):
        p = Path(folder) / name
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)
        return p

    def test_missing_column_raises_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, "x.csv", ["doc_id", "site_id"], [["D1", "S1"]])
            with self.assertRaisesRegex(ValueError, "missing required columns"):
                reconcile.load_inventory(p)

    def test_duplicate_doc_id_raises(self):
        with tempfile.TemporaryDirectory() as d:
            row = list(doc().values())
            p = self._write(d, "x.csv", reconcile.REQUIRED_COLUMNS, [row, row])
            with self.assertRaisesRegex(ValueError, "duplicate doc_id"):
                reconcile.load_inventory(p)

    def test_utf8_bom_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            row = ",".join(doc().values())
            p.write_bytes(b"\xef\xbb\xbf" + (",".join(reconcile.REQUIRED_COLUMNS) + "\n" + row + "\n").encode())
            self.assertIn("DOC-1", reconcile.load_inventory(p))

    def test_main_returns_error_code_on_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            bad = self._write(d, "bad.csv", ["only_one"], [["x"]])
            rc = reconcile.main(["--source", str(bad), "--target", str(bad), "--log", str(bad), "--out-dir", d])
            self.assertEqual(rc, 2)


@unittest.skipUnless((DATA / "answer_key.csv").exists(), "synthetic data not generated")
class TestAgainstSyntheticData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.target, cls.log, cls.findings = reconcile.run(
            DATA / "source_inventory.csv", DATA / "target_inventory.csv", DATA / "migration_log.csv")
        with open(DATA / "answer_key.csv", newline="", encoding="utf-8") as f:
            cls.key = list(csv.DictReader(f))
        cls.results, cls.false_positives = evaluate_phase1.evaluate(cls.findings, cls.key)

    def test_every_planted_issue_is_detected(self):
        missed = [i["issue_id"] for i, hit in self.results if hit is None]
        self.assertEqual(missed, [], f"missed: {missed}")

    def test_source_to_target_issues_all_detected(self):
        recon = [(i, h) for i, h in self.results if "reconciliation" in i["detectable_by"]]
        self.assertEqual(len(recon), 7)
        self.assertTrue(all(h for _, h in recon))

    def test_source_only_issues_all_detected(self):
        src = [(i, h) for i, h in self.results if i["detectable_by"] == "source_inventory_analysis"]
        self.assertEqual(len(src), 3)
        self.assertTrue(all(h for _, h in src))

    def test_no_false_positives(self):
        self.assertEqual([f["file_names"] for f in self.false_positives], [])

    def test_unchanged_documents_are_not_flagged(self):
        planted = {i["doc_id"] for i in self.key}
        flagged = {d for f in self.findings if f["category"] == "reconciliation" for d in f["doc_ids"].split(";")}
        self.assertEqual(flagged - planted, set())

    def test_tool_does_not_modify_its_inputs(self):
        paths = [DATA / n for n in ("source_inventory.csv", "target_inventory.csv", "migration_log.csv")]
        before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        reconcile.run(*paths)
        after = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        self.assertEqual(before, after)

    def test_two_runs_give_identical_findings(self):
        _, _, _, again = reconcile.run(DATA / "source_inventory.csv", DATA / "target_inventory.csv",
                                       DATA / "migration_log.csv")
        self.assertEqual(again, self.findings)

    def test_review_columns_start_empty(self):
        for f in self.findings:
            for col in ("reviewer", "human_decision", "decision_date", "comment"):
                self.assertEqual(f[col], "")


if __name__ == "__main__":
    unittest.main()
