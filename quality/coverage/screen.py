"""Offline, auditable record screening. Schema and counting rules in README.md."""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

BIB = 'record_id pmid doi title abstract queries'.split()
EVAL = 'decision reason kind study_id fulltext audit locator directions measured acted improved claim_ids'.split()
FIELDS = BIB + EVAL


def need(ok, message):
    if not ok:
        raise ValueError(message)


def tags(s):
    return {t.strip() for t in s.split('|') if t.strip()}


def text_of(e):
    return ' '.join(''.join(e.itertext()).split()) if e is not None else ''


def xml_rows(root):
    need(root.tag == 'PubmedArticleSet' and root.find('.//ERROR') is None, '不是 PubMed 题录 XML 或含错误')
    for art in root:
        citation = art.find('MedlineCitation')
        if citation is None:
            citation = art.find('BookDocument')
        need(citation is not None, '存在无法判读的 PubMed 题录')
        pmid = citation.findtext('PMID', '')
        doi = art.findtext('PubmedData/ArticleIdList/ArticleId[@IdType="doi"]', '')
        doi = doi or citation.findtext('Article/ELocationID[@EIdType="doi"]', '') or citation.findtext('ArticleIdList/ArticleId[@IdType="doi"]', '')
        title = text_of(citation.find('.//ArticleTitle')) or text_of(citation.find('.//BookTitle'))
        abstract = ' '.join(text_of(e) for e in citation.findall('.//Abstract/AbstractText'))
        yield dict(pmid=pmid, doi=doi, title=title, abstract=abstract)


def read_rows(path):
    suffix = path.suffix.lower()
    if suffix == '.xml':
        yield from xml_rows(ET.parse(str(path)).getroot())
        return
    need(suffix in ('.csv', '.tsv'), '仅支持 .xml、.csv、.tsv')
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t' if suffix == '.tsv' else ',')
        keys = [k.strip().lower() for k in (reader.fieldnames or [])]
        need(len(keys) == len(set(keys)) and ('pmid' in keys or 'doi' in keys), '表头重复或缺 PMID/DOI')
        for item in reader:
            need(None not in item and None not in item.values(), 'CSV/TSV 列数异常')
            yield {k.strip().lower():v.strip() for k,v in item.items()}


def load_plan(path):
    p = json.loads(path.read_text(encoding='utf-8-sig'))
    qs = p['queries']
    need(isinstance(qs, list) and qs, '检索式为空')
    seen = set()
    for q in qs:
        name = q['id']
        need(isinstance(name, str) and re.fullmatch('[A-Za-z0-9_][A-Za-z0-9_-]*', name) and name not in seen, '检索 ID 无效或重复')
        seen.add(name)
    return p


def prepare(plan):
    raw = {}
    by_doi, by_pmid = {}, {}
    summary = {}
    for q in load_plan(plan)['queries']:
        name = q['id']
        count = q.get('count')
        files = q['files']
        need(type(count) is int and count >= 0 and isinstance(files,list), name+' 命中数或文件清单错误')
        raw[name] = []
        for filename in files:
            path = (plan.parent / filename).resolve()
            need(plan.parent.resolve() in path.parents, '输入文件须在清单目录内')
            for row in read_rows(path):
                p = row.get('pmid','').strip()
                d = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', row.get('doi','').strip().lower())
                need(p or d, name+' 缺少 PMID 与 DOI')
                need(not p or re.fullmatch('[1-9][0-9]*', p), name+' PMID 格式错误')
                need(not d or re.fullmatch(r'10\.[0-9]{4,9}/\S+', d), name+' DOI 格式错误')
                if p and d:
                    need(by_doi.setdefault(d,p)==p and by_pmid.setdefault(p,d)==d, 'PMID 与 DOI 冲突，请核对刊版或勘误')
                row.update(pmid=p,doi=d)
                raw[name].append(row)
        summary[name] = {'expected':count, 'rows':len(raw[name]), 'pmids':len({r['pmid'] for r in raw[name] if r['pmid']})}
        if 'pmids' in q:
            ids = q['pmids']
            need(isinstance(ids,list) and len(ids)==count==len(set(ids)) and {r['pmid'] for r in raw[name]}==set(ids), name+' 回收 PMID 集合不符')
        if q.get('database')=='pubmed':
            need(summary[name]['pmids']==count, name+' PubMed 命中数与唯一 PMID 不同')
    records = {}
    memberships = defaultdict(list)
    for name, rows in raw.items():
        keys = set()
        for row in rows:
            p = row['pmid'] or by_doi.get(row['doi'],'')
            d = row['doi'] or by_pmid.get(p,'')
            key = 'PMID:'+p if p else 'DOI:'+d
            keys.add(key)
            r = records.setdefault(key,dict(record_id=key,pmid=p,doi=d,title='',abstract=''))
            for col in ('title','abstract'):
                v = ' '.join(row.get(col,'').split())
                if v[:1] in ('=', '+', '-', '@'):
                    v = "'"+v
                if len(v)>len(r[col]):
                    r[col] = v
            if name not in memberships[key]:
                memberships[key].append(name)
        a = summary[name]
        a.update(unique=len(keys),duplicates=len(rows)-len(keys))
        need(a['expected']==a['unique']==a['rows'], name+' 命中、回收或去重数异常 '+json.dumps(a))
    for key,r in records.items():
        r['queries'] = '|'.join(memberships[key])
    return records, summary


def write_csv(out, records):
    need(out.suffix.lower() in ('.csv','.tsv'), '待筛表应为 CSV 或 TSV')
    with out.open('x',newline='',encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter='\t' if out.suffix.lower()=='.tsv' else ',')
        w.writeheader()
        for item in records.values():
            w.writerow(dict(item,decision='pending'))


def report(rows,plan):
    records,s = prepare(plan)
    checked = {}
    for r in rows:
        key = r['record_id']
        need(key in records and key not in checked and set(FIELDS)<=r.keys(),key+' 格式异常或重复/额外题录')
        need(all(r[f]==records[key][f] for f in BIB), key+' 来源已改变，请重新核对版本')
        for f,allowed in [('decision','pending include exclude'),('kind','primary other'),('fulltext','yes no'),('audit','verified pending failed')]:
            need(not r[f] or r[f] in allowed.split(),key+' '+f+' 取值无效')
        inc = r['decision']=='include'
        need(r['decision']!='exclude' or r['reason'],key+' 缺排除理由')
        need(not inc or (r['kind'] and tags(r['directions'])),key+' 请标注类型及方向')
        ok = r['audit']=='verified'
        need(not ok or (inc and r['fulltext']=='yes' and r['locator'] and tags(r['claim_ids'])),key+' 用途核准须有全文、位置和判断编号')
        for f in ('measured','acted','improved'):
            dirs = tags(r[f])
            need(not dirs or (ok and r['kind']=='primary' and dirs<=tags(r['directions'])),key+' 证据方向或核准信息不全')
        checked[key] = r
    need(set(checked)==set(records),'漏行，不能将缺失行视为已筛选')
    items = list(checked.values())
    included = [r for r in items if r['decision']=='include']
    orig = [r for r in included if r['kind']=='primary']
    excluded = sum(r['decision']=='exclude' for r in items)
    pending = len(items)-len(included)-excluded

    def groups(part):
        return dict(reports=len(part),known_studies=len({r['study_id'] for r in part if r['study_id']}),
                    unlinked_reports=sum(not r['study_id'] for r in part))

    def aggregate(part):
        z = groups(part)
        z.update(fulltext_available=sum(r['fulltext']=='yes' for r in part),
                 registered_uses_verified=groups([r for r in part if r['audit']=='verified']))
        return z

    directions = {}
    for d in sorted(set().union(*(tags(r['directions']) for r in included))):
        part = [r for r in orig if d in tags(r['directions'])]
        directions[d] = aggregate(part)
        for f in ('measured','acted','improved'):
            directions[d][f] = groups([r for r in part if d in tags(r[f])])
    return dict(queries=s,records=len(items),pending=pending,excluded=excluded,included=len(included),
                primary=aggregate(orig),directions=directions,screening_complete=(pending==0),
                note='只统计已登记记录。方向与证据维度不可加总。空白不代表阴性，未分组报告不计入独立研究数，筛选完成不等于全文核准。')


if __name__=='__main__':
    a = argparse.ArgumentParser(description=__doc__)
    cmds = a.add_subparsers(dest='cmd',required=True)
    p = cmds.add_parser('prepare')
    p.add_argument('plan',type=Path)
    p.add_argument('--out',required=True,type=Path)
    p = cmds.add_parser('report')
    p.add_argument('table',type=Path)
    p.add_argument('--plan',required=True,type=Path)
    args = a.parse_args()
    try:
        if args.cmd=='prepare':
            records, summary = prepare(args.plan)
            write_csv(args.out,records)
            result = dict(records=len(records),queries=summary)
        else:
            result = report(read_rows(args.table),args.plan)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,OSError,csv.Error,ET.ParseError,KeyError,TypeError) as err:
        sys.exit('核查未通过：'+str(err))
