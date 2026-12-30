"""用虚构题卡检查首评材料隔离和裁决记录。"""
import json
import unittest
from pathlib import Path

from check import brief, check, unique


class SelectionTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).with_name("example.json")
        self.data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        self.first, self.second = self.data["cards"]

    def test_no_project_selected(self):
        check(self.data)

    def test_brief_is_neutral_and_reusable(self):
        self.first.update(rank=1, original=True, old_review="内部意见")
        result = brief(self.data)
        self.assertEqual(set(result), {"cards"})
        self.assertEqual([c["id"] for c in result["cards"]], ["G8", "T3"])
        for card in result["cards"]:
            self.assertEqual(set(card), {"id", "audience", "scope", "question", "sources"})
        self.assertEqual(brief(result), result)
        self.assertRaises(ValueError, check, result)

    def test_no_nested_feedback(self):
        self.first["sources"].append({"rank": 1})
        self.assertRaises(ValueError, brief, self.data)

    def test_identity(self):
        self.assertRaises(ValueError, brief, {"cards": []})
        self.second["id"] = self.first["id"].lower()
        self.assertRaises(ValueError, brief, self.data)
        self.assertRaises(ValueError, unique, [("id", "T3"), ("id", "G8")])

    def test_each_card_needs_both_reviews_and_reply(self):
        for obj, key in [(self.first, "decision"), (self.second, "mode"),
                         (self.second["editor"], "reply"),
                         *((self.first["challenge"], k) for k in ("keep", "objection", "basis", "reconsider"))]:
            with self.subTest(key=key):
                value = obj.pop(key)
                self.assertRaises(ValueError, check, self.data)
                obj[key] = value

    def test_unverified_evidence(self):
        for verdict in ("B", "C", "U"):
            self.first["editor"]["verdict"] = verdict
            check(self.data)
        for verdict in ("A", "D", "unknown"):
            self.first["editor"]["verdict"] = verdict
            self.assertRaises(ValueError, check, self.data)
        self.first["editor"].update(core_checked="false", verdict="A")
        self.assertRaises(ValueError, check, self.data)

    def test_checked_evidence_requires_sources(self):
        self.second["mode"] = "independent"
        for verdict in ("A", "B", "C", "D"):
            self.second["editor"]["verdict"] = verdict
            check(self.data)
        self.second["sources"] = []
        self.assertRaises(ValueError, check, self.data)


if __name__ == "__main__":
    unittest.main()
