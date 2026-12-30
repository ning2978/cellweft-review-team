"""Combine project ledger, optional screening table and review receipts without mixing versions."""
import argparse, csv, hashlib, json, math, sys
from pathlib import Path
import ledger as L
from arbitration.arbitrate import assess
sys.path.insert(0,str(Path(__file__).resolve().parent/'coverage'))
from screen import report,read_rows,tags

def ratio(n,d):
    return {'n':n,'d':d,'fraction':round(n/d,4) if d else None}

def rollup(ledger,review=None,frozen=None,plan=None,screen=None):
    data=L.load(ledger)
    state=L.inspect(ledger)
    ids=set(state['claims'])
    metrics={'editor_minutes':data.get('editor_minutes')}
    mins=metrics['editor_minutes']
    L.ensure(mins is None or (type(mins) in (float,int) and math.isfinite(mins) and mins>=0),'人工时间无效')
    panels={}
    for r in data['claims']:
        for a in r.get('panels',[]):
            k=(a['source'],a['element'],a['export'])
            values=(a['review'],a.get('consistency','unchecked'),a.get('reviewer'),a.get('consistency_note'))
            L.ensure(values[1] in ('unchecked','matched','mismatch'),'图文核对状态错误')
            if values[1]!='unchecked':L.required(a,'reviewer','consistency_note')
            L.ensure(panels.setdefault(k,values)==values,'同一面板有不同读者或核对状态，须先裁决')
    for key,j,ok in [('blind_clear',0,'clear'),('text_figure_match',1,'matched')]:
        metrics[key]=ratio(sum(x[j]==ok for x in panels.values()),len(panels))
        metrics[key]['unassessed']=sum(x[j]=='unchecked' for x in panels.values())
    result={'project':data['project'],'version':data['version'],'metrics':metrics,
            'review':None,'coverage':None,'pending':state['pending'],'submission':'未判断，作者终审'}
    L.ensure(bool(plan)==bool(screen),'筛选表和清单必须配套')
    if plan:
        rows=list(read_rows(screen))
        result['coverage']=report(rows,plan)
        for row in rows:
            for cid in tags(row['claim_ids']):
                L.ensure(cid in ids,'题录引用未知判断 '+cid)
                sources={e.get('record_id') for e in data['evidence'] if e['id'] in state['claims'][cid]['sources']}
                if row['audit']=='verified':
                    L.ensure(row['record_id'] in sources,'核准题录与判断缺双向关联 '+cid)
        result['coverage']['note']+=' 请核对实际检索范围与稿件版本。'
    L.ensure(bool(review)==bool(frozen),'审稿记录必须与冻结文件一起提供')
    if review:
        record=L.load(review)
        L.ensure(all(record[k]==data[m] for k,m in [('manuscript_id','project'),('version','version'),('scope','scope')]),'稿件、版本或范围不一致')
        sha=hashlib.sha256(Path(frozen).read_bytes()).hexdigest()
        L.ensure(sha==record['sha256'],'实际送审件不匹配')
        ev=assess(record,sha)
        by_issue={}
        for row in ev['records']:
            if row['next_step']=='quarantined':continue
            item=row['record']
            L.ensure(item['claim_id'] in ids,'意见引用未登记判断 '+item['claim_id'])
            k=(item['claim_id'],item['issue_id'])
            if item['level']=='必改' or item.get('revision'):
                by_issue.setdefault(k,[]).append(row['next_step'])
        metrics['recheck_closed']=ratio(sum(set(s)=={'closed'} and list(k) not in ev['conflicts'] for k,s in by_issue.items()),len(by_issue))
        result['review']={k:ev[k] for k in ['case_type','verified_external','conflicts','open','pending','editorial_round','counts_by_receipt']}
        result['review']['receipts']={r['id']:r['gate'] for r in ev['receipts']}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('ledger',type=Path)
    for arg in ('review','frozen','plan','screen'):
        p.add_argument('--'+arg,type=Path)
    try:print(json.dumps(rollup(**vars(p.parse_args())),ensure_ascii=False,indent=2))
    except (TypeError,ValueError,OSError,KeyError,AttributeError,L.ET.ParseError,csv.Error) as e:p.error(str(e))
