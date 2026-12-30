"""CellWeft • local reference inventory and candidate management."""
from __future__ import annotations
import csv, datetime, hashlib, html, json, re, zipfile, unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET
from collections import Counter
from scan import match, scan

def norm(s):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',s).casefold())

def uid(key):
    return 'CW-'+hashlib.sha256(key.encode('utf8')).hexdigest()[:12].upper()

def cell(value):
    value=str(value if value is not None else '')
    return "'"+value if value.lstrip().startswith(('=','+','-','@')) else value

def export(p,header,rows):
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header.split('|'))
        for row in rows:
            w.writerow([cell(x) for x in row])

def parse(line):
    start=re.match(r'^(?:\[(\d+)\]|(\d+)[.)])\s*(.+)$',line.strip())
    if not start: raise ValueError('未识别的参考文献编号 '+line[:90])
    num=int(start[1] or start[2]); raw=start[3]
    doi=re.search(r'(?:doi\s*:\s*|https?://(?:dx\.)?doi\.org/)(10\.\d{4,9}/\S+)',raw,re.I)
    pmid=re.search(r'\bPMID:?\s*(\d+)',raw,re.I)
    doi=doi[1].rstrip('.,;').lower() if doi else ''
    pmid=pmid[1] if pmid else ''
    base=re.split(r'(?i)(?:doi\s*:|https?://(?:dx\.)?doi\.org/|\bPMID:?\s*\d+|Journal full text)',raw)[0].rstrip('. ')
    m=list(re.finditer(r'\.\s*(?:Published online )?((?:19|20)\d\d)(?=\b|[,;])',base))
    year=m[-1][1] if m else ''
    core=base[:m[-1].start()] if year else base
    auth,sep,body=core.partition('. ')
    title,sep2,journal=re.sub(r'([?!]) ',r'\1. ',body).rpartition('. ')
    if not sep2: title=body or core; journal=''
    first=auth.partition(',')[0].strip() if sep else ''
    first=re.sub(r'\s+[A-Z]{1,5}$','',first)
    key='doi:'+doi if doi else 'pmid:'+pmid if pmid else 'title:'+norm(title)+':'+year+':'+norm(first)
    url='https://doi.org/'+quote(doi,safe='/().:-_') if doi else ('https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/' if pmid else '')
    return dict(corrections=re.findall(r'Correction\s*(10\.\d+/\S+)',raw,re.I),num=num,id=uid(key),key=key,title=title.strip(),doi=doi,pmid=pmid,first=first,year=year,authors=auth,journal=journal,raw=raw,url=url)

NS='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def paragraphs(path):
    with zipfile.ZipFile(path) as z:
        xml=ET.fromstring(z.read('word/document.xml'))
    main=xml.find(NS+'body')
    def text(x):
        return ''.join(t.text if t.tag==NS+'t' and t.text else ' ' if t.tag in (NS+'tab',NS+'br') else '' for t in x.iter()).strip()
    pi=ti=0
    for n in main:
        if n.tag==NS+'p':
            pi+=1
            if text(n): yield f'P{pi}',text(n)
        elif n.tag==NS+'tbl':
            ti+=1
            for i,row in enumerate(n.findall(NS+'tr'),1):
                for j,c in enumerate(row.findall(NS+'tc'),1):
                    s=' '.join(text(p) for p in c.iter(NS+'p'))
                    if s.strip():yield f'T{ti}R{i}C{j}',s

def read_doc(path):
    refs={}; locations=[];bib=False
    for pos,t in paragraphs(path):
        if t.lower() in ('references','参考文献','参考资料','bibliography'):
            bib=True;continue
        if bib:
            r=parse(t)
            if r['num'] in refs:raise ValueError('重复编号 '+str(r['num']))
            refs[r['num']]=r
        else:
            for match_ in re.finditer(r'[\[［]([\d\s,，、–—\-−;；]+)[\]］]',t):
                numbers=[]
                for pair in re.split('[,，、;；]',match_[1]):
                    bounds=re.split(r'[–—\-−]',pair.strip())
                    if not all(i.strip().isdigit() for i in bounds): continue
                    a,b=int(bounds[0]),int(bounds[-1])
                    if a>b or b-a>1500:raise ValueError('异常编号区间 '+match_[0])
                    numbers.extend(range(a,b+1))
                for k in dict.fromkeys(numbers):
                    locations.append((k,pos,match_.start()+1,match_[0],t))
    if not refs or sorted(refs)!=list(range(1,len(refs)+1)): raise ValueError(str(path)+' 缺文末标题或编号不连续，请检查。')
    return refs,locations

class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[];self.skipped=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript'): self.skipped+=1
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript') and self.skipped:self.skipped-=1
    def handle_data(self,data):
        if not self.skipped and len(' '.join(self.parts))<15000:self.parts.append(data.strip())

def other_files(roots):
    result=[]
    seen=set()
    for root in roots:
        if not Path(root).is_dir(): continue
        for p in Path(root).rglob('*'):
            if p.is_symlink() or not p.is_file() or p.resolve() in seen or p.name.startswith('~$'):continue
            if p.suffix.lower() not in ['.docx','.xlsx','.pptx','.html','.htm','.xml']:continue
            is_supp=re.search('supp|补充|supporting|附件材料',p.name,re.I)
            if not (is_supp or re.search('全文|pmc|full.?text',p.name,re.I)):continue
            seen.add(p.resolve());head=''
            try:
                if p.suffix.lower()=='.docx':head=' '.join(t for _,t in paragraphs(p))[:5000]
                elif p.suffix.lower() in ('.html','.htm','.xml'):
                    parser=Reader();parser.feed(p.read_bytes()[:600000].decode('utf8','ignore'));head=' '.join(parser.parts)[:6000]
                elif is_supp:
                    with zipfile.ZipFile(p) as z:
                        name='xl/sharedStrings.xml' if p.suffix.lower()=='.xlsx' else 'ppt/slides/slide1.xml'
                        if name in z.namelist():head=' '.join(ET.fromstring(z.read(name)).itertext())[:3000]
                digest=hashlib.sha256(p.read_bytes()).hexdigest()
            except Exception as e:
                result.append(dict(path=str(p),kind='broken',head='',meta='',pages=0,sha256='',dois=[],error=str(e)));continue
            result.append(dict(path=str(p.resolve()),kind='supp' if is_supp else 'unclear',head=head,meta='',sha256=digest,pages=0,dois=[]))
    return result

def ris(path,rows):
    with path.open('x',encoding='utf8',newline='') as f:
        for r in rows:
            fields=[('TY','JOUR'),('ID',r['id']),('TI',r['title'])]
            for a in r['authors'].split(', '):
                if a.lower().strip('.') in ('et al','et alii'): continue
                a=re.sub(r'^(.+?) ([A-Z]{1,5})$',r'\1, \2',a)
                fields.append(('AU',a))
            fields.extend([('JO',r['journal']),('PY',r['year']),('DO',r['doi']),('UR',r['url']),('AN',r['pmid']),('N1',r['raw'])])
            fields.extend(('KW',x) for x in r['refs'])
            for key,val in fields:
                if val: f.write(key+'  - '+' '.join(val.split())+'\r\n')
            f.write('ER  - \r\n\r\n')

def build(projects,roots,out,cache=None,date=None,history_file=None):
    from dashboard import render
    date=date or datetime.date.today().isoformat()
    if out.exists(): raise FileExistsError('请另选新目录，避免覆盖旧记录 '+str(out))
    meta=Path(history_file) if history_file else Path(__file__).with_name('history.json')
    history=json.loads(meta.read_text(encoding='utf-8-sig')) if history_file or meta.is_file() else {}
    if not isinstance(history,dict) or not all(isinstance(v,dict) for v in history.values()):
        raise ValueError("历史记录应为以稳定编号、去重键或 DOI 为键的 JSON 对象")
    rows={};labels={};logs=[];spots=[];qa=[];versions=[]
    for k,p in projects.items():
        refs,locations=read_doc(p); labels[k]=p.stem
        versions.append([k,p.name,hashlib.sha256(p.read_bytes()).hexdigest(),len(refs),len(locations),date])
        counts=Counter(t[0] for t in locations)
        for n,item in refs.items():
            key=item['key'];tag=f'{k}:{n}'
            if key not in rows:
                rows[key]=dict(item,refs=[],frequency=0)
            r=rows[key]
            if norm(r['title'])!=norm(item['title']) or r['year']!=item['year']:
                qa.append([tag,r['id'],'同标识不同题名或年份，请核对版本',item['raw']])
            r['refs'].append(tag);r['frequency']+=counts[n]
            r['corrections']=list(dict.fromkeys(r['corrections']+item['corrections']))
            logs.append([k,p.name,n,r['id'],key,counts[n],item['raw']])
            if not counts[n]:qa.append([tag,r['id'],'未在文稿文本中找到对应方括号引用，查图中数字及脚注',item['title']])
        for n,pos,offset,cluster,t in locations:
            ref=refs.get(n,{})
            spots.append([k,p.name,pos,offset,cluster,n,ref.get('id','缺引'),t])
            if not ref:qa.append([k+':'+str(n),'缺引','文内序号无对应题录',pos])
    if not rows:raise ValueError('请至少提供一篇有编号参考文献的稿件。')
    if len({r['id'] for r in rows.values()})!=len(rows):raise ValueError('重复ID')
    docs=(scan(roots,cache)+other_files(roots)) if roots else []
    bypath={x['path']:x for x in docs}
    used={}; filemap=[]; queue=[]; corr=[]; review=[]
    for r in rows.values():
        tag=' / '.join(r['refs'])
        h=history.get(r['id'], history.get(r['key'], history.get(r['doi'], {}) if r['doi'] else {}))
        r['history']=h.get('loc','')
        r['link']=h.get('url','')
        r['sup']=h.get('sup','')
        if not r['url']:r['url']=r['link']
        r['pmid']=r['pmid'] or h.get('pm','')
        files=match(r,docs)
        for f in files:
            obj=bypath[f['path']]
            front=obj.get('dois') or []
            if (front and front[0].lower() in [s.lower() for s in r['corrections']]) or re.search(r'(?im)^\s*(?:correction|corrigendum|erratum)\b',obj.get('head','')[:550]):
                f.update(kind='correction',confidence='possible',reason='更正通知，须与主文分别保存')
            if f['path'].lower().endswith(('.html','.htm','.xml')) and f['kind']=='unclear' and '首页完整题名匹配' in f['reason'] and '首页 DOI 匹配' in f['reason']:
                f.update(kind='main',confidence='possible',reason='网页题名与 DOI 命中，请核正文完整性')
            for path in [f['path']]+f.get('aliases',[]):
                used.setdefault(path,[]).append(r['id']+' '+f['kind'])
            filemap.append([r['id'],tag,f['kind'],f['confidence'],f['reason'],f['path'],f.get('sha256',''),' | '.join(f.get('aliases',[]))])
        r['files']=files
        solid=any(f['kind']=='main' and f['confidence']=='strong' for f in files)
        maybe=any(f['kind'] in ('main','unclear') for f in files)
        supp=any(f['kind']=='supp' for f in files)
        r['local']='强匹配' if solid else '待核候选' if maybe else '未匹配'
        r['state']=r['local']
        r['supp']='有候选' if supp else '未匹配'
        r['note']=' · '.join(t for t in [h.get('note',''),('旧记录待复核　'+r['history']) if r['history'] else '',('更正　'+'，'.join(r['corrections'])) if r['corrections'] else '',('原文入口 '+r['link']) if r['link'] else '',('补表入口 '+r['sup']) if r['sup'] else ''] if t)
        if r['corrections']:
            for d in r['corrections']:corr.append([r['id'],tag,r['doi'],d,'https://doi.org/'+d,'核实更正内容并追溯引用位置'])
        if not solid:
            task='核对候选文件首页与正文' if maybe else ('只命中补件，核主文' if supp else '查主文')
            if r['link'] and not maybe:task='已有在线入口，按需归档'
            elif not r['doi'] and not maybe:task='按 PMID 或题名查主文'
            priority=1 if (supp or r['corrections'] or len(r['refs'])>1) else 2 if r['frequency']>=3 else 3
            queue.append([priority,r['id'],tag,task,r['doi'],r['pmid'],r['title'],r['url'],r['link'],r['history']])
        review.append([r['id'],tag,r['local'],r['supp'],r['doi'],r['title'],r['url'],'','','','','','','',''])
    rows=list(rows.values())
    queue.sort(key=lambda x:(x[0],x[2]))
    stats=dict(scanned=sum(a['path'].lower().endswith('.pdf') for a in docs),
               unique_files=len(set(a['sha256'] for a in docs if a['sha256'] and a['path'].lower().endswith('.pdf'))))
    data=dict(projects=labels,date=date,stats=stats,rows=rows)
    out.mkdir(parents=True,exist_ok=False)
    render(data,out/'CellWeft_Catalog.html')
    (out/'catalog.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
    export(out/'01_总库.csv','稳定编号|稿件与引文号|本地正文|补件|题名|第一作者|年|期刊|DOI|PMID|文内命中数|入口|全文入口|补件入口|更正标识|历史线索与备注',
        [[r['id'],' / '.join(r['refs']),r['local'],r['supp'],r['title'],r['first'],r['year'],r['journal'],r['doi'],r['pmid'],r['frequency'],r['url'],r['link'],r['sup'],' '.join(r['corrections']),r['note']] for r in rows])
    export(out/'02_稿件编号.csv','项目|文件|编号|稳定编号|去重键|文内命中|原题录',logs)
    export(out/'03_文内定位.csv','项目|版本|段落或表格格号|段内起始字符|原引用簇|引文号|稳定编号|段落原文供拆分，不能视为整段均由该引文支持',spots)
    export(out/'04_候选文件.csv','稳定编号|项目|文件类型|匹配|依据|本机路径|SHA256|相同内容的其他路径',filemap)
    export(out/'05_文件盘点.csv','本机路径|类别初判|页数|SHA256|关联候选|解析异常',
        [[a['path'],a['kind'],a.get('pages',''),a['sha256'],' / '.join(used.get(a['path'],[])),a.get('error','')] for a in docs])
    export(out/'06_待查队列.csv','优先级|稳定编号|项目|先做什么|DOI|PMID|题名|入口|已有公开链接|旧记录仅供追查',queue)
    export(out/'07_更正.csv','稳定编号|项目|原文DOI|更正DOI|更正入口|下一步',corr)
    export(out/'08_收文登记.csv','稳定编号|项目|初筛正文|初筛补件|DOI|题名|入口|正文核验|补件核验|全文版本|申请或到件日期|原文路径或链接|补件路径或链接|已阅范围|下一步',review)
    export(out/'09_版本.csv','项目|文件|SHA256|文末题录|文内展开命中|日期',versions)
    export(out/'10_编号异常.csv','项目与编号|稳定编号|问题|定位',qa)
    ris(out/'CellWeft.ris',rows)
    for p in labels:
        rr=sorted([r for r in rows if any(x.startswith(p+':') for x in r['refs'])],key=lambda r:min(int(x.split(':')[1]) for x in r['refs'] if x.startswith(p+':')))
        ris(out/(p+'.ris'),rr)
    counts=Counter(r['local'] for r in rows)
    summary=dict(versions=versions,refs=len(logs),unique=len(rows),links=len(spots),cross=sum(len(set(x.split(':')[0] for x in r['refs']))>1 for r in rows),doi=sum(bool(r['doi']) for r in rows),pmid_only=sum(not r['doi'] and bool(r['pmid']) for r in rows),history=sum(bool(r['history']) for r in rows),matched=counts,supp=sum(r['supp']=='有候选' for r in rows),corrections=len(corr),queue=len(queue),alerts=len(qa),files=stats,other=len(docs)-stats['scanned'])
    (out/'counts.json').write_text(json.dumps(summary,ensure_ascii=False,indent=1),encoding='utf8')
    return summary
