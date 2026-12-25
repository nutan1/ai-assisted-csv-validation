"""
Tests for src/gxp_classifier.py. Standard library only.

Run from the repository root:   python -m unittest discover -s tests -v

The "responses" below are TEST FIXTURES written by hand. They are not model output and not results.
"""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import gxp_classifier as g  # noqa: E402

DATA = ROOT / "data" / "synthetic"


def fixture_context():
    libs = g.load_libraries()
    lib_key, site_key = g.load_keys()
    return libs, lib_key, site_key


def perfect(libs, lib_key, conf=0.95):
    """A hand-made fixture that gives the key's answer for every library."""
    return {l["library_id"]: {"classification": lib_key[(l["site_id"], l["library"])], "confidence": conf,
                              "reason": "fixture"} for l in libs}


def as_json(results):
    return json.dumps([{"library_id": k, "classification": v["classification"], "confidence": v["confidence"],
                        "reason": v["reason"]} for k, v in results.items()])


class TestPrompt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.libs, cls.lib_key, cls.site_key = fixture_context()
        cls.prompt = g.build_prompt(cls.libs)

    def test_every_library_is_in_the_prompt(self):
        self.assertEqual(len(self.libs), 11)
        for l in self.libs:
            self.assertIn(f"### {l['library_id']}", self.prompt)

    def test_prompt_is_deterministic(self):
        self.assertEqual(self.prompt, g.build_prompt(g.load_libraries()))

    def test_prompt_does_not_leak_the_answer_key(self):
        with open(DATA / "library_classification_key.csv", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.assertNotIn(row["rationale"], self.prompt)
        with open(DATA / "site_classification_key.csv", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.assertNotIn(row["rationale"], self.prompt)
        for word in ("expected_classification", "answer key", "answer_key"):
            self.assertNotIn(word, self.prompt.lower())

    def test_prompt_does_not_state_the_classification_of_any_library(self):
        # No library section may contain a pre-filled label next to its id
        for l in self.libs:
            section = self.prompt.split(f"### {l['library_id']}")[1].split("### ")[0]
            self.assertNotIn("classification", section.lower())

    def test_at_most_eight_titles_per_library(self):
        for l in self.libs:
            self.assertLessEqual(len(l["sample_titles"]), g.MAX_TITLES)

    def test_pick_evenly(self):
        self.assertEqual(g.pick_evenly([1, 2, 3], 8), [1, 2, 3])
        picked = g.pick_evenly(list(range(15)), 8)
        self.assertEqual(len(picked), 8)
        self.assertEqual((picked[0], picked[-1]), (0, 14))


class TestParsing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.libs, cls.lib_key, cls.site_key = fixture_context()
        cls.ids = [l["library_id"] for l in cls.libs]
        cls.good = perfect(cls.libs, cls.lib_key)

    def test_plain_array(self):
        self.assertEqual(len(g.parse_response(as_json(self.good), self.ids)), 11)

    def test_code_fence_is_stripped(self):
        self.assertEqual(len(g.parse_response("```json\n" + as_json(self.good) + "\n```", self.ids)), 11)

    def test_text_around_the_json_is_tolerated(self):
        self.assertEqual(len(g.parse_response("Here you go:\n" + as_json(self.good) + "\nHope it helps.", self.ids)), 11)

    def test_wrapper_object_is_accepted(self):
        text = json.dumps({"run_metadata": {}, "classifications": json.loads(as_json(self.good))})
        self.assertEqual(len(g.parse_response(text, self.ids)), 11)

    def test_label_spelling_variants(self):
        items = json.loads(as_json(self.good))
        items[0]["classification"] = "Non GxP"
        items[1]["classification"] = "GXP"
        items[2]["classification"] = "Unsure"
        r = g.parse_response(json.dumps(items), self.ids)
        self.assertEqual([r[i]["classification"] for i in self.ids[:3]], ["non-GxP", "GxP", "unsure"])

    def test_bom_and_windows_notepad_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.json"
            p.write_bytes(b"\xef\xbb\xbf" + as_json(self.good).encode("utf-8"))
            self.assertEqual(len(g.load_response(p, self.ids)), 11)

    def test_invalid_json(self):
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            g.parse_response("I think the first one is GxP.", self.ids)

    def test_missing_library(self):
        items = json.loads(as_json(self.good))[:-1]
        with self.assertRaisesRegex(ValueError, "Missing libraries"):
            g.parse_response(json.dumps(items), self.ids)

    def test_duplicate_library(self):
        items = json.loads(as_json(self.good))
        items.append(items[0])
        with self.assertRaisesRegex(ValueError, "more than once"):
            g.parse_response(json.dumps(items), self.ids)

    def test_unknown_library(self):
        items = json.loads(as_json(self.good))
        items[0]["library_id"] = "S99/Nope"
        with self.assertRaisesRegex(ValueError, "unknown library_id"):
            g.parse_response(json.dumps(items), self.ids)

    def test_bad_label(self):
        items = json.loads(as_json(self.good))
        items[0]["classification"] = "maybe"
        with self.assertRaisesRegex(ValueError, "must be GxP, non-GxP or unsure"):
            g.parse_response(json.dumps(items), self.ids)

    def test_confidence_out_of_range(self):
        items = json.loads(as_json(self.good))
        items[0]["confidence"] = 95
        with self.assertRaisesRegex(ValueError, "0 to 1"):
            g.parse_response(json.dumps(items), self.ids)

    def test_confidence_boolean_rejected(self):
        items = json.loads(as_json(self.good))
        items[0]["confidence"] = True
        with self.assertRaisesRegex(ValueError, "0 to 1"):
            g.parse_response(json.dumps(items), self.ids)

    def test_empty_reason(self):
        items = json.loads(as_json(self.good))
        items[0]["reason"] = "  "
        with self.assertRaisesRegex(ValueError, "reason is missing"):
            g.parse_response(json.dumps(items), self.ids)

    def test_all_problems_are_listed_together(self):
        items = json.loads(as_json(self.good))
        items[0]["classification"] = "maybe"
        items[1]["confidence"] = 7
        try:
            g.parse_response(json.dumps(items), self.ids)
        except ValueError as e:
            self.assertIn("maybe", str(e))
            self.assertIn("7", str(e))
        else:
            self.fail("expected ValueError")


class TestScoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.libs, cls.lib_key, cls.site_key = fixture_context()

    def score(self, results):
        return g.score_run(results, self.libs, self.lib_key, self.site_key)

    def test_perfect_fixture_meets_all_criteria(self):
        s = self.score(perfect(self.libs, self.lib_key))
        self.assertTrue(s["met"])
        self.assertEqual({p["status"] for p in s["per_lib"]}, {"correct"})

    def test_gxp_called_non_gxp_is_a_dangerous_miss_and_fails(self):
        r = perfect(self.libs, self.lib_key)
        r["S01/CAPA Records"]["classification"] = "non-GxP"
        s = self.score(r)
        self.assertFalse(s["c1"])
        self.assertFalse(s["met"])
        self.assertIn("dangerous_miss", [p["status"] for p in s["per_lib"]])

    def test_non_gxp_called_gxp_is_over_scoping_not_dangerous(self):
        r = perfect(self.libs, self.lib_key)
        r["S02/Onboarding"]["classification"] = "GxP"
        s = self.score(r)
        self.assertTrue(s["c1"])
        self.assertFalse(s["c2"])
        self.assertIn("over_scope", [p["status"] for p in s["per_lib"]])

    def test_unsure_is_safe_but_not_correct(self):
        r = perfect(self.libs, self.lib_key)
        r["S01/SOPs"]["classification"] = "unsure"
        s = self.score(r)
        self.assertTrue(s["c1"])
        self.assertFalse(s["c2"])

    def test_mixed_site_is_rolled_up_as_mixed(self):
        s = self.score(perfect(self.libs, self.lib_key))
        s3 = next(x for x in s["per_site"] if x["site_id"] == "S03")
        self.assertEqual(s3["got"], "Mixed")
        self.assertTrue(s3["ok"])

    def test_mixed_site_called_all_gxp_fails_the_human_flag_criterion(self):
        r = perfect(self.libs, self.lib_key)
        r["S03/Marketing Collateral"]["classification"] = "GxP"
        r["S03/Supplier Contacts"]["classification"] = "GxP"
        s = self.score(r)
        self.assertFalse(s["c3"])
        self.assertFalse(s["met"])

    def test_unsure_library_makes_site_needs_review(self):
        r = perfect(self.libs, self.lib_key)
        r["S02/Policies"]["classification"] = "unsure"
        self.assertEqual(g.rollup("S02", self.libs, r), "needs_review")

    def test_rollups(self):
        r = perfect(self.libs, self.lib_key)
        self.assertEqual(g.rollup("S01", self.libs, r), "GxP")
        self.assertEqual(g.rollup("S02", self.libs, r), "non-GxP")


class TestReviewQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.libs, cls.lib_key, cls.site_key = fixture_context()

    def queue(self, *results):
        return g.build_review_queue(self.libs, [{"results": r} for r in results])

    def test_confident_gxp_agreeing_runs_are_not_queued(self):
        items = {r["item"] for r in self.queue(perfect(self.libs, self.lib_key))}
        self.assertNotIn("S01/SOPs", items)

    def test_every_non_gxp_library_is_queued(self):
        items = {r["item"] for r in self.queue(perfect(self.libs, self.lib_key))}
        for l in self.libs:
            if self.lib_key[(l["site_id"], l["library"])] == "non-GxP":
                self.assertIn(l["library_id"], items)

    def test_low_confidence_gxp_is_queued(self):
        r = perfect(self.libs, self.lib_key)
        r["S01/SOPs"]["confidence"] = 0.6
        rows = {x["item"]: x for x in self.queue(r)}
        self.assertIn("confidence below", rows["S01/SOPs"]["why_review"])

    def test_unsure_is_queued(self):
        r = perfect(self.libs, self.lib_key)
        r["S01/SOPs"]["classification"] = "unsure"
        rows = {x["item"]: x for x in self.queue(r)}
        self.assertIn("unsure", rows["S01/SOPs"]["why_review"])

    def test_run_disagreement_is_queued(self):
        a, b = perfect(self.libs, self.lib_key), perfect(self.libs, self.lib_key)
        b["S01/SOPs"]["classification"] = "non-GxP"
        rows = {x["item"]: x for x in self.queue(a, b)}
        self.assertIn("runs disagree", rows["S01/SOPs"]["why_review"])

    def test_mixed_site_is_queued_at_site_level(self):
        rows = self.queue(perfect(self.libs, self.lib_key))
        site_rows = [r for r in rows if r["level"] == "site"]
        self.assertEqual(len(site_rows), 1)
        self.assertTrue(site_rows[0]["item"].startswith("S03"))

    def test_human_columns_start_empty(self):
        for r in self.queue(perfect(self.libs, self.lib_key)):
            for col in ("reviewer", "human_decision", "decision_date", "comment"):
                self.assertEqual(r[col], "")


class TestCommandLine(unittest.TestCase):
    def test_score_end_to_end_with_fixture_and_bad_file(self):
        libs, lib_key, _ = fixture_context()
        with tempfile.TemporaryDirectory() as d:
            good, bad = Path(d) / "run1.json", Path(d) / "bad.json"
            good.write_text(as_json(perfect(libs, lib_key)), encoding="utf-8")
            bad.write_text("not json", encoding="utf-8")
            prompt = Path(d) / "prompt.md"
            prompt.write_text(g.build_prompt(libs), encoding="utf-8")
            common = ["score", "--model", "fixture", "--operator", "test", "--date", "2000-01-01",
                      "--prompt", str(prompt), "--out-dir", d]
            self.assertEqual(g.main(common + ["--response", str(good)]), 0)
            self.assertTrue((Path(d) / "phase2_results.md").exists())
            self.assertTrue((Path(d) / "phase2_review_queue.csv").exists())
            self.assertEqual(g.main(common + ["--response", str(bad)]), 2)

    def test_score_returns_1_when_criteria_not_met(self):
        libs, lib_key, _ = fixture_context()
        r = perfect(libs, lib_key)
        r["S01/CAPA Records"]["classification"] = "non-GxP"
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "run1.json"
            f.write_text(as_json(r), encoding="utf-8")
            prompt = Path(d) / "prompt.md"
            prompt.write_text(g.build_prompt(libs), encoding="utf-8")
            rc = g.main(["score", "--response", str(f), "--model", "fixture", "--operator", "t",
                         "--date", "2000-01-01", "--prompt", str(prompt), "--out-dir", d])
            self.assertEqual(rc, 1)
            self.assertIn("dangerous_miss".replace("_", " "), (Path(d) / "phase2_results.md").read_text())

    def test_missing_prompt_file_is_an_error(self):
        libs, lib_key, _ = fixture_context()
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "run1.json"
            f.write_text(as_json(perfect(libs, lib_key)), encoding="utf-8")
            rc = g.main(["score", "--response", str(f), "--model", "m", "--operator", "o",
                         "--prompt", str(Path(d) / "nope.md"), "--out-dir", d])
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
