"""Check the links between evidence, claims, manuscript and figures. Offline, standard library."""
import argparse, csv, hashlib, json, re, sys, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

def ensure(test, message):
    if not test:
        raise ValueError(message)

def distinct(pairs):
    d = {}
    for k,v in pairs:
        ensure(k not in d,'JSON 字段重复 '+k)
        d[k]=v
    return d

def load(file):
    return json.loads(Path(file).read_text(encoding='utf-8-sig'),object_pairs_hook=distinct)

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def required(o,*keys):
    ensure(isinstance(o,dict),'应为对象')
    for k in keys:
        ensure(isinstance(o.get(k),str) and o[k].strip(),'缺少文本字段 '+k)

def indexed(rows,key):
    ensure(isinstance(rows,list) and rows,'需要非空列表 '+key)
    result={}
    for r in rows:
        required(r,key)
        v=r[key]
        ensure(v not in result and re.fullmatch('[A-Za-z0-9_.-]+',v),'重复或无效编号 '+v)
        result[v]=r
    return result

def resource(root,a):
    required(a,'kind','file','location')
    ensure(a['kind'] in ('text','table','legend','source','export','abstract','ga','data','evidence','supplement'),'未知文件角色')
    p=(root/a['file']).resolve()
    ensure(root in p.parents and p.is_file(),'请核对项目内文件 '+a['file'])
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*512),b''):
            h.update(block)
    tag=p.suffix.lower()
    ids=set()
    txt=None
    if tag=='.svg':
        svg=ET.parse(p).getroot()
        for e in svg.iter():
            if 'id' in e.attrib:
                ident=e.attrib['id']
                ensure(ident not in ids,'SVG 重复 ID '+ident)
                ids.add(ident)
        txt=''.join(svg.itertext())
    elif tag in ('.md','.txt','.csv','.tsv','.json'):
        txt=p.read_text(encoding='utf-8-sig')
    elif tag=='.docx':
        with zipfile.ZipFile(p) as z:
            doc=ET.fromstring(z.read('word/document.xml'))
            txt=''.join(n.text or '' for n in doc.iter() if n.tag.endswith('}t'))
    if 'anchor' in a:
        required(a,'anchor')
        ensure(txt is not None and a['anchor'] in txt,'找不到原句或格式不支持 '+a['id'])
    return h.hexdigest(),ids

def inspect(path):
    data=load(path)
    root=Path(path).resolve().parent
    required(data,'project','version','scope')
    ev=indexed(data['evidence'],'id')
    docs=indexed(data['files'],'id')
    claims=indexed(data['claims'],'claim_id')
    sig={}; elements={}; todo=[]
    for i,e in ev.items():
        required(e,'citation','locator','status','finding')
        ensure(e['status'] in ('primary_checked','audit_only','abstract','pending','design'),'无效证据状态 '+i)
        if e.get('file_id'):
            ensure(e['file_id'] in docs and docs[e['file_id']]['kind'] in ('data','evidence'),'证据文件错配 '+i)
    for i,a in docs.items():
        sig[i],elements[i]=resource(root,a)
    rows={}
    for cid,r in claims.items():
        required(r,'claim','type','comparison','fixed','endpoint','cannot_infer','reopen_if','check_question')
        ensure(r['type'] in ('observed','synthesis','design','hypothesis','audit'),'无效判断类型 '+cid)
        for label,target in (('sources',ev),('links',docs)):
            keys=r.get(label)
            ensure(isinstance(keys,list) and keys and len(set(keys))==len(keys) and set(keys)<=target.keys(),cid+' 引用重复、缺失或编号不存在 '+label)
        sources=[ev[i] for i in r['sources']]
        if r['type']=='observed':
            ensure(any(s['status']=='primary_checked' for s in sources),cid+' 不能将未核原文、推断或设计当实测结果')
        deps=set(r['links']) | {s['file_id'] for s in sources if s.get('file_id')}
        kinds={docs[k]['kind'] for k in deps}
        ensure(kinds & {'text','table','abstract','ga','legend'},cid+' 缺正文或相关文字位置')
        issues=[]
        if any(s['status'] in ('pending','abstract','audit_only') for s in sources):
            issues.append('仅按已核范围表述，核原始资料后再扩大判断')
        figures=r.get('panels',[])
        ensure(isinstance(figures,list),'panels 应为数组')
        if kinds & {'source','export','ga'}:
            ensure(figures,cid+' 图件没有面板记录')
        for panel in figures:
            required(panel,'source','element','meaning','encoding','evidence_class','export','legend',
                     'tool','rights','review','risk','kind','production')
            ensure(panel['kind'] in ('schematic','data','ga','original'),'图种未知')
            ensure(panel['evidence_class'] in ('observed','design','hypothesis','audit','synthesis'),'图示依据不明')
            if panel['evidence_class']=='observed':
                ensure(r['type']=='observed',cid+' 图中实测超出正文判断范围')
            for k,roles in (('source',('source',)),('export',('export','ga')),('legend',('legend',))):
                ensure(panel[k] in r['links'] and docs[panel[k]]['kind'] in roles,cid+' 面板缺少同版关联 '+k)
            src=panel['source']
            if docs[src]['file'].lower().endswith('.svg'):
                ensure(panel['element'] in elements[src],cid+' SVG 无对应元素 '+panel['element'])
            ensure(panel['review'] in ('unchecked','misread','clear'),'读图状态错误')
            if panel['review']!='unchecked':
                required(panel,'reader','first_read')
                ensure(panel.get('blind') is True and panel.get('read_hash')==sig[panel['export']],cid+' 盲读未隔离或旧图回执，请重测')
            if panel['review']!='clear':
                issues.append(panel['element']+' 待独立读图或复测')
            alignment=panel.get('consistency','unchecked')
            ensure(alignment in ('matched','mismatch','unchecked'),'图文核对状态错误')
            if alignment!='unchecked':required(panel,'reviewer','consistency_note')
            if alignment=='mismatch':issues.append(panel['element']+' 图文冲突，核实正文、图注和面板后复审')
            if alignment=='unchecked':issues.append(panel['element']+' 待核图文一致性')
            ensure(panel['production'] in ('internal','pending','checked'),'图件状态未知')
            if panel['production']=='checked':
                required(panel,'policy_checked','author_check','export_check')
            else:issues.append(panel['element']+' 仅供内部或待核，未作投稿判断')
        files={k:{'path':docs[k]['file'],'at':docs[k]['location'],'hash':sig[k],'meta':digest(docs[k])} for k in sorted(deps)}
        rows[cid]={'claim':r['claim'],'type':r['type'],'files':files,'issues':issues,'sources':r['sources'],
                   'source_locations':[{k:s[k] for k in ('id','citation','locator','status')} for s in sources],
                   'panels':[{k:p[k] for k in ('element','meaning','risk','source','export','legend')} for p in figures],
                   'check_question':r['check_question'],'cannot_infer':r['cannot_infer'],
                   'basis':digest(sources),'content':digest(r),'reopen_if':r['reopen_if']}
        todo.extend({'claim_id':cid,'task':m} for m in issues)
    return {'schema':1,'project':data['project'],'version':data['version'],'scope':data['scope'],'claims':rows,
            'pending':todo,'submission':'未判断，需实际证据及作者终审'}

def diff(old,new):
    ensure(old['schema']==new['schema'] and old['project']==new['project'],'快照版本或项目不同')
    affected={}
    for k in sorted(set(old['claims'])|set(new['claims'])):
        a=old['claims'].get(k); b=new['claims'].get(k)
        if a==b:continue
        why=[]
        if not a or not b:why=['新增判断' if b else '删除判断，清查遗留引文与图注']
        else:
            if a['basis']!=b['basis']:why.append('来源或核验状态变化')
            if a['content']!=b['content']:why.append('判断、关联或面板记录变化')
            for f in sorted(set(a['files'])|set(b['files'])):
                if a['files'].get(f)!=b['files'].get(f):why.append('文件或定位变化 '+f)
        positions=[x for x in (a,b) if x]
        def describe(x):
            return {s:x[s] for s in ('panels','source_locations','check_question','cannot_infer','reopen_if')}
        affected[k]={'reasons':why or ['记录状态变化'],
                     'check':sorted(set(v['path']+' · '+v['at'] for x in positions for v in x['files'].values())),
                     'review':describe(b or a)}
        if a and b and describe(a)!=describe(b):affected[k]['previous']=describe(a)
    return {'old':old['version'],'new':new['version'],'scope_changed':old['scope']!=new['scope'],
            'affected':affected,'note':'文件级变化保守列出所有关联判断。逐项确认语义后决定局部复审范围。'}

def export(path,out):
    checked=inspect(path)
    data=load(path)
    docs={f['id']:f for f in data['files']}
    ev={e['id']:e for e in data['evidence']}
    with Path(out).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('项目 版本 编号 核心判断 性质 来源与位置 对照 固定项 终点 不能推断 文件与定位 面板及含义 风险 盲读首述 复核问题 重开条件 待办'.split())
        for r in data['claims']:
            k=r['claim_id']
            v=[data['project'],data['version'],k,r['claim'],r['type'],
               ' | '.join(ev[i]['citation']+' '+ev[i]['locator']+' ['+ev[i]['status']+']' for i in r['sources']),
               r['comparison'],r['fixed'],r['endpoint'],r['cannot_infer'],
               ' | '.join(docs[i]['file']+' '+docs[i]['location'] for i in r['links'])]
            panels=r.get('panels',[])
            v.extend([' | '.join(p['element']+' '+p['meaning'] for p in panels),
                      ' | '.join(p['risk'] for p in panels),' | '.join(p.get('first_read','未读') for p in panels),
                      r['check_question'],r['reopen_if'],' | '.join(checked['claims'][k]['issues'])])
            w.writerow(["'"+s if s.lstrip().startswith(('=','+','-','@')) else s for s in v])

def main():
    ap=argparse.ArgumentParser(description='检查主张、证据及图文关联。不会改动原稿。')
    ap.add_argument('action',choices=['check','freeze','diff','export','where'])
    ap.add_argument('ledger',type=Path)
    ap.add_argument('other',nargs='?',help='freeze/export 的新文件，diff 的旧快照或 where 的判断编号')
    a=ap.parse_args()
    try:
        if a.action!='check':ensure(a.other,'此命令缺少第二个参数')
        report=inspect(a.ledger)
        if a.action=='export':
            export(a.ledger,a.other);print('已导出',a.other);return
        if a.action=='diff':report=diff(load(a.other),report)
        if a.action=='where':report=report['claims'][a.other]
        if a.action=='freeze':
            with open(a.other,'x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
            print('已保存新快照',a.other);return
        if a.action=='check':
            report['claims']=list(report['claims'])
            report['structure']='关联结构可解析，科学结论须另核'
        print(json.dumps(report,ensure_ascii=False,indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError, zipfile.BadZipFile) as err:
        ap.error(str(err))
if __name__=='__main__':main()

