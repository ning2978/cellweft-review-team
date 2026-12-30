"""本地综述文献工具。离线建库与联网补文分开执行。"""
import argparse, csv, json, datetime, re, sys
from pathlib import Path
from catalog import build

def selected(r,targets):
    return not targets or bool(set(targets)&set([r['id'],r['doi'],*r['refs']]))

def acquire(a):
    from fetch import fetch
    data=json.loads(a.catalog.read_text(encoding='utf-8-sig'))
    selected_rows=[r for r in data['rows'] if selected(r,a.only)]
    if not selected_rows:raise ValueError("没有匹配该编号或 DOI 的记录")
    a.out.mkdir(parents=True,exist_ok=True)
    journal=a.out/'downloads.jsonl'
    done=set()
    if journal.exists():
        for t in journal.read_text(encoding='utf-8').splitlines():
            if not t.strip():continue
            row=json.loads(t)
            if row['status']=='candidate' and Path(row['path']).is_file():done.add((row['id'],row['kind']))
    actions=[]
    for r in sorted(selected_rows,key=lambda r:(not r['link'],not r['corrections'],len(r['refs'])==1,-r['frequency'])):
        if not r['doi']:continue
        for kind in (['main','supp'] if a.supp else ['main']):
            if kind=='main' and r['local']!='未匹配': continue
            if kind=='supp' and (r['supp']=='有候选' or not r.get('sup')):continue
            if (r['id'],kind) in done:continue
            url=r.get('sup' if kind=='supp' else 'link','').split('#')[0] or None
            if url and not url.lower().startswith('https://'):raise ValueError('仅允许公开 HTTPS 入口')
            actions.append((r,kind,url))
    if not actions:print('没有待自动获取的 DOI。待核候选、无 DOI 或无补件链接的条目请查队列。')
    count=0;fails=0
    for r,kind,url in actions[:a.limit]:
        print(' / '.join(r['refs']),kind,r['doi'],url or 'Europe PMC / OpenAlex',flush=True)
        if not a.run:continue
        result=fetch(r['doi'],a.out,url,kind)
        log=dict(result,id=r['id'],kind=kind,doi=r['doi'],date=datetime.datetime.now().astimezone().isoformat(timespec='seconds'))
        with journal.open('a',encoding='utf8') as f:f.write(json.dumps(log,ensure_ascii=False)+'\n')
        print(log['status'],log['note'])
        if log['status']=='candidate':count+=1
        fails=fails+1 if log['status']=='failed' else 0
        if fails>=3:print('连续三次访问失败，已保留记录并停止本批。');break
    if a.run:print('新增或复用候选',count,'。需核对身份和完整性，随后重新建库。')
    else:print('只预览，未联网。加 --run 才实际查找和下载。')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='action',required=True)
    b=sub.add_parser('index',help='只读解析有编号的 DOCX 和文献目录')
    b.add_argument('--doc',action='append',required=True,help='项目代号=文稿路径')
    b.add_argument('--root',type=Path,action='append',default=[])
    b.add_argument('--history',type=Path,help='本项目私有的既有记录 JSON')
    b.add_argument('--cache',type=Path,help='可选，本机专用首页缓存 .json')
    b.add_argument('--out',type=Path,required=True,help='新的结果目录')
    a=sub.add_parser('get',help='按清单查公开 PDF，默认只预览')
    a.add_argument('catalog',type=Path);a.add_argument('--out',type=Path,required=True)
    a.add_argument('--only',action='append',default=[],help='可重复指定 Demo:1、稳定编号或小写 DOI')
    a.add_argument('--supp',action='store_true',help='同时尝试已知的开放补件链接')
    a.add_argument('--limit',type=int,default=5);a.add_argument('--run',action='store_true')
    args=ap.parse_args()
    if args.action=='index':
        projects={}
        for term in args.doc:
            code,eq,f=term.partition('=')
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,30}',code) or not eq or code.lower() in [s.lower() for s in projects] or code.lower() in {'cellweft','aux','con','nul','prn'} or re.fullmatch(r'(com|lpt)[1-9]',code,re.I):
                raise ValueError('请使用不同的英文项目代号')
            projects[code]=Path(f)
        print(json.dumps(build(projects,args.root,args.out,args.cache,history_file=args.history),ensure_ascii=False,indent=1))
    else:
        if args.limit<1:raise ValueError('批量上限须为正整数')
        acquire(args)

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('操作未完成',str(exc),file=sys.stderr)
        raise SystemExit(2)
