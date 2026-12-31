from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
import re
from qc57 import compare, scan, paragraphs

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SK=ROOT/'.agents/skills/run-research-team'

class CheckWriting(unittest.TestCase):
    def sample(self,s):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path=Path(tmp.name)/"a.md"
        path.write_text(s,encoding="utf8")
        return list(paragraphs(path))
    def word(self,xml):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path=Path(tmp.name)/"a.docx"
        begin='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        with ZipFile(path,"w") as z:
            z.writestr('word/document.xml',begin+xml+'</w:body></w:document>')
        return list(paragraphs(path))
    def test_pair_no_change(self):
        self.assertEqual(compare("The disc may release 2 ng.","Each disc may release 2 ng."),{})
    def test_pair_dose(self):
        x=compare("A dose of 2 ng/mL on day 1","A dose of 20 mg/mL on day 1")
        self.assertTrue({'数值及方向','单位和时间'}<=x.keys())
    def test_percent(self):
        self.assertIn('单位和时间', compare("增加 2 个百分点","增加 2%"))
    def test_negation(self):
        self.assertIn("否定或强度",compare("did not increase","did increase"))
        self.assertIn("否定或强度",compare("可能相关","证实相关"))
    def test_comparison(self):
        self.assertIn("参照线索",compare("vs. blank","vs. uniform"))
    def test_citations(self):
        self.assertIn("引文和图表",compare("Fig. 2 [1]","Fig. 3 [2]"))
    def test_missing_pair(self):
        with self.assertRaises(ValueError):compare("","a")
    def test_plain(self):
        self.assertEqual(self.sample("# Title\n\nFirst line\nsecond line\n\n| a | b |\n\n# References\n\nnext"),[("L3","First line second line")])
    def test_word(self):
        p="<w:p><w:r><w:t>x</w:t></w:r></w:p>"
        self.assertEqual(self.word(p+"<w:tbl>"+p+"</w:tbl>"+p.replace("x","参考文献")+p),[("P1","x")])
    def test_redline(self):
        with self.assertRaises(ValueError):self.word("<w:p><w:del/></w:p>")
    def test_repeat(self):
        x=scan([("a","A particularly long repeated paragraph."),("b","A particularly long repeated paragraph.")])
        self.assertEqual(x[0]["related"],"a")
    def test_three_openings(self):
        self.assertEqual(len(scan([("p"+str(i),"The results of this test "+str(i)) for i in range(3)])),1)
    def test_questions(self):
        self.assertEqual(len(scan([("p1","在哪里？为什么？")])),1)
        self.assertEqual(scan([("p1","Why did closure slow?")]),[])
    def test_scaffold(self):
        self.assertEqual(len(scan([("p1","Taken together, further research is needed.")])),2)
        self.assertEqual(len(scan([("p1","综上所述，仍需进一步研究。")])),2)
    def test_entry(self):
        for p in [ROOT/'AGENTS.md',ROOT/'README.md',ROOT/'START.md',SK/'SKILL.md',SK/'templates/writing_notes.md']:
            s=p.read_text("utf8")
            for key in ['V5.7','quality/writing/','只审不改']:
                self.assertIn(key,s,p)
            if p != ROOT/'README.md':
                self.assertIn('claim_id',s,p)
    def test_chat_bundle(self):
        chat=(ROOT/'CellWeft-Chat.txt').read_text('utf8')
        names=re.findall(r'^========== (.+?) ==========$',chat,re.M)
        self.assertIn('quality/writing/CellWeft_Review_Writing_QC_CN.md',names)
        self.assertIn('AGENTS.md',names)
        self.assertIn('.agents/skills/run-research-team/SKILL.md',names)
        for name in [*names,'LICENSE']:
            path=(ROOT/name).resolve()
            self.assertTrue(path.is_relative_to(ROOT))
            self.assertEqual(chat.count(path.read_text('utf8').strip()),1,name)
    def test_claude(self):
        entry=(ROOT/'.claude/skills/run-research-team/SKILL.md').read_text('utf8')
        self.assertIn('quality/writing/CellWeft_Review_Writing_QC_CN.md',entry)
        self.assertIn('只审不改',entry)
    def test_examples(self):
        demo=HERE/'examples'
        self.assertEqual(len(scan(list(paragraphs(demo/'draft.txt')))),2)
        changes=compare(*[(demo/f).read_text('utf8') for f in ('before.txt','after.txt')])
        self.assertTrue({'数值及方向','否定或强度','参照线索'}<=changes.keys())
        self.assertIn('单位和时间',compare('24 hours','24 days'))
    def test_roles(self):
        for name in ('editor-in-chief.md','revision-cycle.md','reader.md','originality.md','coupled-review.md','Review_Bot_Writing_Standard_CN.md','CellWeft_Review_Writing_Playbook_CN.md'):
            self.assertIn('quality/writing/',(SK/'references'/name).read_text('utf8'),name)
    def test_links(self):
        for p in [*ROOT.glob('*.md'),*HERE.glob('*.md'),*SK.rglob('*.md'),ROOT/'quality/README.md',ROOT/'examples/worksheet.md']:
            for link in re.findall(r'\]\(([^)]+)\)',p.read_text('utf8')):
                if link.startswith(('https://','http://','mailto:')):
                    continue
                if 'writing/' in link or p.parent==HERE:
                    dest=(p.parent/link.split('#')[0]).resolve()
                    self.assertTrue(dest.is_relative_to(ROOT) and dest.is_file(),(p,link))
    def test_scope(self):
        doc=(HERE/'CellWeft_Review_Writing_QC_CN.md').read_text('utf8')
        for k in ['独立','待核','可选','建议','必改','只审不改','限定','claim_id','原样保留','未应用','翻译']:
            self.assertIn(k,doc)
if __name__=='__main__':
    unittest.main()
