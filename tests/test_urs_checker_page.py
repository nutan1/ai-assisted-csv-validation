"""Keeps the website URS checker (urs-checker/data.js) in step with src/urs_checks.py and data/urs/urs.csv."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import urs_checks as u  # noqa: E402


def load_page_data():
    text = (ROOT / "urs-checker" / "data.js").read_text(encoding="utf-8")
    return json.loads(text.split("window.URS_DATA = ", 1)[1].rstrip().rstrip(";"))


class PageDataMatchesPython(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_page_data()
        cls.samples = {s["id"]: s["rows"] for s in cls.data["samples"]}

    def test_rule_lists_match(self):
        r = self.data["rules"]
        self.assertEqual(r["vague_terms"], u.VAGUE_TERMS)
        self.assertEqual(r["weak_modals"], u.WEAK_MODALS)
        self.assertEqual(set(r["stopwords"]), u.STOPWORDS)
        self.assertEqual(r["near_duplicate_threshold"], u.NEAR_DUPLICATE_THRESHOLD)
        self.assertEqual(r["expected_topics"], u.EXPECTED_TOPICS)

    def test_sharepoint_sample_matches_csv(self):
        rows = [{k: r[k] for k in ("req_id", "requirement_text")} for r in u.load_urs(u.DEFAULT_URS)]
        self.assertEqual(self.samples["sharepoint"], rows)

    def test_sample_findings(self):
        counts = {k: len(u.run_checks(v)) for k, v in self.samples.items()}
        self.assertEqual(counts, {"sharepoint": 9, "lims": 10, "clear": 0})


if __name__ == "__main__":
    unittest.main()
