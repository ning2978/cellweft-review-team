"""Offline asset search, checks and credit export. Python 3.10+ standard library."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

KIT = Path(__file__).resolve().parent


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def local(base: Path, name: str) -> Path:
    path = (base / name).resolve(strict=True)
    if not path.is_relative_to(base):
        raise ValueError(f"Outside asset directory: {name}")
    return path


def load_index():
    lock = json.loads((KIT.parent / "V2.lock.json").read_text("utf-8"))
    root = local(KIT, "library")
    data = local(root, "index.json").read_bytes()
    if lock["kit"] != KIT.name or sha256(data) != lock["index_sha256"]:
        raise ValueError("Index or kit mismatch")
    records = json.loads(data)
    by_id = {row["id"]: row for row in records}
    if not records or len(records) != len(by_id) or len(records) != lock["count"]:
        raise ValueError("Unexpected asset count or duplicate ID")
    return root, lock, by_id


def select(ids, root, lock, by_id):
    assets = []
    for key in dict.fromkeys(ids):
        row = by_id[key]
        if not all(row.get(k) for k in ("author", "source", "license", "attribution")):
            raise ValueError(f"Check credits: {key}")
        if sha256(local(root, row["file"]).read_bytes()) != row["sha256"]:
            raise ValueError(f"Digest mismatch: {key}")
        rel = f"resources/{KIT.name}/library/" + row["file"]
        assets.append(dict(row, project_file=rel))
    if not assets:
        raise ValueError("Supply at least one asset ID")
    return {"kit": lock["kit"], "index_sha256": lock["index_sha256"], "assets": assets}


def matches(row, options):
    category = options.category
    if category and not (row["category"] + "/").startswith(category + "/"):
        return False
    for flag, key in [("source", "source"), ("provider", "source"), ("subject", "name"),
                      ("license", "license"), ("style", "tags")]:
        value = getattr(options, flag)
        if value and value.casefold() not in str(row[key]).casefold():
            return False
    words = [row[k] for k in ("id", "zh", "name", "category", "source", "author", "license")]
    fields = " ".join(words + row["tags"]).casefold()
    return all(term in fields for term in " ".join(options.query).casefold().split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    search = commands.add_parser("search")
    search.add_argument("query", nargs="*")
    for flag in ("category", "source", "license", "provider", "style", "subject"):
        search.add_argument("--" + flag)
    search.add_argument("--max", type=int)
    search.add_argument("--ids-only", action="store_true")
    for cmd in ("credit", "select", "attribution"):
        sub = commands.add_parser(cmd)
        sub.add_argument("items", nargs="*")
        sub.add_argument("--ids", help="Comma-separated IDs")
        sub.add_argument("--output", type=Path, help="Write to a new file")
    args = parser.parse_args()
    root, lock, by_id = load_index()
    if args.command == "search":
        rows = [row for row in by_id.values() if matches(row, args)][:args.max]
        if args.ids_only:
            print(",".join(row["id"] for row in rows))
        else:
            for row in rows:
                print(*(row[k] for k in ("id", "zh", "author", "license", "file")), sep="\t")
        return
    if args.command == "check":
        checked = select(by_id, root, lock, by_id)["assets"]
        print("Verified", len(checked), "assets,", sum(r["file"].endswith(".svg") for r in checked), "SVG")
        return
    ids = args.items + ([k.strip() for k in args.ids.split(",")] if args.ids else [])
    result = select(ids, root, lock, by_id)
    if args.command == "select":
        out = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        out = "\n".join(row["attribution"] for row in result["assets"])
    if args.output:
        with args.output.open("x", encoding="utf-8") as handle:
            print(out, file=handle)
    else:
        print(out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(f"Asset error: {error}")
