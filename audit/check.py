"""检查原文复核记录的一致性。只读 CSV，不替代研究者阅读论文。"""
import argparse
import csv
from pathlib import Path
import sys

SCOPE = "配对ID 稿件版本 主张ID 稿件位置 当前表述 来源ID 风险 类别".split()
AUDIT = SCOPE + "材料 版本与入口 核查日期 定位 方式 读者A 初读A 读者B 初读B 复核结果 裁决与边界 实稿核对 建议或缺件".split()


def write(path, fields, rows):
    with Path(path).open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def read(path, fields):
    data = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, strict=True)
        if r.fieldnames != fields:
            raise ValueError(f"{path} 表头须与模板相同")
        for row in r:
            if None in row or None in row.values():
                raise ValueError(f"{path} 第 {r.line_num} 行列数有误")
            row = {k: v.strip() for k, v in row.items()}
            key = row["配对ID"]
            if not key or key in data:
                raise ValueError(f"{path} 第 {r.line_num} 行配对ID缺失或重复 {key}")
            data[key] = row
    return data


def valid_scope(rows):
    if not rows or len({r["稿件版本"] for r in rows.values()}) != 1:
        raise ValueError("请提供单一稿件版本的非空清单")
    for key, r in rows.items():
        if not all(r.values()) or r["风险"] not in {"重点", "常规"} or r["类别"] not in {"事实", "推断"}:
            raise ValueError(f"{key} 清单字段不全或风险、类别不规范")


def review(s, a):
    if a is None:
        return ["没有复核行"]
    changed = [k for k in SCOPE if s[k] != a[k]]
    if changed:
        return ["与清单不符，需重核 " + "、".join(changed)]
    problems = []
    if s["来源ID"] in {"缺引", "待核", "未知", "无"}:
        problems.append("缺少来源")
    if a["材料"] != "全文":
        problems.append("原文或必要图表、补件待核")
    missing = [k for k in ("版本与入口", "核查日期", "定位", "读者A", "初读A", "裁决与边界")
               if a[k] in {"", "未核", "待核", "无", "-", "未知"}]
    if missing:
        problems.append("缺少 " + "、".join(missing))
    if a["方式"] == "独立双读":
        if (not a["读者B"] or not a["初读B"] or a["读者B"].casefold() == a["读者A"].casefold()
                or a["读者B"] in {"待核","无","-","未知"} or a["初读B"] in {"待核","未核","无","-","未知"}):
            problems.append("两份独立记录不全或读者重复")
    elif s["风险"] == "重点":
        problems.append("重点项缺独立双读")
    elif a["方式"] not in {"单次", "同上下文"}:
        problems.append("未记录核对方式")
    expected = "支持" if s["类别"] == "事实" else "已标推断"
    if a["复核结果"] != expected:
        problems.append("当前表述 " + (a["复核结果"] or "待判"))
    if a["实稿核对"] != "已核":
        problems.append("实稿待核")
    return problems


def check(scope, actual):
    extra = sorted(set(actual) - set(scope))
    for key in extra:
        print(key, "未列入本版范围，请核对版本或补清单")
    counts = {"事实": 0, "推断": 0}
    pending = 0
    for key, s in scope.items():
        issues = review(s, actual.get(key))
        if issues:
            print(key, " / ".join(issues))
            pending += 1
        else:
            counts[s["类别"]] += 1
    print(f"清单 {len(scope)} 对，表内记录齐备的事实 {counts['事实']} 对、推断 {counts['推断']} 对，"
          f"待处理 {pending} 对，额外记录 {len(extra)} 对。")
    print("以上仅为表内检查，未读取文稿或原始论文。")
    return int(bool(extra or pending))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "check"])
    parser.add_argument("scope")
    parser.add_argument("audit")
    args = parser.parse_args()
    try:
        scope = read(args.scope, SCOPE)
        valid_scope(scope)
        if args.action == "init":
            write(args.audit, AUDIT, scope.values())
            print("已创建", args.audit)
            return 0
        return check(scope, read(args.audit, AUDIT))
    except (OSError, csv.Error, ValueError) as exc:
        print("输入错误", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
