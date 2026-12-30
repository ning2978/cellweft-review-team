"""Exercise the review ledger, editorial advice and CLI with synthetic records."""

import csv
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import outline_overlap as overlap


UNITS = ("2.1", "2.2")


def table(header, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(header)
    writer.writerows(rows)
    stream.seek(0)
    return stream


def paper(key="a", scope="core", status="read"):
    anchors = ("accepted", "source", "2026-12-29", "§2", "end")
    if status == "pending":
        anchors = ("",) * 5
    return (key, scope, "Test " + key, *anchors, status, "evidence, scope")


def marks(key="a", grades="HP"):
    return [(key, unit, grade, "§2", "test") for unit, grade in zip(UNITS, grades)]


def summary(papers, rows):
    return overlap.summarize(table(overlap.COLUMNS, rows), UNITS, table(overlap.LEDGER, papers))


def assessment():
    details = {k: "示例" for k in ("状态", "位置", "先例", "新增", "依据", "边界")}
    return {
        "稿件": "示例", "范围": "主问题", "重合程度": "高", "学术增量": "高",
        "重合依据": "相同问题", "增量依据": "不同证据", "最强反例": "例外",
        "改判条件": "取得关键补件", "未决": [],
        "五种增量": {k: dict(details, 等级="高") for k in overlap.TYPES},
    }


def cli(papers, rows, report):
    sources = {
        "map.csv": table(overlap.COLUMNS, rows),
        "ledger.csv": table(overlap.LEDGER, papers),
        "assessment.json": io.StringIO(json.dumps(report, ensure_ascii=False)),
    }
    args = ["outline_overlap.py", "map.csv", "--fulltexts", "ledger.csv",
            "--units", *UNITS, "--assessment", "assessment.json"]
    output = io.StringIO()
    with patch("sys.argv", args), patch.object(Path, "open", lambda path, **kw: sources[path.name]):
        with redirect_stdout(output):
            overlap.main()
    return json.loads(output.getvalue())


class ReviewScopeTests(unittest.TestCase):
    def assert_no_overall_ratio(self, result):
        self.assertFalse(result["fractions_available"])
        for entry in [*result["per_review"].values(), result["across_reviews"]]:
            if entry is not None:
                self.assertNotIn("direct", entry)
                self.assertNotIn("at_least_partial", entry)

    def test_complete_overlapping_reviews_count_each_unit_once(self):
        result = cli([paper(), paper("b"), paper("c", "targeted")],
                     marks("A") + marks("b", "HN"), assessment())
        self.assertEqual(result["scope_status"], "full")
        self.assertTrue(result["fractions_available"])
        self.assertEqual(result["across_reviews"]["direct"], "1/2")
        self.assertEqual(result["across_reviews"]["at_least_partial"], "2/2")
        self.assertEqual(result["assessment"]["状态"], "已评")
        self.assertEqual(result["assessment"]["建议"], "核实整篇新增判断")

    def test_matrix_only_suggests_checks(self):
        for similarity in ("高", "中", "低"):
            for gain in ("高", "中", "低"):
                with self.subTest(similarity=similarity, gain=gain):
                    report = {**assessment(), "重合程度": similarity, "学术增量": gain}
                    advice = cli([paper()], marks(), report)["assessment"]
                    self.assertIn("仅供比选", advice["用途"])
                    self.assertNotRegex(advice["建议"], "写作|继续|推进|立项|淘汰")

    def test_only_auxiliary_gap_is_limited_to_core_comparison(self):
        for status in ("pending", "limited"):
            with self.subTest(status=status):
                result = cli([paper(), paper("b", "targeted", status)], marks(), assessment())
                self.assert_no_overall_ratio(result)
                self.assertEqual(result["scope_status"], "core_only")
                self.assertEqual(result["pending_checks"]["b"]["status"], status)
                self.assertEqual(result["core_fractions"]["reviews"], ["a"])
                self.assertEqual(result["core_fractions"]["across_reviews"]["direct"], "1/2")
                self.assertEqual(result["assessment"]["状态"], "核心已评")

    def test_core_gap_takes_precedence_over_auxiliary_gap(self):
        papers = [paper(), paper("b", status="pending"), paper("c", "targeted", "pending")]
        for grades, expected in (("HP", "HP"), ("BN", "UU"), ("NP", "UP")):
            with self.subTest(grades=grades):
                result = cli(papers, marks("a", grades) + marks("b", "UU"), assessment())
                self.assert_no_overall_ratio(result)
                self.assertEqual(result["scope_status"], "provisional")
                self.assertIsNone(result["core_fractions"])
                self.assertEqual(result["highest_confirmed"], dict(zip(UNITS, expected)))
                self.assertEqual(result["assessment"]["状态"], "暂评")

    def test_missing_one_figure_preserves_supported_match(self):
        result = summary([paper(status="limited")], marks("a", "PU"))
        self.assert_no_overall_ratio(result)
        self.assertEqual(result["scope_status"], "provisional")
        self.assertEqual(result["unresolved"], [["a", "2.2"]])
        self.assertEqual(result["highest_confirmed"]["2.1"], "P")

    def test_no_verifiable_core_cannot_receive_a_grade(self):
        for papers, rows in (([paper(scope="targeted")], []),
                             ([paper(scope="targeted", status="pending")], []),
                             ([paper(status="pending")], marks("a", "UU")),
                             ([paper(status="limited")], marks("a", "UU"))):
            with self.subTest(papers=papers):
                result = cli(papers, rows, assessment())
                self.assert_no_overall_ratio(result)
                self.assertEqual(result["scope_status"], "pending")
                self.assertIsNone(result["core_fractions"])
                self.assertEqual(result["assessment"]["重合程度"], "待核")
                self.assertEqual(result["assessment"]["学术增量"], "待核")
                if not rows:
                    self.assertIsNone(result["across_reviews"])

    def test_unsettled_assessment_never_reports_an_overall_ratio(self):
        for change, expected in (({"未决": ["关键反例"]}, "暂评"), ({"学术增量": "待核"}, "整体待核")):
            for papers in ([paper()], [paper(), paper("b", "targeted", "pending")]):
                with self.subTest(change=change, papers=papers):
                    result = cli(papers, marks(), {**assessment(), **change})
                    self.assertEqual(result["assessment"]["状态"], expected)
                    self.assert_no_overall_ratio(result)
                    self.assertIsNone(result["core_fractions"])

    def test_inconsistent_or_omitted_records_are_rejected(self):
        for papers, rows in (([], []), ([paper(status="pending")], marks("a", "NU")),
                             ([paper(status="limited")], marks()), ([paper()], marks("a", "HU")),
                             ([paper(scope="targeted")], marks()), ([paper()], marks("a", "H")),
                             ([paper(), paper("b", status="pending")], marks()),
                             ([paper(), paper("A")], marks()), ([paper()], marks() + marks()),
                             ([paper()], marks("a", "HX")), ([paper()], marks("z"))):
            with self.subTest(papers=papers, rows=rows), self.assertRaises(ValueError):
                summary(papers, rows)

    def test_incomplete_evidence_anchors_or_editorial_report_rejected(self):
        for index in (3, 4, 5, 6, 7, 9):
            row = list(paper())
            row[index] = ""
            with self.subTest(index=index), self.assertRaises(ValueError):
                summary([row], marks())
        report = assessment()
        del report["五种增量"]["应用"]
        with self.assertRaises(ValueError):
            overlap.assess(summary([paper()], marks()), report)


if __name__ == "__main__":
    unittest.main()
