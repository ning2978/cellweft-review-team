import copy
import json
import unittest
from pathlib import Path
from arbitrate import assess


def example():
    return json.loads(Path(__file__).with_name('example.json').read_text(encoding='utf-8-sig'))


def fixture():
    # Synthetic fixture exercises the live branch in memory only.
    d = example()
    d.update(case_type='live', jobs={'R2': dict(job_id='test',nonce='n',origin='external')})
    r = d['reviews'][1]
    r.update(state='received', authorized=True, authorization_ref='demo', api_key_used=False,
             paid_extra=False, identity_verified=True, non_gpt_verified=True, family='other',
             model='demo', provider='test', identity_source='platform_log', identity_ref='demo',
             receipt_ref='demo', received_on='2026-12-30', blind_verified=True, job_id='test', nonce='n')
    return d, r


class Arbitration(unittest.TestCase):
    def test_example(self):
        result = assess(example())
        self.assertEqual(result['verified_external'], 0)
        self.assertEqual(result['counts_by_receipt']['R1'],
                         {'采纳':1,'误判':1,'待核':1,'独有采纳':1})
        self.assertEqual(result['open'], [['W-03','Q1']])

    def test_gate(self):
        d, r = fixture()
        self.assertEqual(assess(d,d['sha256'])['verified_external'],1)
        for k, v in dict(authorized=False, api_key_used=True, model='GPT-6', identity_verified=False,
                         identity_source='self', blind_verified=False, version='r2', scope='all',
                         nonce='bad', origin='probe', paid_extra=True, non_gpt_verified='true').items():
            with self.subTest(key=k):
                original = r[k]
                r[k] = v
                self.assertEqual(assess(d,d['sha256'])['verified_external'],0)
                r[k] = original
        self.assertEqual(assess(d)['verified_external'],0)
        self.assertEqual(assess(d,'b'*64)['verified_external'],0)
        d['case_type']='training'
        self.assertEqual(assess(d,d['sha256'])['verified_external'],0)

    def test_shared_issue_and_conflict(self):
        d, r = fixture()
        r['items'] = copy.deepcopy(d['reviews'][0]['items'][:1])
        self.assertNotIn('独有采纳',assess(d,d['sha256'])['counts_by_receipt']['R1'])
        r['items'][0].update(level='建议', ruling='误判')
        self.assertTrue(assess(d,d['sha256'])['conflicts'])

    def test_replay_and_probe(self):
        d, r = fixture()
        r['origin'] = d['jobs']['R2']['origin'] = 'probe'
        result = assess(d,d['sha256'])
        self.assertEqual(result['receipts'][1]['gate'],'probe_only')
        self.assertEqual(result['verified_external'],0)
        d['jobs']['R3'] = d['jobs']['R2']
        d['reviews'].append(dict(r,id='R3'))
        with self.assertRaises(ValueError):
            assess(d,d['sha256'])

    def test_closure(self):
        d = example()
        r = d['reviews'][0]
        r['items']=r['items'][:1]
        rev = dict(version='r2', before='v', after='?', material=True)
        r['items'][0]['revision']=rev
        self.assertTrue(assess(d)['open'])
        rev['recheck']=dict(by='R1', version='r2', passed=True, evidence='p.1')
        self.assertEqual(assess(d)['records'][0]['next_step'],'fresh_reader')
        rev['reader']=dict(id='new',version='r2',blind=True,passed=True,retelling='提案')
        self.assertEqual(assess(d)['editorial_round'],'本轮可结束')
        rev['recheck']['version']='r1'
        self.assertTrue(assess(d)['open'])

    def test_invalid_and_optional(self):
        d = example()
        it = d['reviews'][0]['items'][0]
        del it['acceptance']
        with self.assertRaises(ValueError):
            assess(d)
        it.update(level='可选')
        self.assertFalse(assess(d)['open'])
        d['reviews'][0]['items'].append(it)
        with self.assertRaises(ValueError):
            assess(d)

if __name__ == '__main__':
    unittest.main()
