"""Summarize human-reviewed outline mappings, never grade documents by text similarity."""
import argparse
import csv
import json
from datetime import date
from pathlib import Path

GRADES = "HPBNU"  # strongest supported match first, U means unverified
COLUMNS = ("review", "unit", "grade", "location", "reason")
LEDGER = ("review", "scope", "title", "version", "source", "checked", "body",
          "ending", "status", "notes")
TYPES = ("文献", "范围", "机制", "证据", "应用")
# Next checks only. Topic selection requires a separate editorial decision.
ACTION = {
    "高": {"高": "核实整篇新增判断", "中": "定位与先例的实质差别", "低": "检查核心问题是否已答"},
    "中": {"高": "比较独立证据与替代题", "中": "检验去掉最强章节后的价值", "低": "先补实质增量再评"},
    "低": {"高": "核对检索范围与证据厚度", "中": "明确读者可作的新判断", "低": "检查选题价值"},
}


def assess(summary, report):
    """Apply editorial guidance to two independently supplied, justified judgments."""
    def require_fields(record, fields):
        if not isinstance(record, dict):
            raise ValueError("Expected a JSON object for each assessment")
        for key in fields:
            if not isinstance(record.get(key), str) or not record[key].strip():
                raise ValueError(f"Required assessment field: {key}")

    require_fields(report, ("稿件", "范围", "重合程度", "重合依据", "学术增量", "增量依据",
                            "最强反例", "改判条件"))
    overlap, gain = report["重合程度"], report["学术增量"]
    items = report.get("五种增量")
    if not isinstance(items, dict) or set(items) != set(TYPES):
        raise ValueError("Expected exactly these contribution types: " + ",".join(TYPES))
    for name, item in items.items():
        require_fields(item, ("等级", "状态", "位置", "先例", "新增", "依据", "边界"))
    levels = [overlap, gain] + [row["等级"] for row in items.values()]
    if any(x not in (*ACTION, "待核") for x in levels):
        raise ValueError("Grades must be 高、中、低 or 待核")
    open_questions = report.get("未决")
    if not isinstance(open_questions, list) or any(
            not isinstance(s, str) or not s.strip() for s in open_questions):
        raise ValueError("未决 must be a list of non-empty strings")
    scope = summary["scope_status"]
    if scope == "pending":
        return {"状态": "全文待核", "重合程度": "待核", "学术增量": "待核",
                "建议": "缺可核核心比较。可报告局部线索并补原文，不推断整体增量。"}
    if "待核" in (overlap, gain):
        return {**report, "状态": "整体待核", "建议": "先核实决定整体等级的证据"}
    partial = bool(open_questions or "待核" in levels or scope == "provisional")
    state = "暂评" if partial else ("核心已评" if scope == "core_only" else "已评")
    note = {"full": "本轮已核范围", "core_only": "仅限核心比较，辅助问题另列",
            "provisional": "仅限可核部分，补齐核心证据后重评"}[scope]
    return {**report, "状态": state, "适用范围": note, "建议": ACTION[overlap][gain]}


def read_fulltexts(stream):
    """Validate the editor's reading records, not the documents themselves."""
    rows = csv.DictReader(stream, strict=True)
    if sorted(rows.fieldnames or []) != sorted(LEDGER):
        raise ValueError("Expected fulltext columns: " + ",".join(LEDGER))
    papers = {}
    for raw in rows:
        if None in raw or None in raw.values():
            raise ValueError(f"Fulltexts line {rows.line_num}: missing or extra field")
        r = {k: v.strip() for k, v in raw.items()}
        key = r["review"].casefold()
        if not key or key in papers or not r["title"] or not r["notes"]:
            raise ValueError(f"Fulltexts line {rows.line_num}: duplicate ID or missing ID/title/notes")
        if r["scope"] not in ("core", "targeted") or r["status"] not in ("read", "limited", "pending"):
            raise ValueError(f"{key}: invalid scope or reading status")
        if r["status"] != "pending":
            if r["version"] not in ("published", "accepted") or not all(
                    r[k] for k in ("source", "body", "ending")):
                raise ValueError(f"{key}: full text version, source and both locations required")
            date.fromisoformat(r["checked"])
        papers[key] = r
    if not papers:
        raise ValueError("No fulltext records")
    return papers


def tally(values, report_fractions):
    items = list(values)
    counts = {key: items.count(key) for key in GRADES}
    result = {"units": len(items), "counts": counts}
    if report_fractions and counts["U"] == 0:
        result["direct"] = f"{counts['H']}/{len(items)}"
        result["at_least_partial"] = f"{counts['H'] + counts['P']}/{len(items)}"
    return result


def summarize(stream, units, fulltexts):
    ledger = read_fulltexts(fulltexts)
    if not units or any(not x.strip() for x in units) or len(set(units)) != len(units):
        raise ValueError("Provide the fixed list of unique, non-empty outline unit IDs")
    rows = csv.DictReader(stream, strict=True)
    if not rows.fieldnames or sorted(rows.fieldnames) != sorted(COLUMNS):
        raise ValueError("Expected CSV columns: " + ",".join(COLUMNS))
    groups = {}
    for row in rows:
        if None in row or any(not (row[k] or "").strip() for k in COLUMNS):
            raise ValueError(f"Line {rows.line_num}: incomplete or extra field")
        paper, unit, grade = (row[k].strip() for k in COLUMNS[:3])
        paper = paper.casefold()
        if paper not in ledger or ledger[paper]["scope"] != "core":
            raise ValueError(f"{paper}: missing from core review list")
        if ledger[paper]["status"] == "pending" and grade != "U":
            raise ValueError(f"{paper}: full text not read, only U is allowed")
        if unit not in units or grade not in list(GRADES):
            raise ValueError(f"Line {rows.line_num}: unknown unit or grade")
        col = groups.setdefault(paper, {})
        if unit in col:
            raise ValueError(f"Line {rows.line_num}: duplicate {paper} / {unit}")
        col[unit] = grade
    issues = {p: {"scope": r["scope"], "status": r["status"], "reason": r["notes"]}
              for p, r in ledger.items() if r["status"] != "read"}
    omitted = [p for p, r in ledger.items() if r["scope"] == "core" and p not in groups]
    if omitted:
        raise ValueError(f"Missing core reviews: {omitted}. Use U for unread reviews.")
    if not groups:  # Targeted-only checks have no denominator.
        return {"fulltext_records": len(ledger), "pending_checks": issues,
                "scope_status": "pending", "core_fractions": None,
                "fractions_available": False, "per_review": {}, "highest_confirmed": {},
                "across_reviews": None, "unresolved": []}
    for key, col in groups.items():
        missing = [u for u in units if u not in col]
        if missing:
            raise ValueError(f"{key}: missing {missing}. Use U for unavailable evidence.")
        if ledger[key]["status"] == "limited" and "U" not in col.values():
            raise ValueError(f"{key}: mark unresolved evidence U")
        if ledger[key]["status"] == "read" and "U" in col.values():
            raise ValueError(f"{key}: U requires limited or pending status in fulltext records")
    combined, gaps = {}, []
    for unit in units:
        marks = [col[unit] for col in groups.values()]
        for name, col in groups.items():
            if col[unit] == "U":
                gaps.append([name, unit])
        best = min(marks, key=GRADES.index)
        # Unknowns cannot erase a known match or convert missing evidence to no overlap.
        combined[unit] = "U" if "U" in marks and best in ("B", "N") else best
    # Targeted checks have no units in the core comparison matrix. Never
    # silently extrapolate its counts to missing or supplementary material.
    if gaps:
        status = ("provisional" if any(g != "U" for col in groups.values()
                                       for g in col.values()) else "pending")
    else:
        status = "core_only" if issues else "full"
    ready = status == "full"
    core_fractions = None
    if status == "core_only":
        core_fractions = {"scope": "core", "reviews": sorted(groups),
                          "across_reviews": tally(combined.values(), True),
                          "per_review": {p: tally(c.values(), True) for p, c in groups.items()}}
    union = tally(combined.values(), ready)
    return {"fulltext_records": len(ledger), "pending_checks": issues,
            "fractions_available": ready, "scope_status": status, "core_fractions": core_fractions,
            "per_review": {p: tally(c.values(), ready) for p, c in groups.items()},
            "highest_confirmed": combined, "across_reviews": union, "unresolved": gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--fulltexts", type=Path, required=True,
                        help="Reading ledger for all core and targeted neighboring reviews")
    parser.add_argument("--units", required=True, nargs="+")
    parser.add_argument("--assessment", type=Path,
                        help="Editorial JSON with both judgments and five contribution records")
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as source, \
                args.fulltexts.open(encoding="utf-8-sig", newline="") as ledger:
            result = summarize(source, args.units, ledger)
        if args.assessment:
            with args.assessment.open(encoding="utf-8-sig") as assessment:
                result["assessment"] = assess(result, json.load(assessment))
            result["assessment"]["用途"] = "仅供比选，立项由主编另行裁决"
            if result["assessment"]["状态"] != "已评":
                result["fractions_available"] = False
                if result["assessment"]["状态"] != "核心已评":
                    result["core_fractions"] = None
                for record in [*result["per_review"].values(), result["across_reviews"]]:
                    if record:
                        record.pop("direct", None)
                        record.pop("at_least_partial", None)
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
