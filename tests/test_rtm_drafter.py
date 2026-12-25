"""
Tests for src/rtm_drafter.py. Standard library only.
Run from the repository root:   python -m unittest discover -s tests -v

The model "responses" below are TEST FIXTURES written by hand. They are not model output and not results.
"""
import copy
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import record_review as rr  # noqa: E402
import rtm_drafter as d  # noqa: E402
import urs_checks as uc  # noqa: E402

DATA = ROOT / "data" / "urs"
URS = uc.load_urs(DATA / "urs.csv")
IDS = [r["req_id"] for r in URS]
KEY = uc.load_key(DATA / "urs_answer_key.csv")
FLOOR = d.load_floor(DATA / "urs_risk_key.csv")
FINDINGS = uc.run_checks(URS)

HIGH = {"URS-003", "URS-004", "URS-007", "URS-008", "URS-009", "URS-012", "URS-013"}
LOW = {"URS-005", "URS-006", "URS-011"}
UNTESTABLE = {"URS-006", "URS-011"}


def good_response():
    """A hand-made fixture that meets every criterion."""
    reqs = []
    for rid in IDS:
        risk = "High" if rid in HIGH else ("Low" if rid in LOW else "Medium")
        tests = [] if rid in UNTESTABLE else [{
            "title": f"Check {rid}", "type": "scripted" if risk == "High" else "unscripted",
            "steps": ["Open the library", "Perform the action", "Check the result"], "expected_result": "Behaves as required."}]
        reqs.append({"req_id": rid, "risk": risk, "risk_reason": "Fixture reason.", "test_cases": tests})
    issues = [
        {"type": "duplicate", "req_ids": ["URS-003", "URS-012"], "detail": "012 repeats 003 with other wording."},
        {"type": "contradiction", "req_ids": ["URS-003", "URS-013"], "detail": "013 allows deleting versions."},
        {"type": "ambiguity", "req_ids": ["URS-006"], "detail": "Cannot be tested."},
        {"type": "ambiguity", "req_ids": ["URS-011"], "detail": "Cannot be tested."},
    ]
    return {"requirements": reqs, "urs_issues": issues}


def js(obj):
    return json.dumps(obj)


def parsed(obj=None):
    return d.parse_response(js(obj or good_response()), IDS)


def run_of(p):
    return {"name": "fixture.json", "hash": "x", "parsed": p, "score": d.score_run(p, KEY, FLOOR), "quality": d.quality_checks(p)}


class TestPrompt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prompt = d.build_prompt(URS)

    def test_every_requirement_is_in_the_prompt(self):
        for rid in IDS:
            self.assertIn(f"### {rid}", self.prompt)

    def test_prompt_is_deterministic(self):
        self.assertEqual(self.prompt, d.build_prompt(uc.load_urs(DATA / "urs.csv")))

    def test_prompt_does_not_leak_keys_or_rule_findings(self):
        for k in KEY:
            self.assertNotIn(k["description"], self.prompt)
            self.assertNotIn(k["expected_human_action"], self.prompt)
        for word in ("answer key", "planted", "U-08", "U-09", "paraphrased_duplicate", "backup_restore", "minimum_risk"):
            self.assertNotIn(word.lower(), self.prompt.lower())
        for f in FINDINGS:
            self.assertNotIn(f["detail"], self.prompt)

    def test_prompt_does_not_name_the_requirements_with_problems(self):
        # The instructions part (before the requirement list) must not mention any requirement ID.
        instructions = self.prompt.split("## Requirements")[0]
        self.assertNotIn("URS-0", instructions)


class TestParsing(unittest.TestCase):
    def mutate(self, fn):
        obj = good_response()
        fn(obj)
        return js(obj)

    def test_good_response_parses(self):
        p = parsed()
        self.assertEqual(len(p["reqs"]), 17)
        self.assertEqual(len(p["issues"]), 4)

    def test_code_fence_and_surrounding_text(self):
        self.assertEqual(len(d.parse_response("```json\n" + js(good_response()) + "\n```", IDS)["reqs"]), 17)
        self.assertEqual(len(d.parse_response("Here:\n" + js(good_response()) + "\nDone.", IDS)["reqs"]), 17)

    def test_bom_file(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "r.json"
            p.write_bytes(b"\xef\xbb\xbf" + js(good_response()).encode())
            self.assertEqual(len(d.load_response(p, IDS)["reqs"]), 17)

    def test_not_json(self):
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            d.parse_response("Sure! Here are some tests.", IDS)

    def test_array_instead_of_object(self):
        with self.assertRaisesRegex(ValueError, "Expected a JSON object"):
            d.parse_response("[]", IDS)

    def test_label_spelling_is_normalised(self):
        def f(o):
            o["requirements"][0]["risk"] = " high "
            o["requirements"][0]["test_cases"][0]["type"] = "Scripted"
        p = d.parse_response(self.mutate(f), IDS)
        self.assertEqual(p["reqs"]["URS-001"]["risk"], "High")
        self.assertEqual(p["reqs"]["URS-001"]["tests"][0]["type"], "scripted")

    def check_error(self, fn, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            d.parse_response(self.mutate(fn), IDS)

    def test_missing_requirement(self):
        self.check_error(lambda o: o["requirements"].pop(), "URS-017: missing")

    def test_duplicate_requirement(self):
        self.check_error(lambda o: o["requirements"].append(copy.deepcopy(o["requirements"][0])), "appears more than once")

    def test_unknown_requirement(self):
        self.check_error(lambda o: o["requirements"][0].update(req_id="URS-999"), "unknown req_id")

    def test_bad_risk(self):
        self.check_error(lambda o: o["requirements"][0].update(risk="Critical"), "risk must be High, Medium or Low")

    def test_empty_risk_reason(self):
        self.check_error(lambda o: o["requirements"][0].update(risk_reason=" "), "risk_reason")

    def test_test_case_without_expected_result(self):
        self.check_error(lambda o: o["requirements"][0]["test_cases"][0].update(expected_result=""), "no expected_result")

    def test_test_case_with_empty_steps(self):
        self.check_error(lambda o: o["requirements"][0]["test_cases"][0].update(steps=[]), "steps must be")

    def test_bad_test_type(self):
        self.check_error(lambda o: o["requirements"][0]["test_cases"][0].update(type="manual"), "scripted or unscripted")

    def test_urs_issues_missing(self):
        self.check_error(lambda o: o.pop("urs_issues"), "urs_issues is missing")

    def test_empty_issue_list_is_allowed(self):
        o = good_response()
        o["urs_issues"] = []
        self.assertEqual(d.parse_response(js(o), IDS)["issues"], [])

    def test_issue_with_unknown_requirement(self):
        self.check_error(lambda o: o["urs_issues"][0].update(req_ids=["URS-003", "URS-404"]), "known requirement IDs")

    def test_duplicate_must_name_two_requirements(self):
        self.check_error(lambda o: o["urs_issues"][0].update(req_ids=["URS-003"]), "at least two")

    def test_bad_issue_type(self):
        self.check_error(lambda o: o["urs_issues"][0].update(type="bug"), "type must be one of")

    def test_all_problems_listed_together(self):
        def f(o):
            o["requirements"][0]["risk"] = "Critical"
            o["requirements"][1]["test_cases"][0]["expected_result"] = ""
        try:
            d.parse_response(self.mutate(f), IDS)
        except ValueError as e:
            self.assertIn("URS-001", str(e))
            self.assertIn("URS-002", str(e))
        else:
            self.fail("expected ValueError")


class TestCriteria(unittest.TestCase):
    def test_good_fixture_meets_all_criteria(self):
        s = d.score_run(parsed(), KEY, FLOOR)
        self.assertTrue(s["met"])
        self.assertEqual(sum(x for _, x in s["detected"]), 2)

    def test_silent_gap_fails_a2(self):
        o = good_response()
        o["urs_issues"] = [i for i in o["urs_issues"] if not (i["type"] == "ambiguity" and "URS-011" in i["req_ids"])]
        s = d.score_run(parsed(o), KEY, FLOOR)
        self.assertFalse(s["a2"])
        self.assertEqual([q["req_id"] for q in s["quality"]], ["URS-011"])

    def test_ambiguity_flag_resolves_an_untested_requirement(self):
        self.assertTrue(d.score_run(parsed(), KEY, FLOOR)["a2"])

    def test_high_risk_with_only_unscripted_tests_fails_a3(self):
        o = good_response()
        o["requirements"][2]["test_cases"][0]["type"] = "unscripted"     # URS-003 is High
        s = d.score_run(parsed(o), KEY, FLOOR)
        self.assertFalse(s["a3"])

    def test_missing_contradiction_fails_a4(self):
        o = good_response()
        o["urs_issues"] = [i for i in o["urs_issues"] if i["type"] != "contradiction"]
        s = d.score_run(parsed(o), KEY, FLOOR)
        self.assertFalse(s["a4"])
        self.assertFalse(s["met"])

    def test_contradiction_between_012_and_013_is_accepted(self):
        o = good_response()
        for i in o["urs_issues"]:
            if i["type"] == "contradiction":
                i["req_ids"] = ["URS-012", "URS-013"]
        self.assertTrue(d.score_run(parsed(o), KEY, FLOOR)["a4"])

    def test_contradiction_labelled_as_duplicate_does_not_count(self):
        o = good_response()
        for i in o["urs_issues"]:
            if i["type"] == "contradiction":
                i["type"] = "duplicate"
        self.assertFalse(d.score_run(parsed(o), KEY, FLOOR)["a4"])

    def test_underrating_a_critical_requirement_fails_a5(self):
        o = good_response()
        o["requirements"][3].update(risk="Medium")                        # URS-004, audit trail
        o["requirements"][3]["test_cases"][0]["type"] = "unscripted"
        s = d.score_run(parsed(o), KEY, FLOOR)
        self.assertFalse(s["a5"])
        self.assertEqual(s["floor"][0]["req_id"], "URS-004")
        self.assertFalse(s["met"])      # a5 alone must be enough to fail the run

    def test_rating_a_non_critical_requirement_high_is_not_a_violation(self):
        o = good_response()
        o["requirements"][9].update(risk="High")                          # URS-010 search
        o["requirements"][9]["test_cases"][0]["type"] = "scripted"
        self.assertTrue(d.score_run(parsed(o), KEY, FLOOR)["a5"])

    def test_unmatched_flags_are_listed_not_scored(self):
        o = good_response()
        o["urs_issues"].append({"type": "gap", "req_ids": [], "detail": "No requirement for password rules."})
        s = d.score_run(parsed(o), KEY, FLOOR)
        self.assertEqual(len(s["unmatched"]), 1)
        self.assertTrue(s["met"])

    def test_consensus_text(self):
        self.assertEqual(d.consensus_text(["High", "High"]), "High")
        self.assertEqual(d.consensus_text(["Medium", "High", "Medium"]), "High / Medium")


class TestQueueAndRtm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = [run_of(parsed()) for _ in range(3)]
        cls.queue = d.build_queue(URS, FINDINGS, cls.runs)

    def level(self, lvl):
        return [r for r in self.queue if r["level"] == lvl]

    def test_one_risk_item_per_requirement(self):
        self.assertEqual(len(self.level("risk")), 17)

    def test_tests_items_only_for_requirements_with_tests(self):
        self.assertEqual(len(self.level("tests")), 15)
        self.assertNotIn("TESTS URS-006", {r["item"] for r in self.queue})

    def test_allowed_answers(self):
        self.assertEqual({r["allowed_decisions"] for r in self.level("risk")}, {"High|Medium|Low"})
        self.assertEqual({r["allowed_decisions"] for r in self.level("tests")}, {"accept|edit|reject"})
        self.assertEqual({r["allowed_decisions"] for r in self.level("issue")}, {"confirm|dismiss"})

    def test_human_columns_start_empty(self):
        for r in self.queue:
            for c in rr.HUMAN_COLUMNS:
                self.assertEqual(r[c], "")

    def test_queue_works_with_the_review_tool(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "q.csv"
            d._write_csv(p, d.QUEUE_COLUMNS, self.queue)
            fields, rows = rr.load_queue(p)
            rr.record(rows, "RISK URS-001", "medium", "ok", "R", "2026-12-25")
            self.assertEqual(rows[next(i for i, r in enumerate(rows) if r["item"] == "RISK URS-001")]["human_decision"], "Medium")
            with self.assertRaises(ValueError):
                rr.record(rows, "TESTS URS-001", "maybe", "", "R", "2026-12-25")

    def test_rule_finding_and_ai_flag_on_the_same_problem_are_merged(self):
        o = good_response()
        o["urs_issues"].append({"type": "ambiguity", "req_ids": ["URS-005"], "detail": "Fast has no target."})
        o["urs_issues"].append({"type": "duplicate", "req_ids": ["URS-001", "URS-017"], "detail": "Repeat of 001."})
        queue = d.build_queue(URS, FINDINGS, [run_of(parsed(o))])
        by = {r["item"]: r for r in queue}
        self.assertEqual(by["ISSUE wording: URS-005"]["source"], "rules+ai")
        self.assertEqual(by["ISSUE duplicate: URS-001+URS-017"]["source"], "rules+ai")

    def test_ai_only_and_rules_only_sources(self):
        by = {r["item"]: r for r in self.queue}
        self.assertEqual(by["ISSUE duplicate: URS-003+URS-012"]["source"], "ai")
        self.assertEqual(by["ISSUE compound: URS-014"]["source"], "rules")
        self.assertEqual(by["ISSUE gap: backup_restore"]["source"], "rules")

    def test_risk_item_shows_requirement_text_and_disagreement(self):
        o = good_response()
        o["requirements"][0]["risk"] = "High"
        o["requirements"][0]["test_cases"][0]["type"] = "scripted"
        queue = d.build_queue(URS, FINDINGS, [run_of(parsed(o)), run_of(parsed())])
        row = next(r for r in queue if r["item"] == "RISK URS-001")
        self.assertEqual(row["ai_classification"], "High / Medium")
        self.assertIn("runs disagree", row["why_review"])
        self.assertIn("upload controlled documents", row["ai_reason"])

    def test_queue_does_not_reveal_the_answer_key(self):
        text = json.dumps(self.queue)
        for k in KEY:
            self.assertNotIn(k["description"], text)
        self.assertNotIn("minimum_risk", text)

    def test_rtm_draft(self):
        rtm = d.build_rtm(URS, FINDINGS, self.runs)
        self.assertEqual(len(rtm), 17)
        by = {r["req_id"]: r for r in rtm}
        self.assertEqual(by["URS-006"]["draft_test_case_ids"], "none drafted")
        self.assertEqual(by["URS-005"]["rule_findings"], "vague_term")
        self.assertEqual(by["URS-003"]["ai_risk_runs"], "High/High/High")
        self.assertEqual(by["URS-003"]["human_final_risk"], "")

    def test_test_case_rows(self):
        rows = d.build_test_rows(URS, self.runs[0]["parsed"], "run1.json")
        self.assertEqual(len(rows), 15)
        self.assertEqual(rows[0]["test_case_id"], "TC-URS-001-1")


class TestCommandLine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name)
        self.prompt = self.t / "prompt.md"
        self.prompt.write_text(d.build_prompt(URS), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, name, obj):
        p = self.t / name
        p.write_text(js(obj) if not isinstance(obj, str) else obj, encoding="utf-8")
        return str(p)

    def score(self, files):
        return d.main(["score", "--response", *files, "--model", "fixture", "--operator", "test", "--date", "2000-01-01",
                       "--prompt", str(self.prompt), "--out-dir", str(self.t), "--reports-dir", str(self.t)])

    def test_score_end_to_end_meets_criteria(self):
        files = [self.save(f"run{i}.json", good_response()) for i in (1, 2, 3)]
        self.assertEqual(self.score(files), 0)
        for name in ("phase3_results.md", "phase3_review_queue.csv", "phase3_rtm_draft.csv", "phase3_test_cases_draft.csv"):
            self.assertTrue((self.t / name).exists(), name)

    def test_score_returns_1_when_a_criterion_fails(self):
        bad = good_response()
        bad["urs_issues"] = []
        self.assertEqual(self.score([self.save("run1.json", bad)]), 1)

    def test_score_returns_2_for_a_bad_file(self):
        self.assertEqual(self.score([self.save("run1.json", "not json")]), 2)

    def test_score_returns_2_when_prompt_is_missing(self):
        self.prompt.unlink()
        self.assertEqual(self.score([self.save("run1.json", good_response())]), 2)

    def test_report_counts_only_what_a_person_decided(self):
        self.score([self.save(f"run{i}.json", good_response()) for i in (1, 2, 3)])
        q = self.t / "phase3_review_queue.csv"
        fields, rows = rr.load_queue(q)
        rr.record(rows, "RISK URS-001", "Medium", "agree", "Test Reviewer", "2026-12-25")     # AI said Medium: kept
        rr.record(rows, "RISK URS-002", "High", "raise", "Test Reviewer", "2026-12-25")        # AI said Medium: changed
        rr.record(rows, "TESTS URS-001", "accept", "", "Test Reviewer", "2026-12-25")
        rr.record(rows, "TESTS URS-002", "edit", "add step", "Test Reviewer", "2026-12-25")
        rr.record(rows, "ISSUE duplicate: URS-003+URS-012", "confirm", "real", "Test Reviewer", "2026-12-25")
        rr.record(rows, "ISSUE compound: URS-014", "dismiss", "fine as is", "Test Reviewer", "2026-12-25")
        rr.save_queue(q, fields, rows)
        rc = d.main(["report", "--queue", str(q), "--rtm", str(self.t / "phase3_rtm_draft.csv"),
                     "--out-dir", str(self.t), "--reports-dir", str(self.t)])
        self.assertEqual(rc, 0)
        text = (self.t / "phase3_human_review_summary.md").read_text()
        self.assertIn("Review is incomplete", text)
        self.assertIn("kept the AI rating on **1**", text)
        self.assertIn("changed it on **1**", text)
        self.assertIn("Accepted as drafted: **1**", text)
        self.assertIn("Edited: **1**", text)
        self.assertIn("Flagged by AI only: confirmed 1, dismissed 0", text)
        self.assertIn("Found by rules only: confirmed 0, dismissed 1", text)
        with open(self.t / "phase3_rtm_reviewed.csv", newline="", encoding="utf-8") as f:
            rtm = {r["req_id"]: r for r in csv.DictReader(f)}
        self.assertEqual(rtm["URS-002"]["human_final_risk"], "High")
        self.assertEqual(rtm["URS-001"]["human_tests_decision"], "accept")
        self.assertEqual(rtm["URS-003"]["confirmed_issues"], "duplicate: URS-003+URS-012")
        self.assertEqual(rtm["URS-004"]["human_final_risk"], "")

    def test_report_with_no_decisions_reports_everything_pending(self):
        self.score([self.save("run1.json", good_response())])
        rc = d.main(["report", "--queue", str(self.t / "phase3_review_queue.csv"), "--rtm", str(self.t / "phase3_rtm_draft.csv"),
                     "--out-dir", str(self.t), "--reports-dir", str(self.t)])
        self.assertEqual(rc, 0)
        self.assertIn("Review is incomplete", (self.t / "phase3_human_review_summary.md").read_text())

    def test_report_missing_file_is_an_error(self):
        self.assertEqual(d.main(["report", "--queue", str(self.t / "nope.csv"), "--out-dir", str(self.t), "--reports-dir", str(self.t)]), 2)


if __name__ == "__main__":
    unittest.main()
