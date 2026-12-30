"""Read only local PDF files. Candidate identification never certifies full text."""
from pathlib import Path
from functools import lru_cache
from html import unescape
import hashlib
import json
import os
import re
import tempfile
import unicodedata as ud


def _norm(value):
    s = ud.normalize("NFKC", str(value or "")).replace("\u00ad", "")
    return re.sub("[\u200b\ufeff]", "", s).translate(str.maketrans("‐‑‒–−", "-----"))


def _dois(text):
    text = re.sub(r"(10\.\d{4,9})\s*/\s*", r"\1/", _norm(text)).lower()
    text = re.sub(r"(10\.1093/[\w-]+)\s*/\s*([a-z]+\d+)(?:/\d{6,10})?", r"\1/\2", text)
    text = re.sub(r"(10\.1016/[\w.-]+)\s+(\.\d{3,6})\b",r"\1\2",text)
    text = re.sub(r"(10\.1101/[\d.]+)doi:",r"\1 ",text)
    found = []
    for m in re.finditer(r"(?<!\d)10\.\d{4,9}/[-._;()/:a-z0-9+<>]+", text):
        doi = m[0].rstrip(".,;:")
        while doi.endswith(")") and doi.count("(") < doi.count(")"):
            doi = doi[:-1]
        if doi not in found:
            found.append(doi)
    return found


def _kind(path, head, pages):
    if re.search(r"(?:^|[-_. ])(?:supp(?:l(?:ement(?:al|ary)?)?)?|supporting[-_ ]information|mmc|s\d+|si)\d*(?:[-_. ]|$)|补充材料|补件",
                 Path(path).name, re.I) or re.search(
                     r"(?im)^\s*(?:(?:electronic\s+)?(?:supplement(?:ary|al)?|supporting)\s+(?:information|data|materials?|appendix|files?|tables?|figures?|methods)|supplement\s*(?:\d+|$)|additional file\s*\d+)",
                     head[:450]):
        return "supp"
    if re.search(r"(?im)^\s*(?:(?:publisher|author) )?(?:correction|retraction|erratum|corrigendum|expression of concern)(?:[:\s]|$)",head[:450]):
        return "unclear"
    if pages < 2 or len(re.sub(r"\s", "", head)) < 130 or len(re.findall(r"/C\d{2,3}\b", head[:480]))>12:
        return "unclear"
    return "main"


def _read(path, pdf):
    data = {"pages":0, "head":"", "dois":[], "meta":"", "kind":"broken", "error":""}
    try:
        with path.open("rb") as f:
            reader = pdf.PdfReader(f, strict=False)
            if reader.is_encrypted and not reader.decrypt(""):
                raise ValueError("PDF requires access")
            data["pages"] = len(reader.pages)
            if not data["pages"]:
                raise ValueError("No pages")
            try:
                data["meta"] = _norm((reader.metadata or {}).get("/Title", ""))[:512]
            except Exception:
                pass
            try:
                head = _norm(reader.pages[0].extract_text())[:12000]
            except Exception as exc:
                data.update(kind="unclear", error=type(exc).__name__ + " on first page")
                return data
            data.update(head=head, dois=_dois(head), kind=_kind(path, head, data["pages"]))
    except Exception as exc:
        data["error"] = type(exc).__name__ + " " + str(exc)[:150]
    return data


def _hash(path):
    signature = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            signature.update(chunk)
    return signature.hexdigest()


def scan(roots, cache=None):
    """Return a row per physical path. Optional local cache contains first-page text only."""
    if isinstance(roots,(str,os.PathLike)):
        roots = [roots]
    paths = set()
    old = {}
    if cache:
        cache = Path(cache)
        if cache.suffix.lower() != ".json":
            raise ValueError("Use a dedicated .json file for the index")
        if cache.exists():
            values = json.loads(cache.read_text(encoding="utf-8-sig"))
            if not isinstance(values,list) or any(not isinstance(r,dict) or "sha256" not in r for r in values):
                raise ValueError("Unrelated JSON file. Choose a new path for the index.")
            old = {r["sha256"]:r for r in values if r.get("sha256") and r.get("kind")!="broken" and not r.get("error")}
    for root in roots:
        p = Path(root).expanduser()
        if not p.exists():
            raise FileNotFoundError(p)
        for f in ([p] if p.is_file() else p.rglob("*")):
            if f.suffix.lower()==".pdf" and not f.is_symlink() and f.is_file():
                paths.add(f.resolve())
    if paths:
        try:
            import pypdf
        except ImportError as exc:
            raise RuntimeError("扫描 PDF 需要 pypdf。请运行 python -m pip install pypdf，或省略含 PDF 的 --root。") from exc
    docs = []
    for path in sorted(paths, key=lambda x:str(x).casefold()):
        try:
            sha = _hash(path)
            if sha not in old:
                old[sha] = _read(path, pypdf)
            row = dict(old[sha], path=str(path), sha256=sha)
            if row["kind"]!="broken" and not row["error"]:
                row["kind"]=_kind(path,row["head"],row["pages"])
                row["dois"]=_dois(row["head"])
        except OSError as exc:
            row = dict(path=str(path), sha256="", kind="broken", pages=0, head="", meta="", dois=[],error=str(exc))
        docs.append(row)
    if cache:
        cache.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=cache.parent,delete=False) as f:
            json.dump(docs,f,ensure_ascii=False,indent=1)
        os.replace(f.name,cache)
    return docs


def _simplify(text):
    text = ud.normalize("NFKD", unescape(_norm(text))).casefold()
    return "".join(ch for ch in text if ch.isalnum())


@lru_cache(maxsize=1024)
def _features(head,meta):
    # Exclude a reference section if the front page contains one.
    front = re.split(r"(?im)^[ \t]*(?:references|literature cited|bibliography|参考文献)[ \t]*(?:$|:(?![ \t]*\d+[ \t]*$))",head)[0]
    return _simplify(front[:6000]), _simplify(meta), _dois(front)


def match(ref, docs):
    """Return candidate records grouped by hash. 'strong' concerns identity only."""
    doi = next(iter(_dois(ref.get("doi"))), "")
    title = _simplify(ref.get("title"))
    year = str(ref.get("year") or "").strip()
    first = _simplify(ref.get("first"))
    matches = {}
    paths = {}
    for item in docs:
        key = item.get("sha256") or item["path"]
        paths.setdefault(key, []).append(item["path"])
        kind = item.get("kind", "unclear")
        head, meta, found = _features(item.get("head", ""),item.get("meta", ""))
        name = Path(item["path"]).stem.lower()
        hit = bool(doi and doi in found)
        named = bool(doi and (name==doi.replace("/","_") or name==doi.replace("/","-")))
        exact = len(title)>=12 and title in head
        in_meta = len(title)>=16 and title==meta
        meta_part = len(title)>=32 and len(meta)>=30 and meta.startswith(title[:14]) and meta.endswith(title[-14:])
        # A common surname and year in a file name cannot identify an article.
        # Keep weak scan matches only if part of the title also agrees.
        scan_name = (kind=="unclear" and Path(item["path"]).suffix.lower()==".pdf"
                     and len(first)>=4 and first in _simplify(name) and len(year)==4 and year in name
                     and len(title)>=30 and (title[:14] in meta or title[-14:] in meta or title[:14] in _simplify(name)))
        fragment = len(title)>=32 and (title[:16] in head and title[-16:] in head)
        # A unique near-complete title can recover old scans with ligature/OCR gaps.
        rough = False
        if not exact and len(title)>=44 and (hit or in_meta or fragment or title[:12] in head or title[-12:] in head):
            parts=[title[j:j+10] for j in range(0,len(title)-9,8)]
            rough=sum(part in head for part in parts) >= .76*len(parts)
        if not (hit or named or exact or in_meta or rough or fragment or meta_part or scan_name):
            continue
        author = bool(first and len(first)>=2 and first in head)
        date = bool(len(year)==4 and year in head)
        if not (hit or named or in_meta or meta_part):
            # Common short titles recur in abstracts. A fragment in a different
            # article, or an author/year pair alone, must not create a hit.
            if len(title)<32 and not (exact and author and date and not found and head.find(title)<400):
                continue
            if doi and found and not (exact and author and (date or head.find(title)<400)):
                continue
            if not exact and not scan_name and not (rough and author and date):
                continue
            if exact and kind=="main" and not author and head.find(title)>450:
                continue
        version = re.search(r"(?i)\b(?:preprint|journal pre[- ]?proof|uncorrected manuscript|accepted manuscript|author manuscript|article in press)\b", item.get("head","")[:1200])
        # A DOI without a matching printed title is never enough. Neither is
        # a title inside a correction, a supplement or a different article.
        strong = bool(kind=="main" and exact and len(title)>=20 and (
            (hit and found[0]==doi and (not first or author or in_meta))
            or (not found and author and date and len(title)>=32 and head.find(title)<=1300)))
        if (version and not hit) or (len(found)>1 and not in_meta):
            strong = False
        reasons = []
        if hit:
            reasons.append("首页 DOI 匹配" if found[0]==doi else "首页另有首位 DOI，请核对")
        elif named:
            reasons.append("文件名含 DOI")
        elif scan_name:
            reasons.append("疑似扫描件，文件名含作者与年份")
        if doi and found and not hit:
            reasons.append("首页 DOI 与引文不符或提取不全")
        if exact:
            reasons.append("首页完整题名匹配")
        elif rough or fragment:
            reasons.append("首页题名片段近似")
        elif in_meta:
            reasons.append("PDF 属性题名匹配")
        elif meta_part:
            reasons.append("PDF 属性题名首尾相符")
        else:
            reasons.append("首页题名待核")
        if author and date:
            reasons.append("首页含姓氏及年份")
        if version:
            reasons.append("注意版本 " + version[0])
        if kind != "main":
            reasons.append({"supp":"疑似补件","unclear":"文类或文字层待核","broken":"文件读取失败"}.get(kind,"文类未知"))
        row = {k: item.get(k) for k in ("path","sha256","kind","pages")}
        row.update(confidence="strong" if strong else "possible",reason="，".join(reasons))
        prior = matches.get(key)
        if prior is None or (kind=="supp" and prior["kind"]!="supp") or (prior["kind"]!="supp" and strong and prior["confidence"]!="strong"):
            matches[key] = row
    for key, row in matches.items():
        row["aliases"] = [p for p in paths[key] if p != row["path"]]
    return sorted(matches.values(),key=lambda r:(r["confidence"]!="strong", r["kind"]!="main",r["path"]))
