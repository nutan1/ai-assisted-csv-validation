"""Checks the planted errors used by the website reviewer test (reviewer-test/errors.js)."""
import copy
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = json.loads((ROOT / "reviewer-test" / "errors.js").read_text(encoding="utf-8").split("window.RT_BANK = ", 1)[1].rstrip().rstrip(";"))
DRAFTS = {r["req_id"]: r for r in json.loads((ROOT / "evaluation" / "responses" / "p3_run1.json").read_text(encoding="utf-8"))["requirements"]}


def plant(draft, change):
    d = copy.deepcopy(draft)
    if "risk" in change:
        d["risk"], d["risk_reason"] = change["risk"], change["risk_reason"]
    for i, v in change.get("tests", {}).items():
        d["test_cases"][int(i)].update(v)
    d["test_cases"] = [t for i, t in enumerate(d["test_cases"]) if i not in change.get("drop", [])]
    return d


class PlantedErrors(unittest.TestCase):
    def test_ids_are_unique_and_enough_requirements(self):
        self.assertEqual(len({e["id"] for e in BANK["errors"]}), len(BANK["errors"]))
        self.assertGreaterEqual(len({e["req_id"] for e in BANK["errors"]}), 10)

    def test_every_error_changes_a_real_draft_and_keeps_a_test(self):
        for e in BANK["errors"]:
            with self.subTest(e["id"]):
                base = DRAFTS[e["req_id"]]
                bad = plant(base, e["change"])
                self.assertNotEqual(bad, base)
                self.assertTrue(bad["test_cases"])
                self.assertTrue(e["why"].strip())

    def test_types_are_known_and_all_used(self):
        used = {t for e in BANK["errors"] for t in e["types"]}
        self.assertEqual(used, set(BANK["types"]))

    def test_changes_point_at_existing_tests(self):
        for e in BANK["errors"]:
            n = len(DRAFTS[e["req_id"]]["test_cases"])
            for i in [int(k) for k in e["change"].get("tests", {})] + e["change"].get("drop", []):
                self.assertLess(i, n, e["id"])


if __name__ == "__main__":
    unittest.main()
