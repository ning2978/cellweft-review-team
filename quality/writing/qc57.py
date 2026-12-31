"""Read-only writing prompts for one draft or one manually matched claim. Python 3.10+."""
import argparse
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
STOP = re.compile(r"^(?:\d+\.?\s*)?(?:references|bibliography|参考文献)\s*[:：]?$", re.I)
INTRO = re.compile(r"^(?:it is (?:important|worth) (?:to note|noting) that\b|taken together\b|in conclusion\b|in summary\b|collectively\b|综上所述|总而言之|值得注意的是|毋庸置疑)",re.I)
FUTURE = re.compile(r"\b(?:further|more|additional) (?:studies|research|work) (?:is|are) (?:still )?(?:needed|required)\b|仍?(?:需|需要|有待)进一步研究",re.I)
MARKERS = {
    "数值及方向": r"(?:[<>≤≥=±+\-−]\s*)?\d+(?:[.,]\d+)*(?:\s*[%％‰])?",
    "单位和时间": r"(?<![A-Za-z])(?:[numµμk]?g(?:/(?:[mdµμ]?l|kg))?|[mµμ]?l|[cmunµμ]?m(?:[²³]|2|3)?|min(?:ute)?s?|h|hrs?|hours?|days?|weeks?|months?|percentage points?)(?![A-Za-z])|百分点|小时|分钟|天|周|个月",
    "否定或强度": r"\b(?:no|not|without|never|may|might|can|could|suggest\w*|associate\w*|increas\w*|decreas\w*|higher|lower|significant\w*|caus\w*|prov(?:e|es|ed|en)|all|many|some|always|several)\b|未见|没有|不能|无法|可能|提示|相关|显著|增加|减少|升高|降低|导致|证实|所有|部分",
    "参照线索": r"\b(?:compared (?:with|to)|versus|vs\.?|control\w*|placebo|unloaded|blank|uniform\w*|untreated|vehicle|sham)\b|对照|空白|均匀|安慰剂|相比",
    "引文和图表": r"\[[\d,; –\-]+\]|\b(?:19|20)\d\d[a-z]?\b|(?:\bfig(?:ure)?\.?|\btable|图|表)\s*\d+[A-Za-z]?"
}

def paragraphs(path):
    p=Path(path)
    if p.suffix.lower()==".docx":
        with ZipFile(p) as z:
            name="word/document.xml"
            if z.getinfo(name).file_size>24*1024*1024:
                raise ValueError("正文 XML 过大，请改用文本节选")
            xml=z.read(name)
        if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml or b"\0" in xml:
            raise ValueError("仅处理无 DTD 的 UTF-8 文档")
        body=ET.fromstring(xml).find(W+"body")
        if body is None:
            raise ValueError("未识别 Word 正文")
        if any(body.find(".//"+W+k) is not None for k in ("ins","del","moveFrom","moveTo")):
            raise ValueError("检测到修订痕迹，请另用已选定版本的清稿文本")
        for i,node in enumerate(body.findall(W+"p"),1):
            if node.find(".//"+W+"txbxContent") is not None:
                continue
            s="".join(x.text or "" for x in node.iter(W+"t")).strip()
            if STOP.fullmatch(s):
                break
            if s and not any((n.get(W+"val") or "").lower().startswith(("heading","title","caption")) for n in node.iter(W+"pStyle")):
                yield "P"+str(i),s
    elif p.suffix.lower() in {".txt",".md"}:
        first,buf,code=0,[],False
        for i,raw in enumerate(p.read_text("utf-8-sig").splitlines()+[""],1):
            line=raw.strip()
            if line.startswith(("\x60\x60\x60","~~~")):
                code=not code
                line=""
            if code:
                continue
            if STOP.fullmatch(line.lstrip("# ")):
                break
            if not line or line.startswith(("#","|")):
                if buf:
                    yield "L"+str(first)," ".join(buf)
                buf=[]
                continue
            if not buf:
                first=i
            buf.append(line)
        if buf:
            yield "L"+str(first)," ".join(buf)
    else:
        raise ValueError("仅支持 .txt、.md 或 .docx 清稿")

def scan(rows):
    found=[]
    seen={}
    openings=[]
    for pos,raw in rows:
        s=" ".join(raw.split())
        def add(rule,other=None):
            found.append(dict(location=pos,check=rule,related=other,excerpt=s[:96]))
        if INTRO.search(s):
            add("遮住开场语，是否仍有新信息？")
        if FUTURE.search(s):
            add("是否说明哪项验证会改变判断？")
        if len(re.findall(r"[?？]+",s))>=2:
            add("多个设问是否各有答案？")
        key=s.casefold()
        if len(key)>=20:
            if key in seen:
                add("整段重复，是否承担不同任务？",seen[key])
            else:
                seen[key]=pos
        opening=re.match(r"(?:[a-z]+[ \t]+){3}[a-z]+\b|[\u4e00-\u9fff]{7}",key)
        openings.append((pos,opening[0] if opening else None))
        if opening and len(openings)>=3 and all(k==opening[0] for _,k in openings[-3:]):
            add("连续三段开头相同，是否有必要平行比较？",openings[-3][0])
    return found

def compare(a,b):
    if not a.strip() or not b.strip():
        raise ValueError("需提供两段非空且由执笔人对齐的文字")
    changes={}
    for label,pat in MARKERS.items():
        before,after=([x.group() for x in re.finditer(pat,s,re.I)] for s in (a,b))
        if before!=after:
            changes[label]={"before":before,"after":after}
    return changes

def main():
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="mode",required=True)
    sub.add_parser("scan").add_argument("draft")
    pair=sub.add_parser("pair")
    pair.add_argument("before")
    pair.add_argument("after")
    args=ap.parse_args()
    try:
        if args.mode=="scan":
            rows=list(paragraphs(args.draft))
            if not rows:
                raise ValueError("未读取到正文")
            data={"paragraphs_read":len(rows),"prompts":scan(rows)}
        else:
            texts=[Path(x).read_text("utf-8-sig") for x in (args.before,args.after)]
            if max(map(len,texts))>4000:
                raise ValueError("一次只比较同一判断的短片段，每段限 4000 字符")
            data={"review_changes":compare(*texts)}
    except (ValueError, KeyError, OSError, BadZipFile, ET.ParseError, RuntimeError) as exc:
        ap.error(str(exc))
    data["scope"]="仅提示可疑位置，须回读上下文和来源。零提示不代表合格。"
    print(json.dumps(data,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
