"""CellWeft case-based checks. Python 3.8+, standard library only."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def emit(data, path=None):
    s = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    if path is None:
        print(s)
    else:
        with Path(path).open("x", encoding="utf-8") as f:
            f.write(s + "\n")


def string(item, field):
    value = item[field]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("非空字符串字段 " + field)
    return value


def index(rows, fields):
    if not isinstance(rows, list):
        raise ValueError("需要 JSON 数组")
    records = {}
    for item in rows:
        if not isinstance(item, dict) or set(item) != set(fields.split()):
            raise ValueError("行字段必须为 " + fields)
        for field in item:
            string(item, field)
        uid = item["id"]
        if uid in records:
            raise ValueError("重复编号 " + uid)
        records[uid] = item
    return records


def bank():
    blind = read(ROOT / "blind.json")
    keys = read(ROOT / "key.json")
    if set(blind) != {"set_id", "instructions", "cases"} or blind["set_id"] != keys["set_id"]:
        raise ValueError("题库版本或盲题字段异常")
    cases = index(blind["cases"], "id facts candidate")
    answers = index(keys["answers"], "id expected topic rationale source location")
    if cases.keys() != answers.keys() or len(cases) != 14:
        raise ValueError("题号或数量不符")
    if any(a["expected"] not in ("keep", "revise") for a in answers.values()):
        raise ValueError("不支持的标准答案")
    if sum(a["expected"] == "revise" for a in answers.values()) != 8:
        raise ValueError("错误与对照数量不符")
    return blind, answers


def ratio(n, d):
    return dict(n=n, d=d, fraction=round(n/d, 4) if d else None)


def score(submitted):
    blind, answers = bank()
    replies = index(submitted, "id verdict reason")
    if replies.keys() - answers.keys():
        raise ValueError("存在未知编号")
    detail = []
    stats = dict(hit=0, miss=0, false_alarm=0, correct_keep=0,
                 missing_error=0, missing_control=0, uncertain_error=0,
                 uncertain_control=0)
    for uid, key in answers.items():
        r = replies.get(uid)
        verdict = r["verdict"] if r else "missing"
        if r and verdict not in ("keep", "revise", "uncertain"):
            raise ValueError("无效判定 " + uid)
        error = key["expected"] == "revise"
        if verdict in ("missing", "uncertain"):
            state = verdict + ("_error" if error else "_control")
        elif verdict == "revise":
            state = "hit" if error else "false_alarm"
        else:
            state = "miss" if error else "correct_keep"
        stats[state] += 1
        detail.append(dict(id=uid, topic=key["topic"], expected=key["expected"],
                           verdict=verdict, status=state, reason=r["reason"] if r else None,
                           rubric=key["rationale"], source=key["source"], location=key["location"]))
    tp, fn, fp, tn = [stats[x] for x in ("hit", "miss", "false_alarm", "correct_keep")]
    errors = sum(k["expected"] == "revise" for k in answers.values())
    controls = len(answers) - errors
    decided = tp+fn+fp+tn
    return dict(set_id=blind["set_id"], task="classification_only",
                note="只评分是否修改。理由和改法须由主编另核。缺答和待核单列。仅全部明确作答时比较完整成绩。",
                complete=decided == len(answers), counts=stats, metrics=dict(
                    submitted=ratio(len(replies), len(answers)),
                    decided=ratio(decided, len(answers)),
                    detection_all_errors=ratio(tp, errors),
                    misses_decided_errors=ratio(fn, tp+fn),
                    false_alarm_all_controls=ratio(fp, controls),
                    false_alarm_decided_controls=ratio(fp, fp+tn),
                    errors_decided=ratio(fn+fp, decided),
                    correct_all_cases=ratio(tp+tn, len(answers))),
                detail=detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    sub.add_parser("export").add_argument("output")
    p = sub.add_parser("score")
    p.add_argument("responses")
    p.add_argument("--output")
    opt = parser.parse_args()
    try:
        if opt.command == "check":
            blind, _ = bank()
            emit(dict(set_id=blind["set_id"], structure_only=True, cases=len(blind["cases"]),
                      note="仅核题库结构，不代表真实审稿成绩。"))
        elif opt.command == "export":
            emit(bank()[0], opt.output)
        else:
            emit(score(read(opt.responses)), opt.output)
    except (KeyError, ValueError, TypeError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
