"""Synthetic fixture tests only. No scientific performance is measured."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("cw_benchmark", Path(__file__).with_name("benchmark.py"))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)


def row(uid, verdict):
    return dict(id=uid, verdict=verdict, reason="结构测试用例")


class BenchTests(unittest.TestCase):
    def test_no_key_in_export(self):
        bank, key = b.bank()
        self.assertEqual(len(key), 14)
        for rec in bank["cases"]:
            self.assertEqual(set(rec), {"facts", "id", "candidate"})

    def test_empty(self):
        result = b.score([])
        self.assertFalse(result["complete"])
        self.assertEqual(result["counts"]["missing_error"], 8)
        self.assertEqual(result["counts"]["missing_control"], 6)
        self.assertIsNone(result["metrics"]["errors_decided"]["fraction"])

    def test_abstention(self):
        result = b.score([row("C01", "uncertain"), row("C02", "uncertain")])
        self.assertEqual(result["counts"]["uncertain_error"], 1)
        self.assertEqual(result["counts"]["uncertain_control"], 1)
        self.assertEqual(result["metrics"]["decided"]["n"], 0)
        self.assertEqual(result["metrics"]["submitted"]["n"], 2)

    def test_decisions(self):
        r = b.score([row("C01", "revise"), row("C02", "keep"), row("C03", "revise"), row("C04", "keep")])
        for k in ("hit", "miss", "false_alarm", "correct_keep"):
            self.assertEqual(r["counts"][k], 1)
        m = r["metrics"]
        self.assertEqual(m["errors_decided"], b.ratio(2, 4))
        self.assertEqual(m["detection_all_errors"], b.ratio(1, 8))
        self.assertEqual(m["false_alarm_all_controls"], b.ratio(1, 6))
        self.assertEqual(m["false_alarm_decided_controls"], b.ratio(1, 2))

    def test_malformed(self):
        for invalid in [[row("foo", "keep")], [row("C01", "missing")],
                        [row("C01", "keep")]*2, [dict(id="C01", verdict="keep", reason=" ")],
                        [dict(id="C01", verdict="keep")], {}]:
            with self.assertRaises(ValueError):
                b.score(invalid)

    def test_all_revise(self):
        out = b.score([row(x, "revise") for x in b.bank()[1]])
        self.assertTrue(out["complete"])
        self.assertEqual(out["counts"]["false_alarm"], 6)


if __name__ == "__main__":
    unittest.main()
