"""主编用本地 JSON 制作候选初评材料或回执。仅使用标准库，不代发。"""
import argparse
import json
import re
import sys
from pathlib import Path

BASE = ("项目", "语言", "来源版本", "证据范围")
QUESTION = ("候选编号", "判断编号", "来源定位", "问题", "已有观察", "判断边界",
            "替代解释", "待验假说", "区分观察", "削弱假说的结果", "方法依据与拟扩展")
REPLY = ("评估方式", "分流", "针对性反例", "补充判断", "查新状态", "可行性", "下步及重开条件")
ROUTES = ("待评", "候选", "退回补证", "暂存")


class Invalid(ValueError):
    pass


def fields(obj, keys):
    if not isinstance(obj, dict):
        raise Invalid("记录需要是 JSON 对象")
    for key in keys:
        val = obj.get(key)
        if (not isinstance(val, str) or not val.strip() or
                val.strip() in ("待填", "____", "...") or
                any(ord(c) < 32 for c in val)):
            raise Invalid("缺少或需要清理字段 " + key)


def validate(obj):
    fields(obj, BASE)
    items = obj.get("候选")
    if not isinstance(items, list):
        raise Invalid("候选必须为列表")
    if not items:
        fields(obj, ("零项原因",))
    elif obj.get("零项原因"):
        raise Invalid("已有候选时不能同时写零项原因")
    seen = set()
    for item in items:
        fields(item, QUESTION)
        cid = item["候选编号"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", cid) or cid.casefold() in seen:
            raise Invalid("候选编号重复或格式有误")
        seen.add(cid.casefold())
        receipt = item.get("回执")
        if receipt is None:
            continue
        fields(receipt, ("评估方式", "分流", "下步及重开条件"))
        if receipt["评估方式"] not in ("独立初评", "自查", "未评") or receipt["分流"] not in ROUTES:
            raise Invalid("评估方式或分流标签无效")
        if (receipt["评估方式"] == "未评") != (receipt["分流"] == "待评"):
            raise Invalid("未评必须且只能标为待评")
        if receipt["分流"] != "待评":
            fields(receipt, REPLY)
    return items


def lines(row, keys):
    return ["- **{}**　{}".format(k, row[k]) for k in keys]


def render(obj, brief=None):
    items = validate(obj)
    title = "单项初评材料" if brief else "候选问题与评估记录"
    result = ["# " + title, ""] + lines(obj, BASE)
    if brief is not None:
        items = [it for it in items if it["候选编号"] == brief]
        if not items:
            raise Invalid("找不到该编号")
    if not items:
        result.extend(["", "本次零项。"+obj["零项原因"]])
    for item in items:
        result.extend(["", "## "+item["候选编号"]+"　"+item["问题"], ""])
        result.extend(lines(item, [k for k in QUESTION if k not in ("问题","候选编号")]))
        if brief is not None:
            result.extend(["", "请独立判断能否区分解释，说明最强反例、查新状态、可行性和下一步。"])
            continue
        reply = item.get("回执")
        if reply:
            result.extend(["", "### 评估回执", ""] + lines(reply,[k for k in REPLY if reply.get(k)]))
        else:
            result.extend(["", "待评。尚未收到评估回执。"])
    return "\n".join(result)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("JSON 字段重复")
        result[key] = value
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("file", type=Path)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--brief", help="初评时只显示指定候选编号")
    group.add_argument("--report", action="store_true", help="汇总主编记录")
    args = ap.parse_args()
    try:
        if str(args.file).startswith(("\\\\","//")) or args.file.suffix.lower() != ".json":
            raise Invalid("请提供本地 JSON 记录")
        data = json.loads(args.file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        print(render(data, args.brief))
    except Invalid as exc:
        sys.exit(str(exc))
    except (OSError, ValueError, RecursionError):
        sys.exit("文件不可读或格式错误，请核对 UTF-8 JSON 记录。")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
