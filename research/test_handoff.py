"""离线验证交接记录和评估信息隔离。"""
import copy
import json
from pathlib import Path
import unittest
from handoff import Invalid, render, unique

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"), object_pairs_hook=unique)


class Checks(unittest.TestCase):
    def setUp(self):
        self.r = load("pilot/record.json")
        self.one = self.r["候选"][0]

    def test_report(self):
        s = render(self.r)
        self.assertIn("退回补证", s)
        self.assertIn(self.one["回执"]["针对性反例"], s)

    def test_isolation(self):
        other = copy.deepcopy(self.one)
        other.update(候选编号="EX-2", 问题="OTHER-QUESTION")
        self.r["候选"].append(other)
        visible = render(self.r, "PD-01")
        self.assertIn(self.one["问题"], visible)
        for hidden in ("OTHER-QUESTION", "EX-2", "回执", *self.one["回执"].values()):
            self.assertNotIn(hidden, visible)

    def test_missing(self):
        del self.one["来源定位"]
        self.assertRaises(Invalid, render, self.r)

    def test_no_candidate(self):
        case = load("pilot/no-candidate.json")
        self.assertIn("本次零项", render(case))
        del case["零项原因"]
        self.assertRaises(Invalid, render, case)

    def test_pending(self):
        self.one["回执"] = None
        self.assertIn("待评", render(self.r))

    def test_duplicates(self):
        self.r["候选"].append(self.one)
        self.assertRaises(Invalid, render, self.r)
        self.assertRaises(Invalid, unique, [("x", 1), ("x", 2)])

    def test_contradiction(self):
        self.one["回执"]["评估方式"] = "未评"
        self.assertRaises(Invalid, render, self.r)

    def test_unknown_id(self):
        self.assertRaises(Invalid, render, self.r, "OTHER")

    def test_incomplete(self):
        self.assertRaises(Invalid, render, load("research/template.json"))


if __name__ == "__main__":
    unittest.main()
