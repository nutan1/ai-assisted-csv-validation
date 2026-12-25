"""
Tests for src/urs_checks.py. Standard library only.
Run from the repository root:   python -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evaluation"))
import urs_checks as uc  # noqa: E402
import evaluate_urs_checks as ev  # noqa: E402

DATA = ROOT / "data" / "urs"


def req(rid, text, cat="X"):
    return {"req_id": rid, "category": cat, "requirement_text": text}


def types(findings):
    return [f["issue_type"] for f in findings]


class TestSingleRequirementRules(unittest.TestCase):
    def test_clean_requirement_has_no_findings(self):
        self.assertEqual(uc.check_requirement(req("R1", "The system shall record the user and the time of each change.")), [])

    def test_vague_terms_are_detected_case_insensitively(self):
        for word in ("Fast", "user-friendly", "User Friendly", "scalable", "As Needed", "robust"):
            f = uc.check_requirement(req("R1", f"The system shall be {word}."))
            self.assertIn("vague_term", types(f), word)

    def test_vague_term_inside_a_longer_word_is_not_matched(self):
        # 'fast' inside 'breakfast', 'future' inside 'futures' is not a standalone term
        self.assertEqual(types(uc.check_requirement(req("R1", "The system shall log breakfast orders."))), [])

    def test_all_vague_terms_in_one_requirement_give_one_finding(self):
        f = uc.check_requirement(req("R1", "The system shall be fast and scalable."))
        self.assertEqual(types(f), ["vague_term"])
        self.assertIn("fast", f[0]["matched_text"])
        self.assertIn("scalable", f[0]["matched_text"])

    def test_weak_modals(self):
        for word in ("should", "may", "could", "might", "would"):
            f = uc.check_requirement(req("R1", f"The system {word} send an email."))
            self.assertIn("weak_modal", types(f), word)

    def test_requirement_with_only_a_weak_modal_is_not_also_called_missing_shall(self):
        self.assertEqual(types(uc.check_requirement(req("R1", "The system should send an email."))), ["weak_modal"])

    def test_open_ended_wording(self):
        for text in ("The system shall support PDF, DOCX, etc.", "The system shall support formats such as PDF.",
                     "The system shall allow edit and/or review.", "The system shall support PDF and so on."):
            self.assertIn("open_ended_list", types(uc.check_requirement(req("R1", text))), text)

    def test_compound_requirement(self):
        f = uc.check_requirement(req("R1", "The system shall log in users and shall log out users."))
        self.assertEqual(types(f), ["compound_requirement"])

    def test_one_shall_with_two_actions_is_not_flagged(self):
        # This is a known limit of the rule: it counts 'shall', not verbs.
        self.assertEqual(uc.check_requirement(req("R1", "The system shall log in and log out users.")), [])

    def test_no_mandatory_verb(self):
        self.assertEqual(types(uc.check_requirement(req("R1", "Users upload documents."))), ["no_mandatory_verb"])

    def test_empty_requirement(self):
        self.assertEqual(types(uc.check_requirement(req("R1", ""))), ["empty_requirement"])

    def test_several_problems_in_one_requirement_are_all_reported(self):
        f = uc.check_requirement(req("R1", "The system should be fast, etc."))
        self.assertEqual(sorted(types(f)), ["open_ended_list", "vague_term", "weak_modal"])


class TestNearDuplicates(unittest.TestCase):
    def test_identical_text_is_flagged(self):
        rows = [req("A", "The system shall export reports."), req("B", "The system shall export reports.")]
        self.assertEqual(types(uc.check_near_duplicates(rows)), ["near_duplicate"])

    def test_one_word_change_is_flagged(self):
        rows = [req("A", "The system shall allow authorised users to upload controlled documents to a library."),
                req("B", "The system shall allow authorised users to upload controlled documents into a library.")]
        self.assertEqual(len(uc.check_near_duplicates(rows)), 1)

    def test_different_requirements_are_not_flagged(self):
        rows = [req("A", "The system shall record an audit trail of each change."),
                req("B", "The system shall restrict access to approved groups.")]
        self.assertEqual(uc.check_near_duplicates(rows), [])

    def test_paraphrase_is_a_known_miss(self):
        rows = [req("A", "The system shall maintain version history and prevent standard users from deleting previous versions."),
                req("B", "The system shall keep every earlier version of a document and stop standard users from removing them.")]
        self.assertEqual(uc.check_near_duplicates(rows), [])

    def test_overlap_at_and_above_threshold_is_flagged_below_is_not(self):
        base = "The system shall alpha beta gamma delta."
        at = req("B", "The system shall alpha beta.")                      # 2 of 4 words shared = 0.50
        above = req("C", "The system shall alpha beta gamma.")             # 3 of 4 = 0.75
        below = req("D", "The system shall alpha epsilon zeta eta.")       # 1 of 7 = 0.14
        for other, expected in ((at, 1), (above, 1), (below, 0)):
            self.assertEqual(len(uc.check_near_duplicates([req("A", base), other])), expected, other["requirement_text"])

    def test_threshold_is_the_documented_constant(self):
        self.assertEqual(uc.NEAR_DUPLICATE_THRESHOLD, 0.5)

    def test_pair_is_reported_once_with_both_ids(self):
        f = uc.check_near_duplicates([req("A", "The system shall export reports."), req("B", "The system shall export reports.")])
        self.assertEqual(f[0]["req_ids"], "A;B")

    def test_jaccard_edge_cases(self):
        self.assertEqual(uc.jaccard(set(), set()), 0.0)
        self.assertEqual(uc.jaccard({"a"}, {"a"}), 1.0)
        self.assertEqual(uc.jaccard({"a"}, {"b"}), 0.0)


class TestTopicCoverage(unittest.TestCase):
    def test_missing_topics_are_reported(self):
        f = uc.check_topic_coverage([req("A", "The system shall record an audit trail.")])
        topics = {x["topic"] for x in f}
        self.assertIn("backup_restore", topics)
        self.assertIn("retention", topics)
        self.assertNotIn("audit_trail", topics)

    def test_covered_topic_is_not_reported(self):
        f = uc.check_topic_coverage([req("A", "The system shall back up all records daily and shall restore them within one hour.")])
        self.assertNotIn("backup_restore", {x["topic"] for x in f})

    def test_word_retain_alone_does_not_count_as_retention(self):
        f = uc.check_topic_coverage([req("A", "The system shall retain version history.")])
        self.assertIn("retention", {x["topic"] for x in f})

    def test_every_topic_is_missing_in_an_empty_urs(self):
        self.assertEqual(len(uc.check_topic_coverage([])), len(uc.EXPECTED_TOPICS))


class TestLoading(unittest.TestCase):
    def _write(self, text, bom=False):
        d = tempfile.mkdtemp()
        p = Path(d) / "urs.csv"
        data = text.encode("utf-8")
        p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data)
        return p

    def test_missing_column(self):
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            uc.load_urs(self._write("req_id,category\nR1,X\n"))

    def test_duplicate_req_id(self):
        with self.assertRaisesRegex(ValueError, "duplicate req_id"):
            uc.load_urs(self._write("req_id,category,requirement_text\nR1,X,a\nR1,X,b\n"))

    def test_empty_req_id(self):
        with self.assertRaisesRegex(ValueError, "empty req_id"):
            uc.load_urs(self._write("req_id,category,requirement_text\n,X,a\n"))

    def test_bom_accepted(self):
        self.assertEqual(len(uc.load_urs(self._write("req_id,category,requirement_text\nR1,X,a\n", bom=True))), 1)

    def test_main_returns_error_code_for_bad_file(self):
        self.assertEqual(uc.main(["--urs", str(self._write("only\n1\n")), "--out-dir", tempfile.mkdtemp()]), 2)


class TestAnswerKeyHelpers(unittest.TestCase):
    def test_parse_alternatives(self):
        self.assertEqual(uc.parse_alternatives("URS-003;URS-013|URS-012;URS-013"),
                         [frozenset({"URS-003", "URS-013"}), frozenset({"URS-012", "URS-013"})])

    def test_ai_flag_matches_when_it_names_a_superset(self):
        key = {"issue_type": "contradiction", "req_ids": "URS-003;URS-013|URS-012;URS-013"}
        self.assertTrue(uc.ai_issue_matches({"type": "contradiction", "req_ids": ["URS-013", "URS-012"]}, key))
        self.assertTrue(uc.ai_issue_matches({"type": "contradiction", "req_ids": ["URS-003", "URS-012", "URS-013"]}, key))

    def test_ai_flag_does_not_match_wrong_type_or_incomplete_set(self):
        key = {"issue_type": "contradiction", "req_ids": "URS-003;URS-013"}
        self.assertFalse(uc.ai_issue_matches({"type": "duplicate", "req_ids": ["URS-003", "URS-013"]}, key))
        self.assertFalse(uc.ai_issue_matches({"type": "contradiction", "req_ids": ["URS-013"]}, key))


class TestAgainstSampleUrs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = uc.load_urs(DATA / "urs.csv")
        cls.key = uc.load_key(DATA / "urs_answer_key.csv")
        cls.findings = uc.run_checks(cls.rows)
        cls.detected, cls.unmatched, cls.ai_only, cls.clean, cls.clean_flagged = ev.evaluate(cls.findings, cls.key, cls.rows)

    def test_sample_has_17_requirements_and_11_planted_weaknesses(self):
        self.assertEqual(len(self.rows), 17)
        self.assertEqual(len(self.key), 11)

    def test_all_rule_detectable_weaknesses_found(self):
        self.assertEqual(len(self.detected), 9)
        self.assertTrue(all(h for _, h in self.detected))

    def test_no_false_positives(self):
        self.assertEqual([f["issue_type"] for f in self.unmatched], [])

    def test_unnamed_requirements_are_not_flagged(self):
        self.assertEqual(sorted(self.clean), ["URS-002", "URS-004", "URS-007", "URS-008", "URS-009", "URS-010"])
        self.assertEqual(self.clean_flagged, [])

    def test_ai_only_weaknesses_are_not_found_by_rules(self):
        self.assertTrue(all(h is None for _, h in self.ai_only))

    def test_findings_are_deterministic(self):
        self.assertEqual(self.findings, uc.run_checks(uc.load_urs(DATA / "urs.csv")))

    def test_checks_do_not_modify_the_urs_file(self):
        before = (DATA / "urs.csv").read_bytes()
        uc.run_checks(uc.load_urs(DATA / "urs.csv"))
        self.assertEqual(before, (DATA / "urs.csv").read_bytes())

    def test_finding_ids_are_sequential(self):
        self.assertEqual([f["finding_id"] for f in self.findings], [f"F-{i:03d}" for i in range(1, len(self.findings) + 1)])


if __name__ == "__main__":
    unittest.main()
