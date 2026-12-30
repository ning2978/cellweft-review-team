"""主编从同版清稿分两次摘录主体与结论。Python 3.8+ 标准库。

python reader_excerpt.py INPUT --list
python reader_stage.py INPUT --body 5-70 --conclusion 71-73 --stage body
python reader_stage.py INPUT --body 5-70 --conclusion 71-73 --stage conclusion

以 --list 的非空段号为准。两个闭区间必须连续，结论从独立的中英文
结论标题开始，末段避开参考文献等。主体从引言或指定章节起算。
每次仅打印一个阶段。主编核读后单发正文，收回复述再发结论。
请勿给读者完整文件、段号清单或运行权限。工具不记录回执或自动发稿。
DOCX 仅摘录主文档直属段落，表格、图片与页眉等须另核另给。
工具仅检查常见标记。无独立标题、复杂版式或有歧义时人工分段。
"""
import argparse
from pathlib import Path
import re
import sys
from unicodedata import normalize
from xml.etree import ElementTree as ET
from zipfile import BadZipFile

from reader_excerpt import ABSTRACT, Stop, docx_rows, text_rows


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # 不在错误输出中回显路径、命令参数和原文。
        raise Stop("请各指定一次 --body A-B、--conclusion C-D 和 --stage body 或 conclusion。")


SPAN = re.compile(r"([1-9][0-9]{0,8})-([1-9][0-9]{0,8})")
PREFIX = re.compile(
    r"^(?:#{1,6}\s*)?(?:(?:第[一二三四五六七八九十百零〇\d]+[章节節]|"
    r"第?[一二三四五六七八九十百零〇]+[、.]|"
    r"(?:section\s+)?(?:\d+(?:\.\d+)*|[ivxlcdm]+)(?:[.)、:]|\s))\s*)?", re.I)
ENDING = re.compile(
    r"(?:结\s*论|結\s*論|结\s*语|結\s*語|总\s*结|總\s*結|"
    r"conclusions?|concluding\s+remarks|concluding\s+thoughts|final\s+remarks)"
    r"\s*[.:]?", re.I)
POSSIBLE_END = re.compile(
    r"^(?:结[论语]|結[論語]|总结|總結|结\s+论|conclusions?\b|concluding\b|"
    r"final\s+remarks\b|in\s+conclusion\b|综上所述|总之)|"
    r"^(?:讨论|討論|总结|展望|discussion|summary|perspectives?)\s*"
    r"(?:与|及|和|與|and|&|、|/)\s*(?:结[论语]|結[論語]|conclusions?)", re.I)
BACK_OR_FRONT = re.compile(
    r"^(?:参考文献|參考文獻|致谢|致謝|作者贡献|作者信息|作者单位|利益冲突|经费声明|"
    r"补充材料|附录|圖注|图注|表注|目\s*录|摘\s*要|关\s*键\s*词|關鍵詞|"
    r"references?\b|bibliography\b|acknowledg(?:e)?ments?\b|appendi(?:x|ces)\b|"
    r"author(?:s['’]?)?\s+(?:contributions?|information)\b|abstract\b|key[\s-]*words?\b|"
    r"conflicts? of interest\b|declaration of\b|data availability\b|funding\b|"
    r"supplementa(?:ry|l)\s+(?:material|data|information)\b|figure legends?\b)", re.I)
PRIVATE = re.compile(
    r"批注|内部(?:说明|备注|记录|资料|使用|意见)|审稿(?:意见|记录)|审改记录|评审意见|"
    r"写作意图|工作提纲|标准答案|主编(?:注|意见)|编辑(?:注|意见)|作者(?:注|说明|简介)|"
    r"待(?:补证|核实|核查|核对|补文)|修订(?:记录|说明)|修改(?:稿|说明|意见)|基金项目|"
    r"通讯作者|通訊作者|(?:作者|备注|答案|注释)\s*:|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|"
    r"\b(?:orcid|corresponding author|affiliations?|reviewer[s]?|editorial notes?|"
    r"internal (?:note|use|comment|memo)|tracked changes|answer key|todo|fixme|"
    r"editor(?:['’]s)? (?:note|comment)|revision (?:note|log)|comments?\s*:|"
    r"(?:RDR|REV|W\d+)-\d+)\b", re.I)
RICH = re.compile(
    r"[\x00-\x08\x0a-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]"
    r"|<[/!A-Za-z][^>]*>|\]\(|\*\*|__|~~~|\x60|^\[\^?[^\]]+\]:\s*\S")


def bounds(text):
    hit = SPAN.fullmatch(text)
    if not hit:
        raise Stop("闭区间须写成正整数段号 A-B。")
    return tuple(map(int, hit.groups()))


def extract(rows, body, conclusion, stage):
    first, last = bounds(body)
    start, end = bounds(conclusion)
    if stage not in ("body", "conclusion") or not (
            1 <= first <= last and last + 1 == start < end <= len(rows)):
        raise Stop("检查范围、顺序及连续性。结论须含独立标题和正文。")
    result = []
    # 两段均预检，全部通过才输出。沿用旧脚本的非空段编号。
    for i in range(first, end + 1):
        text, heading, rich = rows[i - 1]
        line = normalize("NFKC", text).strip()
        if rich or not line or RICH.search(line):
            raise Stop("范围内存在复杂段落或不可见字符。")
        label = PREFIX.sub("", line, count=1).strip()
        if PRIVATE.search(line) or BACK_OR_FRONT.search(label) or ABSTRACT.fullmatch(label):
            raise Stop("范围疑含稿件其他部分或内部记录。")
        if i == start:
            if not ENDING.fullmatch(label):
                raise Stop("结论首段须是单独的结论标题，如“6. 结论”或“Conclusions”。")
        elif POSSIBLE_END.search(label) or ENDING.fullmatch(label):
            raise Stop("在指定分界以外发现疑似结论。")
        elif i > start and heading:
            raise Stop("结论正文中发现其他标题。")
        if (i < start) == (stage == "body"):
            result.append(text)
    return "\n\n".join(result)


def main():
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                    allow_abbrev=False)
    parser.add_argument("input", type=Path, help="本地清稿 DOCX、简易 MD 或 TXT")
    parser.add_argument("--body", action="append", required=True, metavar="A-B", help="主体段号")
    parser.add_argument("--conclusion", action="append", required=True, metavar="C-D", help="结论段号")
    parser.add_argument("--stage", action="append", required=True,
                        choices=("body", "conclusion"), help="本次要摘录的部分")
    args = parser.parse_args()
    if any(len(v) != 1 for v in (args.body, args.conclusion, args.stage)):
        parser.error("")
    path = args.input
    kind = path.suffix.lower()
    if kind not in {".docx", ".md", ".txt"} or str(path).startswith(("\\\\", "//")):
        raise Stop("只接受本地 DOCX、简易 MD 或 TXT。")
    rows = list(docx_rows(path) if kind == ".docx" else text_rows(path))
    print(extract(rows, args.body[0], args.conclusion[0], args.stage[0]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except Stop as error:
        sys.exit(f"{error}请主编手工检查。")
    except (OSError, BadZipFile, ValueError, ET.ParseError, RuntimeError, LookupError):
        sys.exit("无法读取清稿。请主编手工检查。")
