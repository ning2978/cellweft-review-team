"""All tests run offline. All example identifiers are synthetic."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import screen as sr
from pubmed_collect import collect

PLAN=ROOT/'demo'/'plan.json'


class Check(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.temp=Path(self.d.name)
        self.testpath=self.temp/'plan.json'
        self.testpath.write_text('{"queries":[{"id":"demo","term":"synthetic query"}]}',encoding='utf-8')
        rows=sr.prepare(PLAN)[0]
        sr.write_csv(self.temp/'screen.csv',rows)
        self.rows=list(sr.read_rows(self.temp/'screen.csv'))

    def test_union(self):
        self.assertEqual(len(self.rows),3)
        self.assertEqual(self.rows[0]['queries'],'wide|branch')
        self.assertEqual(sr.report(self.rows,PLAN)['pending'],3)

    def test_grouping(self):
        for item in self.rows[:2]:
            item.update(decision='include',kind='primary',study_id='D01',directions='A|B',
                        fulltext='yes',audit='verified',locator='Fig 1',claim_ids='CW-01',acted='B')
        self.rows[2].update(decision='exclude',reason='not relevant')
        r=sr.report(self.rows,PLAN)
        self.assertTrue(r['screening_complete'])
        self.assertEqual(r['primary']['known_studies'],1)
        self.assertEqual(r['primary']['reports'],2)
        self.assertEqual(r['directions']['B']['acted']['known_studies'],1)
        self.assertEqual(r['directions']['A']['acted']['reports'],0)
        self.assertEqual(r['directions']['B']['improved']['reports'],0)

    def test_dropped_or_duplicate(self):
        for rows in (self.rows[1:],self.rows+self.rows[:1]):
            with self.assertRaises(ValueError):
                sr.report(rows,PLAN)

    def test_invalid_audit(self):
        self.rows[0].update(audit='verified',fulltext='no')
        with self.assertRaises(ValueError):
            sr.report(self.rows,PLAN)

    def test_not_overwritten(self):
        with self.assertRaises(FileExistsError):
            sr.write_csv(self.temp/'screen.csv',{})

    def test_mock_collect(self):
        es=b'<eSearchResult><Count>2</Count><IdList><Id>900000001</Id><Id>900000002</Id></IdList></eSearchResult>'
        send=Mock(side_effect=[es,(ROOT/'demo'/'sample.xml').read_bytes()])
        directory=self.temp/'out'
        self.assertEqual(collect(self.testpath,directory,'n@example.org',send)['records'],2)
        plan=directory/'plan.json'
        sr.write_csv(self.temp/'batch.tsv',sr.prepare(plan)[0])
        self.assertEqual(sr.report(sr.read_rows(self.temp/'batch.tsv'),plan)['pending'],2)
        self.assertNotIn('n@example.org',plan.read_text(encoding='utf-8'))

    def test_mock_refuse_partial(self):
        for i,es in enumerate([b'<Count>10001</Count>',b'<Count>2</Count><IdList><Id>1</Id></IdList>',
                                b'<Count>1</Count><IdList><Id>1</Id></IdList>',b'<ERROR>network missing</ERROR>']):
            directory=self.temp/str(i)
            send=Mock(side_effect=[b'<eSearchResult>'+es+b'</eSearchResult>',(ROOT/'demo'/'sample.xml').read_bytes()])
            with self.assertRaises(ValueError):
                collect(self.testpath,directory,'n@example.org',send)
            self.assertFalse((directory/'plan.json').exists())

    def test_mock_zero(self):
        send=Mock(return_value=b'<eSearchResult><Count>0</Count><IdList/></eSearchResult>')
        self.assertEqual(collect(self.testpath,self.temp/'zero','n@example.org',send)['records'],0)

    def test_csv_identity_conflict(self):
        (self.temp/'source.csv').write_text('pmid,doi\n1,10.1234/a\n2,10.1234/A\n',encoding='utf-8')
        self.testpath.write_text(json.dumps(dict(queries=[dict(id='A',count=2,files=['source.csv'])])),encoding='utf-8')
        with self.assertRaises(ValueError):
            sr.prepare(self.testpath)


if __name__=='__main__':
    unittest.main()
