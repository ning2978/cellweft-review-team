"""离线回归测试。运行 python -B test_reader_stage.py，无须真实稿件。"""
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import reader_stage as stage
from reader_excerpt import excerpt


def paragraphs(*texts):
    return [(line, False, False) for line in texts]


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.rows = paragraphs("题名", "摘要", "摘要内容", "引言", "正文内容", "六、结论", "判断。")

    def test_previous_excerpt(self):
        self.assertEqual(excerpt(self.rows, 1, 2, 3), "题名\n\n摘要\n\n摘要内容")

    def test_separate(self):
        self.assertEqual(stage.extract(self.rows, "4-5", "6-7", "body"), "引言\n\n正文内容")
        self.assertEqual(stage.extract(self.rows, "4-5", "6-7", "conclusion"), "六、结论\n\n判断。")

    def test_supported_headings(self):
        for title in ("6. 结论", "结语", "第六节 总结", "Conclusions", "VI. Concluding remarks",
                      "6.2. Conclusions", "6 Conclusion", "6．結論"):
            with self.subTest(title=title):
                rows = paragraphs("The authors studied the issue.", title, "Final claim.")
                self.assertEqual(stage.extract(rows, "1-1", "2-3", "body"), rows[0][0])

    def test_bounds(self):
        for body, end in [("5-4", "6-7"), ("4-5", "5-7"), ("4-5", "6-6"),
                          ("0-5", "6-7"), ("4-5", "6-8"), ("4-4", "6-7"),
                          ("4–5", "6-7"), ("4", "6-7"), ("4-5", "6-5")]:
            with self.subTest(body=body, end=end), self.assertRaises(stage.Stop):
                stage.extract(self.rows, body, end, "body")

    def test_suspect_heading(self):
        for line in ("5. Conclusions", "IV. Discussion and Conclusions", "七、结论与展望",
                     "总结", "结论：本节的答案", "Conclusions: hidden", "综上所述，待续。"):
            with self.subTest(line=line), self.assertRaises(stage.Stop):
                stage.extract(paragraphs(line, "结论", "结束。"), "1-1", "2-3", "body")

    def test_wrong_boundary(self):
        with self.assertRaises(stage.Stop):
            stage.extract(self.rows, "4-4", "5-7", "body")

    def test_sensitive_text_blocks_both_stages(self):
        for line in ("作者：秘密", "编辑注", "内部意见", "答案：不确定", "参考文献",
                     "RDR-009", "TODO", "Reviewer comments", "author@test.example.org",
                     "[text](hidden)", "x\u200fy"):
            for mode in ("body", "conclusion"):
                with self.subTest(line=line, mode=mode), self.assertRaises(stage.Stop):
                    stage.extract(paragraphs("正文", "结论", line), "1-1", "2-3", mode)

    def test_material_name(self):
        rows = paragraphs("We studied D@CuS.", "结论", "TBD")
        self.assertEqual(stage.extract(rows, "1-1", "2-3", "body"), "We studied D@CuS.")

    def run_stage(self, file, *options):
        return subprocess.run([sys.executable, "-B", str(Path(stage.__file__).resolve()), str(file),
                               "--body", "1-2", "--conclusion", "3-4", "--stage", "body", *options],
                              capture_output=True, text=True, encoding="utf-8", timeout=15)

    def test_cli_markdown(self):
        with TemporaryDirectory() as directory:
            p = Path(directory) / "internal.md"
            p.write_text("# Intro\n\n**TEXT**\n## 4. Conclusions\nPRIVATE", encoding="utf-8-sig")
            res = self.run_stage(p)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "Intro\n\nTEXT\n")
            bad = self.run_stage(p, "--stage", "conclusion")
            self.assertNotEqual(bad.returncode, 0)
            self.assertEqual(bad.stdout, "")
            self.assertNotIn("internal.md", bad.stderr)

    def test_cli_hidden(self):
        with TemporaryDirectory() as directory:
            p = Path(directory) / "private.txt"
            p.write_text("Intro\nText\nConclusions\n<!-- SECRET -->", encoding="utf-8")
            res = self.run_stage(p)
            self.assertNotEqual(res.returncode, 0)
            self.assertEqual(res.stdout, "")
            self.assertNotIn("SECRET", res.stderr)

    def test_cli_docx(self):
        with TemporaryDirectory() as directory:
            p = Path(directory) / "example.docx"
            for extra, comment in [("", False), ("<w:drawing/>", False),
                                   ("<w:ins/>", False), ("", True)]:
                xml = ('<w:document xmlns:w="urn:example"><w:body>'
                       '<w:p><w:r><w:t>引言</w:t></w:r></w:p>'
                       '<w:tbl><w:p><w:r><w:t>TABLE</w:t></w:r></w:p></w:tbl>'
                       '<w:p><w:r><w:t>主体</w:t></w:r></w:p>'
                       '<w:p><w:r><w:t>结论</w:t></w:r></w:p>'
                       '<w:p><w:r><w:t>SECRET</w:t>' + extra + '</w:r></w:p>'
                       '</w:body></w:document>')
                with ZipFile(p, "w") as archive:
                    archive.writestr("word/document.xml", xml)
                    if comment:
                        archive.writestr("word/comments.xml", "<comments/>")
                result = self.run_stage(p)
                if extra or comment:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "引言\n\n主体\n")
                self.assertNotIn("SECRET", result.stderr)


if __name__ == "__main__":
    unittest.main()
