"""导出中性题卡或检查选题记录。内容是否中立、证据质量和首评独立性需人工核实。"""
import argparse
import json
import re
from pathlib import Path


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象含重复字段")
    return obj


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def fields(obj, label, keys):
    for key in keys:
        if not isinstance(obj, dict) or not filled(obj.get(key)):
            raise ValueError(f"{label} 缺少非空文本 {key}")


def brief(record):
    """首评材料只允许指定的纯文本字段，不读取评语或裁决。"""
    cards = record.get("cards") if isinstance(record, dict) else None
    if not isinstance(cards, list) or not cards:
        raise ValueError("cards 需要至少一张题卡")
    public = []
    seen = set()
    keys = ("id", "question", "audience", "scope")
    for i, card in enumerate(cards, 1):
        fields(card, f"题卡 {i}", keys)
        cid = card["id"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", cid) or cid.casefold() in seen:
            raise ValueError(f"题卡 {i} 编号无效或重复")
        seen.add(cid.casefold())
        sources = card.get("sources")
        if not isinstance(sources, list) or not all(map(filled, sources)):
            raise ValueError(f"{cid} 的 sources 应为字符串数组")
        public.append({key: card[key] for key in (*keys, "sources")})
    return {"cards": sorted(public, key=lambda row: row["id"].casefold())}


def check(record):
    brief(record)
    for card in record["cards"]:
        cid = card["id"]
        fields(card, cid, ("mode", "decision"))
        if card["mode"] not in ("independent", "self"):
            raise ValueError(f"{cid} 首评方式须为 independent 或 self")
        fields(card.get("challenge"), cid, ("keep", "objection", "basis", "reconsider"))
        editor = card.get("editor")
        fields(editor, cid, ("reply", "verdict"))
        verdict, checked = editor["verdict"], editor.get("core_checked")
        if verdict not in ("A", "B", "C", "D", "U") or not isinstance(checked, bool):
            raise ValueError(f"{cid} 裁决标签或核心证据核查状态有误")
        if checked and (not card["sources"] or verdict == "U"):
            raise ValueError(f"{cid} 核心证据已核须有来源且不能仍标 U")
        if not checked and verdict in ("A", "D"):
            raise ValueError(f"{cid} 核心证据待核，仅可暂评 B、C 或标 U")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--brief", action="store_true", help="只导出首评材料")
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        if args.brief:
            print(json.dumps(brief(data), ensure_ascii=False, indent=2))
        else:
            check(data)
            print(f"已检查 {len(data['cards'])} 题的记录结构。证据、独立性与编辑判断须另核。")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
