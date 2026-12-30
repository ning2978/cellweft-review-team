"""Local editorial triage. Never contacts providers or certifies publications."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def populated(row, *fields):
    return isinstance(row, dict) and all(isinstance(row.get(k), str) and row[k].strip()
                                         for k in fields)


def unique_keys(pairs):
    out = {}
    for key, val in pairs:
        require(key not in out, "JSON 重复字段 " + key)
        out[key] = val
    return out


def gate(doc, review, actual):
    if review["state"] != "received":
        return review["state"]
    for k in ("manuscript_id", "version", "scope", "sha256"):
        if doc[k] != review.get(k):
            return "mismatch_" + k
    if actual and actual != doc["sha256"]:
        return "mismatch_file"
    if review["origin"] == "internal":
        return "internal"
    if doc["case_type"] != "live":
        return "training"
    if review.get("authorized") is not True or not populated(review, "authorization_ref"):
        return "unauthorized"
    if review.get("api_key_used") is not False or review.get("paid_extra") is not False:
        return "cost_or_key_unverified"
    if not actual:
        return "file_unverified"
    if not populated(review, "job_id", "nonce", "model", "provider", "family",
                     "identity_ref", "receipt_ref", "received_on"):
        return "receipt_unverified"
    job = doc.get("jobs", {}).get(review["id"], {})
    if (not populated(job, "job_id", "nonce", "origin") or
            any(job[k] != review[k] for k in ("job_id", "nonce", "origin"))):
        return "job_mismatch"
    if (review.get("identity_verified") is not True or
            review.get("identity_source") not in ("provider_metadata", "platform_log") or
            review.get("non_gpt_verified") is not True or
            re.search(r"gpt|unknown|unverified|auto[-_ ]?select|不明|自动|未知",
                      " ".join(review[k] for k in ("family", "model")), re.I)):
        return "model_unverified"
    if review["origin"] == "probe":
        return "probe_only"
    return "external" if review.get("blind_verified") is True else "blind_unverified"


def action(item, reviewer):
    require(populated(item, "id", "claim_id", "issue_id", "location", "opinion", "reason"),
            "缺少意见编号、主张、问题编号、位置、原意见或裁决理由")
    level, ruling = item.get("level"), item.get("ruling")
    require(level in ("必改", "建议", "可选", "待核"), "无效等级")
    require(item.get("priority") in ("P0", "P1", "P2", "P3"), "无效优先级")
    require(ruling in ("采纳", "部分采纳", "保留", "误判", "待核"), "无效裁决")
    require(populated(item, "reopen_if"), "须给出重开条件")
    if level == "待核" or ruling == "待核":
        require(level == ruling and populated(item, "gap", "impact", "interim"),
                "待核须列缺口、影响、暂用表述")
        return "pending_evidence"
    require(populated(item, "evidence"), "裁决须附可定位依据")
    if level == "必改":
        require(ruling in ("采纳", "部分采纳") and populated(item, "impact", "acceptance"),
                "必改须有实质处理、后果和验收标准")
    if ruling in ("保留", "误判"):
        return "dismissed"
    if not item.get("revision"):
        return "revise" if level == "必改" else "optional"
    rev = item["revision"]
    require(populated(item, "acceptance") and populated(rev, "version", "before", "after")
            and rev["before"].strip() != rev["after"].strip()
            and type(rev.get("material")) is bool, "实改须记录验收标准、新版、前后内容与影响")
    check = rev.get("recheck", {})
    if (check.get("by") != reviewer or check.get("version") != rev["version"]
            or check.get("passed") is not True or not populated(check, "evidence")):
        return "original_recheck"
    if rev["material"]:
        reader = rev.get("reader", {})
        if (not populated(reader, "id", "retelling") or reader["id"] == reviewer or
                reader.get("blind") is not True or reader.get("passed") is not True or
                reader.get("version") != rev["version"]):
            return "fresh_reader"
    return "closed"


def assess(doc, actual=None):
    require(populated(doc, "manuscript_id", "version", "scope", "sha256") and
            re.fullmatch("[0-9a-f]{64}", doc["sha256"]), "缺少冻结稿标识或小写 SHA-256")
    require(doc.get("case_type") in ("training", "live"), "须区分 training / live")
    require(isinstance(doc.get("reviews"), list), "reviews 必须为列表")
    reviews, rows, issues, seen = [], [], {}, set()
    counts = {}
    active, verified = 0, 0
    receipts, jobs, nonces = set(), set(), set()
    for review in doc["reviews"]:
        require(populated(review, "id", "source") and review["id"] not in counts,
                "审稿来源缺失或回执号重复")
        require(review.get("origin") in ("internal", "external", "probe") and
                review.get("state") in ("received", "pending", "error"), "无效来源类型或状态")
        rid = review["id"]
        status = gate(doc, review, actual)
        if status in ("external", "probe_only"):
            for k, used in (("receipt_ref", receipts), ("job_id", jobs), ("nonce", nonces)):
                require(review[k] not in used, "外部回执重复 " + k)
                used.add(review[k])
        eligible = status in ("internal", "external")
        active += int(eligible)
        verified += int(status == "external")
        items = review.get("items")
        require(isinstance(items, list) and (review["state"] == "received" or not items),
                "items 须为列表，未收件或出错时应为空")
        reviews.append(dict({k: v for k, v in review.items() if k not in ("items", "nonce")},
                            gate=status, item_count=len(items)))
        counts[rid] = {} if eligible else None
        for item in items:
            if not eligible:
                rows.append(dict(review_id=rid, record=item, next_step="quarantined"))
                continue
            step = action(item, rid)
            if item.get("revision"):
                require(item["revision"]["version"] != doc["version"], "修订后须使用新版本")
            require((rid, item["id"]) not in seen, "同一回执内原意见号重复")
            seen.add((rid, item["id"]))
            row = dict(review_id=rid, record=item, next_step=step)
            rows.append(row)
            issues.setdefault((item["claim_id"], item["issue_id"]), []).append(row)
    open_items, pending, conflicts = [], [], []
    for (claim, key), group in issues.items():
        sources = {r["review_id"] for r in group}
        kpair = [claim, key]
        steps = {r["next_step"] for r in group}
        if len({(r["record"]["level"], r["record"]["ruling"]) for r in group}) > 1:
            conflicts.append(kpair)
            continue
        if "pending_evidence" in steps:
            pending.append(kpair)
        if steps & {"revise", "original_recheck", "fresh_reader"}:
            open_items.append(kpair)
        ruling = group[0]["record"]["ruling"]
        for rid in sources:
            score = counts[rid]
            score[ruling] = score.get(ruling, 0) + 1
            if len(sources) == 1 and ruling in ("采纳", "部分采纳"):
                score["独有采纳"] = score.get("独有采纳", 0) + 1
    rows.sort(key=lambda r: r["record"].get("priority", "P9"))
    return {"case_type": doc["case_type"], "frozen": {k: doc[k] for k in
            ("manuscript_id", "version", "scope", "sha256")}, "receipts": reviews,
            "verified_external": verified, "counts_by_receipt": counts, "records": rows,
            "conflicts": conflicts, "open": open_items, "pending": pending,
            "editorial_round": ("无可合并回执" if not active else
                "主编复核冲突" if conflicts else "局部修改或复测" if open_items else
                "待核项单列，其他部分可结束" if pending else "本轮可结束"),
            "submission": "未判断，作者终审"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--file", type=Path, help="冻结送审文件，用于本地核对摘要")
    args = parser.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        digest = hashlib.sha256(args.file.read_bytes()).hexdigest() if args.file else None
        print(json.dumps(assess(data, digest), ensure_ascii=False, indent=2))
    except (TypeError, KeyError, ValueError, AttributeError, OSError) as exc:
        parser.error(str(exc))
