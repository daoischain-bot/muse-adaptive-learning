#!/usr/bin/env python3
"""Read-only health check for Muse Adaptive Learning.

Structural failures exit nonzero. Duplicate method headings and stale
entries are warnings: they need curation, not a broken install.
"""
import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=str(ROOT))
    ap.add_argument("--methods", default=str(Path.home() / "memory" / "methods.md"))
    ap.add_argument("--db", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--stale-days", type=int, default=90)
    ap.add_argument("--strict", action="store_true",
                    help="missing ledger/config are failures; by default they "
                         "are warnings because a partial install may be "
                         "legitimate. Explicitly passed missing paths "
                         "always fail.")
    args = ap.parse_args()
    repo = Path(args.repo)
    failures, warnings = [], []

    skills = sorted((repo / "skills").glob("*/SKILL.md"))
    if len(skills) != 6:
        failures.append(f"expected 6 skills, found {len(skills)}")
    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        lines = text.splitlines()
        frontmatter = []
        if lines and lines[0] == "---" and "---" in lines[1:]:
            frontmatter = lines[1:lines.index("---", 1)]
        keys = [line.split(":", 1)[0].strip() for line in frontmatter
                if line and not line[0].isspace() and ":" in line
                and not line.startswith("#")]
        for key, n in Counter(keys).items():
            if n > 1:
                failures.append(f"duplicate frontmatter key {key}: {skill}")
        if not any(line == f"name: {skill.parent.name}" for line in frontmatter):
            failures.append(f"bad frontmatter: {skill}")
        if not any(line.startswith("description: Use when") for line in frontmatter):
            failures.append(f"description must start Use when: {skill}")

    config_path = Path(args.config) if args.config else repo / "config.json"
    config = {}
    if not config_path.exists():
        if args.config or args.strict:
            failures.append(f"config not found: {config_path}")
        else:
            warnings.append(f"config not found: {config_path}")
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            failures.append(f"config does not parse: {config_path}: {exc}")

    db_path = Path(args.db) if args.db else Path(config.get("ledger_path", repo / "skill-usage.db"))
    if db_path.exists():
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                failures.append(f"ledger integrity: {integrity}")
            count = conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
            print(f"ledger entries: {count}")
            cols = {r[1] for r in conn.execute("PRAGMA table_info(entries)")}
            if {"status", "before_hash", "after_hash", "snapshot_path"} <= cols:
                unaudited = conn.execute(
                    "SELECT COUNT(*) FROM entries WHERE status='verified' "
                    "AND (before_hash='' OR before_hash IS NULL "
                    "OR after_hash='' OR after_hash IS NULL "
                    "OR snapshot_path='' OR snapshot_path IS NULL "
                    "OR snapshot_path NOT LIKE '/%') "
                    "AND evidence NOT LIKE '%created new%'").fetchone()[0]
                if unaudited:
                    msg = f"verified entries missing audit fields: {unaudited}"
                    (failures if args.strict else warnings).append(msg)
        except sqlite3.Error as exc:
            failures.append(f"ledger unreadable: {exc}")
        finally:
            conn.close()
    elif args.db or args.strict:
        failures.append(f"ledger not found: {db_path}")
    else:
        warnings.append(f"ledger not found: {db_path}")

    methods = Path(args.methods)
    if methods.exists():
        text = methods.read_text(encoding="utf-8")
        headings = re.findall(r"^#{2,3} (.+)$", text, re.M)
        normalized = [" ".join(h.split()).casefold() for h in headings]
        display = {}
        for heading, key in zip(headings, normalized):
            display.setdefault(key, heading.strip())
        for key, n in Counter(normalized).items():
            if n > 1:
                warnings.append(f"duplicate method heading x{n}: {display[key]}")
        for stamp in re.findall(r"\**Last updated\**:\s*\**(\d{4}-\d{2}-\d{2})", text):
            try:
                age = (date.today() - date.fromisoformat(stamp)).days
            except ValueError:
                continue
            if age > args.stale_days:
                warnings.append(f"stale method entry {stamp} ({age}d)")
        print(f"method headings: {len(headings)}")
    elif args.methods != str(Path.home() / "memory" / "methods.md") or args.strict:
        failures.append(f"methods file not found: {methods}")
    else:
        warnings.append(f"methods file not found: {methods}")

    for warning in warnings:
        print(f"warning: {warning}")
    for failure in failures:
        print(f"failure: {failure}")
    print(f"doctor: {len(failures)} failures, {len(warnings)} warnings")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
