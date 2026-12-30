"""Render an offline reference catalogue. No external assets or network requests."""
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import quote, urlsplit


def _text(s):
    return str(s if s is not None else "").strip()


def _esc(s):
    return escape(_text(s), quote=True)


def _url(s):
    s = _text(s)
    if re.search(r'[\x00-\x20\\<>"]', s):
        return ""
    try:
        u = urlsplit(s)
        if u.scheme.lower() in ("https", "http") and u.hostname and not u.username and not u.password:
            return s
    except ValueError:
        pass
    return ""


def _link(url, label):
    return (f'<a href="{_esc(url)}" target="_blank" rel="noopener noreferrer">{_esc(label)} ↗</a>'
            if url else "")


def _entry(row, projects):
    key, title, first, year, doi, state, note = (
        _text(row.get(k)) for k in ("id", "title", "first", "year", "doi", "state", "note"))
    refs = [_text(x) for x in row.get("refs", [])]
    files = row.get("files") or []
    parts = [s.partition(":") for s in refs]
    captions = [f'{p} [{num}]' if num else p for p, _, num in parts]
    badges = "".join(f'<span title="{_esc(projects.get(p,p))}">{_esc(cap)}</span>'
                     for (p, _, _), cap in zip(parts, captions))
    family = {"强匹配":"match", "未匹配":"absent", "待核候选":"candidate",
              "在线已核":"verified", "已核原文":"verified"}.get(state, "absent")
    url = _url(row.get("url"))
    doi_url = "https://doi.org/" + quote(doi, safe="/:().-") if re.match(r"^10\.\d{4,9}/\S+$", doi) else ""
    links = _link(doi_url, doi) or _esc(doi)
    if url and url.rstrip("/").lower() != doi_url.rstrip("/").lower():
        links += " " + _link(url, "在线入口")
    detail = []
    filenames = []
    for f in files:
        kind = {"main":"正文候选", "supp":"补件", "unclear":"类型待核", "broken":"文件异常","correction":"更正通知"}.get(f.get("kind"), "其他")
        path = _text(f.get("path"))
        reason = _text(f.get("reason"))
        filenames.append(" · ".join(filter(None, (kind, path, reason))))
        detail.append(f'<div class="file"><b>{kind}</b> {_esc(reason)}'
                      f'<div><code>{_esc(path)}</code><button class="copy" type="button" hidden>复制路径</button></div></div>')
    if not detail:
        detail.append('<div>本条未列出本地文件。可按题名或 DOI 追查全文与补件。</div>')
    byline = " · ".join(_esc(t) for t in (first, year) if t)
    if note:
        detail.insert(0, '<div class="note">'+_esc(note)+'</div>')
    meta = [key, title, first, year, doi, " | ".join(refs), state, " | ".join(filenames), note, url or doi_url]
    packed = _esc(json.dumps([refs, state, meta], ensure_ascii=False, separators=(",",":")))
    return f'''<article data-item="{packed}">
  <div class="loc"><small>{_esc(key)}</small>{badges}</div>
  <div class="text"><h3>{_esc(title) or "题名待核对"}</h3><div class="by">{byline} {links}</div></div>
  <div class="level"><span class="{family}">{_esc(state)}</span></div>
  <details><summary>文件 {len(files)} · 说明</summary><div class="evidence">{''.join(detail)}</div></details>
</article>'''


def render(data, dest):
    """Create a self-contained UTF-8 HTML file and return its path."""
    projects = data.get("projects") or {}
    rows = list(data.get("rows", []))
    stats = data.get("stats") or {}
    counts = Counter(_text(x.get("state")) for x in rows)
    states = list(dict.fromkeys(["已核原文", "在线已核", "强匹配", "待核候选", "未匹配"] + list(counts)))
    refs = sum(len(r.get("refs", [])) for r in rows)
    pc = Counter(p for r in rows for p in {_text(v).partition(":")[0] for v in r.get("refs", [])})
    options = "".join(f'<option value="{_esc(k)}">{_esc(v)}（{pc[k]}）</option>' for k,v in projects.items())
    tabs = "".join(f'<button type="button" data-state="{_esc(s)}" aria-pressed="false">{_esc(s)} <b>{counts[s]}</b></button>'
                   for s in states if counts[s])
    info = f'{len(rows)} 篇去重文献 · {refs} 条引文记录'
    if "scanned" in stats and "unique_files" in stats:
        info += f'　 /　扫描 {_esc(stats["scanned"])} 份文件，去重后 {_esc(stats["unique_files"])} 份'
    body = "\n".join(_entry(r,projects) for r in rows)
    page = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>CellWeft · 综述文献目录</title><style>{_CSS}</style></head>
<body><main>
<header><div class="line"><strong>CellWeft <i>/</i> Review Team</strong><span>离线目录　{_esc(data.get("date"))}</span></div>
<h1>综述文献目录</h1><div class="totals">{info}</div></header>
<aside><b>如何读这份目录</b>　强匹配只说明本地候选文件与题录高度吻合，未匹配仅指本次扫描未找到对应文件。已核范围以各条说明为准。文件路径指向扫描时的位置。</aside>
<section id="controls" hidden>
 <div class="tools">
 <select id="project" aria-label="选择稿件"><option value="">全部稿件</option>{options}</select>
 <input id="query" type="search" aria-label="检索题名、作者、DOI 或引文号" placeholder="题名、作者、DOI、引文号 [21] 或 Demo:1">
 <button id="clear" type="button">重置</button><button id="save" type="button">导出当前列表 CSV</button></div>
 <div id="tabs" aria-label="按状态筛选"><button type="button" data-state="" aria-pressed="true">全部 <b>{len(rows)}</b></button>{tabs}</div>
</section>
<noscript><p>当前为静态预览。用浏览器打开此 HTML 并允许脚本后，可搜索、筛选和导出。</p></noscript>
<div class="count"><span aria-live="polite" id="count">共 {len(rows)} 篇</span><span id="order">按目录顺序</span></div>
<div id="items">{body}</div>
<p id="empty" hidden>没有匹配的记录。请清空关键词或更换稿件。</p>
<footer>CellWeft　/　仅保存目录与原路径。分享前请检查本地路径及内部备注。</footer>
</main><script>{_JS}</script></body></html>'''
    dest = Path(dest)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(page,encoding="utf-8")
    return dest


_CSS = """
*{box-sizing:border-box}
:root{--ink:#142e34;--pine:#11574f;--rule:#d9e1de;--muted:#53666c}
[hidden]{display:none!important}
body{margin:0;color:var(--ink);background:#f6f8f6;font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif}
main{max-width:1190px;width:94%;margin:0 auto;padding-bottom:36px}
header{border-top:5px solid var(--pine);padding:19px 0}
.line,.count{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.line{color:var(--muted);font-size:13px}
.line strong{font-size:15px;letter-spacing:.025em;color:var(--pine)}i{margin:0 5px;color:#b7753d}
h1{font-size:clamp(27px,3.4vw,38px);font-weight:650;margin:15px 0 3px;line-height:1.35}
.totals{color:#425a5e;font-size:14px}
aside{border-left:3px solid #a76b2d;background:#f4efe5;padding:11px 14px;font-size:13px;color:#514737}
section{margin:20px 0 10px}
.tools{display:grid;grid-template-columns:minmax(210px,1.1fr) minmax(275px,2fr) auto auto;gap:9px}
button,input,select{font:inherit;font-size:14px;line-height:1.5;min-width:0;color:inherit;border:1px solid #c9d5d2;border-radius:6px;background:white;padding:9px 12px}
button,summary,select{cursor:pointer}button:hover,select:hover{border-color:var(--pine)}
:focus-visible{outline:3px solid #3f958a;outline-offset:2px}
#save{background:var(--pine);color:#fff;border-color:var(--pine);font-weight:600}button:disabled{opacity:.55}
#tabs{display:flex;gap:6px;flex-wrap:wrap;margin-top:14px}
#tabs button{background:transparent;border:1px solid transparent;color:var(--muted);padding:5px 10px}
#tabs button:hover{border-color:var(--rule)}
#tabs button[aria-pressed=true]{color:var(--pine);background:#dcece6;font-weight:600}
#tabs b{font-variant-numeric:tabular-nums;margin-left:4px}
.count,footer{font-size:13px;color:var(--muted);padding:9px 0}
#items{border-top:2px solid var(--pine)}
article{display:grid;grid-template-columns:100px minmax(0,1fr) 104px 130px;align-items:start;gap:6px 16px;background:white;padding:17px 18px;border-bottom:1px solid var(--rule)}
article:hover{background:#fcfefd}.loc{display:flex;flex-wrap:wrap;gap:3px 7px;color:var(--pine);font-size:13px}
small{display:block;width:100%;font-family:Consolas,monospace;color:var(--muted);font-size:12px}
h3{font-size:15.5px;line-height:1.45;margin:0;font-weight:600}
.text,.evidence,.loc{overflow-wrap:anywhere}
.by{font-size:13px;color:var(--muted);margin-top:4px}
a{color:#096661;text-underline-offset:3px;text-decoration-color:#9bc3ba;margin-left:6px}a:hover{text-decoration-color:currentColor}
.level span{display:inline-block;font-size:13px;padding:3px 9px;border-radius:5px;white-space:nowrap;font-weight:550}
.match{color:#215d82;background:#e4f0f9}.verified{background:#daf0df;color:#155936}
.candidate{color:#864b0c;background:#fff0d6}.absent{color:#505c64;background:#edf0f2}
details{font-size:13px;grid-column:4;min-width:0}summary{color:var(--pine);padding:3px 0}
details[open]{grid-column:2/-1}.evidence{padding:10px 13px;background:#f3f7f6;color:#385255;border-left:2px solid #7ca19b;margin:7px 0 0}
.file+.file,.note+.file{border-top:1px solid var(--rule);margin-top:7px;padding-top:8px}
.file div{display:flex;align-items:center;gap:12px;justify-content:space-between}
code{font:12px/1.5 Consolas,monospace;user-select:all;overflow-wrap:anywhere;padding:5px 0;white-space:pre-wrap}
.copy{font-size:12px;padding:3px 8px;white-space:nowrap}
#empty{padding:25px;text-align:center;color:var(--muted)}footer{margin-top:16px}
@media(max-width:840px){
.tools{grid-template-columns:minmax(0,1fr) auto auto}#query{grid-row:2;grid-column:1/-1}
article{grid-template-columns:80px minmax(0,1fr) 95px;gap:5px 10px;padding:14px 12px}details{grid-column:2/-1}}
@media(max-width:570px){
.tools{grid-template-columns:1fr 2fr}.tools select,#query{grid-column:1/-1}.line{font-size:12px}
article{grid-template-columns:minmax(0,1fr) auto;gap:8px}
.text{grid-row:2;grid-column:1/-1}small{width:auto;align-self:center}details,details[open]{grid-column:1/-1}
.file div{display:block}code{display:block}.copy{margin-top:3px}.totals{font-size:13px}
#tabs button{font-size:13px;padding:5px 8px}h3{font-size:15px}}
@media print{body{background:white}#controls,.copy,footer{display:none}main{width:100%}article{break-inside:avoid}}
"""


_JS = r"""
'use strict';
const $=id=>document.getElementById(id);
const norm=v=>String(v).normalize("NFKC").toLowerCase().trim();
const entries=Array.from($("items").children,(el,id)=>{
 const [refs,state,fields]=JSON.parse(el.dataset.item);
 const pairs=refs.map(x=>x.split(":"));
 const key=norm(fields.slice(0,6).join(" ")+" "+el.querySelector(".loc").textContent);
 return {el,id,pairs,state,fields,key};
});
const buttons=Array.from($("tabs").children);
let state="",shown=[];
function refresh(){
 const p=$("project").value;
 const q=norm($("query").value);
 const raw=q.match(/^(?:#?(\d+)|\[(\d+)\])$/);
 const exact=q.match(/^([^:\s]+):(\d+)$/);
 const pool=[];
 const counts=new Map();
 for(const e of entries){
   const cites=e.pairs.filter(([k])=>!p||k===p);
   if(p&&!cites.length)continue;
   if(raw){
     if(!cites.some(([,n])=>Number(n)===Number(raw[1]||raw[2]))&&!(q.length===4&&e.fields[3]===q))continue;
   }else if(exact){
     if(!cites.some(([k,n])=>norm(k)===exact[1]&&Number(n)===Number(exact[2])))continue;
   }else if(!q.split(/\s+/).every(t=>e.key.includes(t)))continue;
   e.number=Math.min(Infinity,...cites.map(([,n])=>parseInt(n,10)).filter(Number.isFinite));
   pool.push(e);
   counts.set(e.state,(counts.get(e.state)||0)+1);
 }
 for(const b of buttons){
   const s=b.dataset.state;
   b.querySelector("b").textContent=s?(counts.get(s)||0):pool.length;
   b.setAttribute("aria-pressed",String(s===state));
 }
 shown=pool.filter(e=>!state||e.state===state);
 if(p)shown.sort((a,b)=>(a.number-b.number)||(a.id-b.id));
 $("items").replaceChildren(...shown.map(e=>e.el));
 $("count").textContent="显示 "+shown.length+" / "+entries.length+" 篇";
 $("order").textContent=p?"按本稿引文号排序":"按目录顺序";
 $("save").disabled=!shown.length;
 $("empty").hidden=!!shown.length;
}
for(const b of buttons)b.onclick=()=>{state=b.dataset.state;refresh()};
$("project").onchange=refresh;
$("query").oninput=refresh;
$("clear").onclick=()=>{$("query").value="";$("project").value="";state="";refresh()};
function csvCell(x){
 let t=String(x).replace(/\u0000/g,"");
 if(/^[\s\u200B\uFEFF]*[=+\-@＝＋－＠]/.test(t))t="'"+t;
 return '"'+t.replace(/"/g,'""')+'"';
}
$("save").onclick=()=>{
 const header=["文献ID","题名","第一作者","年份","DOI","稿件及引文号","状态","本地文件与依据","备注","在线入口"];
 const text=[header,...shown.map(r=>r.fields)].map(row=>row.map(csvCell).join(",")).join("\r\n");
 const u=URL.createObjectURL(new Blob(["\ufeff",text],{type:"text/csv;charset=utf-8;"}));
 const a=document.createElement("a");a.href=u;a.download="CellWeft_references_"+shown.length+".csv";
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),10000);
};
for(const b of document.querySelectorAll(".copy")){
 b.hidden=false;
 b.onclick=async()=>{
  const code=b.previousElementSibling;
  try{await navigator.clipboard.writeText(code.textContent);b.textContent="已复制"}
  catch(_){
   const r=document.createRange();r.selectNodeContents(code);
   const s=window.getSelection();s.removeAllRanges();s.addRange(r);b.textContent="已选中，请复制";
  }
  setTimeout(()=>b.textContent="复制路径",2300);
 };
}
$("controls").hidden=false;
refresh();
"""
