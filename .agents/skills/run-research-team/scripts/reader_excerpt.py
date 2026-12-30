"""从本地清稿摘取题名和摘要。仅用 Python 3.8+ 标准库。

python reader_excerpt.py INPUT --list
python reader_excerpt.py INPUT --title 1 --abstract 3-4

--list 含正文，仅供主编。编号从 1 开始，忽略空段。UTF-8 TXT、简易 MD
每个非空行算一段，DOCX 只列主文档直属段落，复杂段落保留编号并提示。
MD 仅转换井号标题和简单加粗。DOCX 的页眉、表格和文本框不参与摘取。
--abstract 接受单段或连续闭区间。成功时只向标准输出写两部分纯文本。
只检查常见标志，不推断摘要边界，不还原页面排版。主编须对照同版原稿，
核对可见文字、段落范围与匿名性后另发。遇复杂格式请人工截取。
"""
import argparse
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile


class Stop(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Stop("请使用 --list 或同时给出 --title N --abstract A-B。")


# 只使用固定报错。表格、文本框等内部文字不拼入普通段落。
DIRTY = re.compile(
    r"ins|del.*|moveFrom.*|moveTo.*|.*(?:Change|ConflictInsertion|ConflictDeletion|RangeStart)"
    r"|trackRevisions|cell(?:Ins|Del|Merge)|comment.*|vanish|webHidden|specVanish"
)
COMPLEX = set(("drawing pict object txbxContent fldChar fldSimple instrText sdt "
               "footnoteReference endnoteReference sym ruby oMath numPr AlternateContent").split())
BREAKS = {"tab": "\t", "br": "\n", "cr": "\n", "noBreakHyphen": "\u2011", "softHyphen": "\u00ad"}
HEADING = re.compile(r"heading|标题|標題", re.I)


def docx_rows(path):
    doc = None
    headings = set()
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if not (name.startswith("word/") and name.endswith(".xml")):
                continue
            root = ET.fromstring(archive.read(name))
            if name.startswith("word/comments") or any(
                    DIRTY.fullmatch(e.tag.rsplit("}", 1)[-1]) for e in root.iter()):
                raise Stop("文档含修订、批注、隐藏文字或相关设置。")
            if name == "word/document.xml":
                doc = root
            if name == "word/styles.xml":
                w = root.tag[:-len("styles")]
                for style in root.findall(w + "style"):
                    label = style.find(w + "name")
                    if (style.find(".//" + w + "outlineLvl") is not None or
                            label is not None and HEADING.search(label.get(w + "val", ""))):
                        headings.add(style.get(w + "styleId", ""))
    if doc is None or not doc.tag.endswith("}document"):
        raise Stop("未找到 Word 正文。")
    w = doc.tag[:-len("document")]
    for p in doc.findall(w + "body/" + w + "p"):
        parts, heading, complex_run = [], False, False
        for node in p.iter():
            tag = node.tag.rsplit("}", 1)[-1]
            if tag in COMPLEX:
                complex_run = True
            elif tag == "pStyle":
                style = node.get(w + "val", "")
                heading = style in headings or bool(HEADING.search(style))
            elif tag == "outlineLvl":
                heading = True
            elif node.tag == w + "t":
                parts.append(node.text or "")
            elif tag in BREAKS:
                parts.append(BREAKS[tag])
        content = "".join(parts)
        if complex_run or ("\n" in content and content.strip()):
            yield "", False, True
        elif content.strip():
            yield content.strip(), heading, False


def text_rows(path):
    text = path.read_text(encoding="utf-8-sig")
    if re.search(r"<!--|~~|\{[+\-~=>]{2}|<\s*/?(?:ins|del|span|div|script|style)\b"
                 r"|[\x00-\x08\x0b-\x1f\u200b-\u200f\u202a-\u202e\ufeff]"
                 r"|^(?:<{7}|>{7}|---\s*$|\+\+\+\s*$)", text, re.I | re.M):
        raise Stop("文本疑含隐藏内容、修订标记或文档属性。")
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        heading = False
        if path.suffix.lower() == ".md":
            line, heading = re.subn(r"^#{1,6}\s+", "", line)
            line = re.sub(r"(\*\*|__)(.+?)\1", r"\2", line)
        yield line, heading, False


ABSTRACT = re.compile(r"(?:【?\s*摘\s*要\s*】?|abstract|summary)\s*[:：]?\s*", re.I)
META = re.compile(
    r"关\s*键\s*[词字]|關鍵詞|作者\s*[：:]|通讯作者|通訊作者|作者单位|工作提纲|写作意图|"
    r"审稿意见|修订说明|批注|基金项目|作者简介|内部备注|作者说明|[\w.+-]+@[\w.-]+|"
    r"\b(?:key[\s-]*words?|orcid|doi\s*[:：]|email|e-mail|running title|word count|"
    r"corresponding author|affiliations?|author[s]?|reviewer|editorial notes?|"
    r"funding|acknowledg[e]?ments?|conflicts? of interest)\b", re.I)
BODY = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:第.{1,5}[章节]|[一二三四五六七八九十]+、|"
    r"\d+(?:\.\d+)*(?:[.、)]|\s)\s*\D|引言|前言|绪论|正文|目\s*录|参考文献|"
    r"introduction\b|main text\b|contents\b|references\b|"
    r"(?:background|methods?|results?|discussion|conclusions?|背景|方法|结果|讨论|结论)\s*$)", re.I)


def excerpt(rows, n, a, b):
    if not 1 <= n < a <= b <= len(rows):
        raise Stop("编号越界或顺序错误。应为 1 ≤ N < A ≤ B ≤ 总段数。")
    selected = [rows[n - 1]] + rows[a - 1:b]
    for i, (line, heading, rich) in enumerate(selected):
        if rich or re.search(r"[\n\r\x00-\x08\x0b-\x1f\u200b-\u200f\u202a-\u202e\ufeff]"
                             r"|<[/!A-Za-z][^>]*>|\]\(|\*\*|__|~~~|\x60", line):
            raise Stop("所选段落含复杂格式、不可见字符或段内换行。")
        if (META.search(line) or BODY.search(line) or
                (i and heading and not (i == 1 and ABSTRACT.fullmatch(line)))):
            raise Stop("所选范围疑含正文标题、关键词、署名或内部说明。")
    title = selected[0][0]
    abstract = [row[0] for row in selected[1:]]
    if ABSTRACT.fullmatch(title) or (len(abstract) == 1 and ABSTRACT.fullmatch(abstract[0])):
        raise Stop("题名或摘要疑似只有栏目名。")
    return "\n\n".join([title] + abstract)


def main():
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                    allow_abbrev=False)
    parser.add_argument("input", type=Path)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--title", action="append", default=[])
    parser.add_argument("--abstract", action="append", default=[])
    args = parser.parse_args()
    if args.list:
        if args.title or args.abstract:
            parser.error("")
    else:
        if len(args.title) != 1 or len(args.abstract) != 1:
            parser.error("")
        if not (re.fullmatch("[1-9][0-9]{0,8}", args.title[0]) and
                re.fullmatch("[1-9][0-9]{0,8}(-[1-9][0-9]{0,8})?", args.abstract[0])):
            raise Stop("仅接受正整数段号和半角连字符。")
        bounds = args.abstract[0].split("-")
    path = args.input
    suffix = path.suffix.lower()
    if suffix not in {".docx", ".md", ".txt"} or str(path).startswith(("\\\\", "//")):
        raise Stop("仅接受本地 .docx、.md 或 .txt 清稿。")
    rows = list(docx_rows(path) if suffix == ".docx" else text_rows(path))
    if not rows:
        raise Stop("没有可编号的非空段落。")
    if args.list:
        print("仅供主编定位，以下清单含正文，不得作为首次试读材料。")
        for i, (line, _, rich) in enumerate(rows, 1):
            print(i, "[复杂段落，请手工核对]" if rich else line)
    else:
        print(excerpt(rows, int(args.title[0]), int(bounds[0]), int(bounds[-1])))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except Stop as error:
        sys.exit(f"{error}请手工核对后重试。")
    except (OSError, ValueError, BadZipFile, ET.ParseError, RuntimeError, LookupError):
        sys.exit("无法读取清稿。请手工检查文件、格式与编码。")
