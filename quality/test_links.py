import copy,csv,hashlib,json,shutil,tempfile,unittest
from pathlib import Path
import ledger as L
from project import rollup

class ProjectTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)/'station'
        shutil.copytree(Path(__file__).parent/'pilot'/'station',self.root)
        self.file=self.root/'ledger.json'
        self.data=L.load(self.file)
    def commit(self):
        self.file.write_text(json.dumps(self.data),encoding='utf-8')
    def bad(self):
        self.commit()
        with self.assertRaises(ValueError):L.inspect(self.file)
    def test_original(self):
        a=rollup(self.file)
        self.assertEqual(a['metrics']['blind_clear']['n'],2)
        self.assertIsNone(a['metrics']['editor_minutes'])
        self.assertTrue(a['pending'])
        self.assertIsNone(a['review'])
    def test_versions(self):
        old=L.inspect(self.file)
        self.data['evidence'][0]['locator']+=' revised'
        self.commit()
        self.assertEqual(list(L.diff(old,L.inspect(self.file))['affected']),['STN-01'])
        self.assertEqual(L.diff(old,old)['affected'],{})
    def test_alignment_tasks(self):
        p=self.data['claims'][0]['panels'][0]
        for flag,msg in [('mismatch','图文冲突'),('unchecked','待核图文一致性')]:
            p['consistency']=flag
            self.commit()
            tasks=[x['claim_id'] for x in rollup(self.file)['pending'] if msg in x['task']]
            self.assertEqual(tasks,['STN-01'])
    def test_precise_location(self):
        before=L.inspect(self.file)
        self.data['evidence'][0]['locator']='New location'
        self.commit()
        after=L.inspect(self.file)
        res=L.diff(before,after)['affected']['STN-01']
        self.assertNotEqual(res['previous']['source_locations'],res['review']['source_locations'])
        self.assertEqual(res['review']['panels'][0]['element'],'counts')
        self.assertIn('绿色',res['review']['check_question'])
        self.assertEqual(after['claims']['STN-01']['source_locations'][0]['locator'],'New location')
    def test_figure(self):
        self.data['claims'][0]['panels'][0]['element']='disappeared';self.bad()
    def test_anchor(self):
        self.data['files'][0]['anchor']='unfindable';self.bad()
    def test_scope(self):
        self.data['files'][0]['file']='../secret.txt';self.bad()
    def test_old_read(self):
        with (self.root/'panel.png').open('ab') as f:f.write(b'changed')
        self.bad()
    def test_too_strong(self):
        self.data['claims'][0]['type']='observed';self.bad()
    def test_dup_claim(self):
        self.data['claims'].append(self.data['claims'][0]);self.bad()
    def test_unknown(self):
        self.data['claims'][1]['sources']=['?'];self.bad()
    def test_project_mismatch(self):
        before=L.inspect(self.file)
        with self.assertRaises(ValueError):L.diff(before,dict(before,project='other'))
    def test_csv(self):
        f=self.root/'copy.csv'; L.export(self.file,f)
        with f.open(encoding='utf-8-sig',newline='') as v:rows=list(csv.reader(v))
        self.assertEqual(len(rows),3)
        self.assertEqual(len(rows[0]),len(rows[2]))
        with self.assertRaises(FileExistsError):L.export(self.file,f)
    def test_receipt(self):
        log=self.root/'review.json'; artifact=self.root/'panel.png'
        sha=hashlib.sha256(artifact.read_bytes()).hexdigest()
        h=dict(manuscript_id=self.data['project'],version=self.data['version'],scope=self.data['scope'],sha256=sha)
        doc=dict(h,case_type='training',reviews=[dict(h,origin='internal',id='R0',state='received',source='合成',items=[])])
        log.write_text(json.dumps(doc),encoding='utf-8')
        self.assertEqual(rollup(self.file,log,artifact)['review']['verified_external'],0)
        with self.assertRaises(ValueError):rollup(self.file,log,self.root/'panel.svg')
        doc['version']='other';log.write_text(json.dumps(doc),encoding='utf-8')
        with self.assertRaises(ValueError):rollup(self.file,log,artifact)
    def test_coverage(self):
        p=Path(__file__).parent/'coverage'/'demo'
        with self.assertRaises(ValueError):rollup(self.file,plan=p/'plan.json')
        res=rollup(self.file,plan=p/'plan.json',screen=p/'screening.csv')
        self.assertEqual(res['coverage']['pending'],3)
    def test_coverage_links(self):
        p=Path(__file__).parent/'coverage'/'demo'
        with (p/'screening.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        rows[0].update(decision='include',kind='primary',fulltext='yes',audit='verified',locator='图1',directions='D',claim_ids='STN-01')
        tab=self.root/'test.csv'
        with tab.open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
        with self.assertRaises(ValueError):rollup(self.file,plan=p/'plan.json',screen=tab)
        self.data['evidence'][0]['record_id']=rows[0]['record_id']
        self.commit()
        self.assertEqual(rollup(self.file,plan=p/'plan.json',screen=tab)['coverage']['included'],1)

if __name__=='__main__':unittest.main()
