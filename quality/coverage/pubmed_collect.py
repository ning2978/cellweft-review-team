"""Optional single-process PubMed ESearch / EFetch collector. No API key."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import xml.etree.ElementTree as ET

from screen import load_plan, need, prepare, xml_rows


def request(endpoint, fields):
    url = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'+endpoint+'.fcgi'
    query = Request(url, data=urlencode(fields).encode('ascii'),headers={'User-Agent':'CellWeftReview/5.0'})
    for attempt in range(3):
        time.sleep(.40)
        try:
            with urlopen(query,timeout=60) as r:
                return r.read()
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==2:
                raise
            time.sleep(4*(attempt+1))


def collect(plan, directory, email, send=request):
    need(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email), '请提供接收 NCBI 联系邮件的地址')
    data=load_plan(plan)
    directory.mkdir(parents=True,exist_ok=False)
    result = {'retrieved_utc':datetime.now(timezone.utc).isoformat(),'queries':[]}
    fields = dict(tool='CellWeftReview',email=email,db='pubmed',retmode='xml')
    for num,q in enumerate(data['queries'],1):
        name,term=q['id'],q['term'].strip()
        need(term, name+' 检索式为空')
        base='q%03d'%num
        raw=send('esearch',dict(fields,term=term,retmax='10000'))
        (directory/(base+'_ids.xml')).write_bytes(raw)
        root=ET.fromstring(raw)
        need(root.tag=='eSearchResult' and root.find('.//ERROR') is None and root.find('ErrorList') is None, name+' 检索错误，检查 ESearch XML')
        count=int(root.findtext('Count','-1'))
        need(0<=count<=10000, name+' 需按出版日等条件拆成互补子检索式后重新收集，未截取前一万条代替全量')
        ids=[i.text for i in root.findall('./IdList/Id')]
        need(len(ids)==len(set(ids))==count and all(re.fullmatch('[1-9][0-9]*',i or '') for i in ids), name+' 命中数与唯一 PMID 不同')
        warnings=[e.text for e in root.findall('WarningList/*')]
        if warnings:
            print(name,'ESearch 警告，需检查检索语义',warnings,file=sys.stderr)
        current=dict(database='pubmed',id=name,term=term,count=count,pmids=ids,files=[],warnings=warnings,translation=root.findtext('QueryTranslation',''))
        result['queries'].append(current)
        for offset in range(0,count,100):
            batch=ids[offset:offset+100]
            raw=send('efetch',dict(fields,id=','.join(batch)))
            filename=base+'_%05d.xml'%offset
            (directory/filename).write_bytes(raw)
            returned=[r['pmid'] for r in xml_rows(ET.fromstring(raw))]
            need(sorted(batch)==sorted(returned), name+' EFetch 回收 PMID 与请求不一致')
            current['files'].append(filename)
    tmp=directory/'incomplete.json'
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    records,summary=prepare(tmp)
    tmp.rename(directory/'plan.json')
    return dict(records=len(records),queries=summary)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--email',required=True)
    a=p.parse_args()
    try:
        print(json.dumps(collect(a.plan,a.out,a.email),ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,KeyError,ET.ParseError) as e:
        sys.exit('本轮未完成，保留已下载部分。请检查错误后使用新目录运行。'+str(e))
