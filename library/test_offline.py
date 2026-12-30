"""Offline checks with synthetic inputs. No project data or online access required."""
from pathlib import Path
from xml.sax.saxutils import escape
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

BASE = Path(__file__).resolve().parents[1]
EXAMPLE = BASE / "audit" / "example"


def docx(path, paragraphs):
    # Only the document part is needed by the reference parser.
    body = ''.join(f"<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>" for line in paragraphs)
    xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f'<w:body>{body}</w:body></w:document>')
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", xml.encode())


class PaperChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def cli(self, script, *args, expected=0):
        run = subprocess.run([sys.executable, "-B", str(BASE / script), *args],
                             cwd=self.work, capture_output=True, encoding="utf8",
                             env=dict(os.environ, PYTHONUTF8="1"))
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def test_inventory(self):
        first = "Demo A. Synthetic teaching scores in a short test. Example. 2000. doi:10.0000/cellweft-demo"
        docx(self.work/"a.docx", ["Synthetic data [1–2].", "References", "[1] " + first,
                                  "[2] Demo B. Fictional assay of <test> scores. Example. 2000."])
        docx(self.work/"b.docx", ["Second mention [1].", "参考文献", "1. " + first])
        (self.work/"notes.json").write_text(json.dumps({
            "10.0000/cellweft-demo": {"loc":"test section"}
        }), encoding="utf8")
        result = json.loads(self.cli("library/manage.py", "index", "--doc", "Demo=a.docx",
                                      "--doc", "Other=b.docx", "--out", "out",
                                      "--history", "notes.json"))
        self.assertEqual([result[n] for n in ("refs","unique","cross","links","history")],
                         [3,2,1,3,1])
        dest = self.work/"out"
        self.assertEqual(len(list(dest.glob("*.csv"))), 10)
        self.assertIn("&lt;test&gt;", (dest/"CellWeft_Catalog.html").read_text(encoding="utf8"))
        self.assertEqual((dest/"CellWeft.ris").read_text(encoding="utf8").count("TY  - JOUR"), 2)
        cat = json.loads((dest/"catalog.json").read_text(encoding="utf8"))
        self.assertEqual(cat["rows"][0]["state"], "未匹配")
        self.assertIn("只预览", self.cli("library/manage.py","get","out/catalog.json",
                                     "--only","Demo:1","--out","inbox"))
        self.assertFalse((self.work/"inbox"/"downloads.jsonl").exists())
        self.cli("library/manage.py","index","--doc","Demo=a.docx","--out","out",expected=2)

    def test_audit_gap(self):
        result = self.cli("audit/check.py","check",EXAMPLE/"scope.csv",EXAMPLE/"audit.csv",expected=1)
        self.assertIn("P02", result)
        self.assertIn("待处理 1 对", result)
        self.cli("audit/check.py","init",EXAMPLE/"scope.csv","audit.csv")
        self.cli("audit/check.py","init",EXAMPLE/"scope.csv","audit.csv",expected=2)

    def test_blind_comparison(self):
        q = EXAMPLE/"questions.csv"
        self.cli("audit/blind.py","split",q,"read")
        self.cli("audit/blind.py","compare",q,"read",expected=2)
        for reader in "AB":
            path = self.work/"read"/(reader+".csv")
            with path.open(encoding="utf-8-sig",newline="") as f:
                head, fields = list(csv.reader(f))
            self.assertNotIn("工具乙", "".join(fields))
            fields[5:] = [reader, "demo", "S01", "20 名", "同组", "6 到 7", "未报告新题"]
            with path.open("w",encoding="utf-8-sig",newline="") as f:
                csv.writer(f).writerows([head,fields])
        self.cli("audit/blind.py","compare",q,"read")
        contents = (self.work/"read"/"compare.csv").read_text(encoding="utf-8-sig")
        self.assertIn("待核", contents)


if __name__ == "__main__":
    unittest.main()
