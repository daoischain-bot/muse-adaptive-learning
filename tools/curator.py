#!/usr/bin/env python3
"""Deterministic curator candidate report from the ledger."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger import connect  # noqa: E402
from maintenance import parse_time  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Curator candidate report")
    parser.add_argument("--db", required=True)
    parser.add_argument("--archive-dir", required=True)
    parser.add_argument("--now", default="")
    parser.add_argument("--stale-days", type=int, default=14)
    parser.add_argument("--archive-days", type=int, default=30)
    args = parser.parse_args()
    if args.stale_days < 1 or args.archive_days < args.stale_days:
        parser.error("archive-days must be at least stale-days, both positive")
    now = parse_time(args.now) or datetime.now(timezone.utc)
    conn = connect(args.db)
    conn.row_factory = __import__("sqlite3").Row
    rows = []
    for row in conn.execute(
            "SELECT * FROM entries WHERE kind='skill' AND managed=1 "
            "AND status='installed' ORDER BY id"):
        reference = parse_time(row["last_used_at"] or row["installed_at"] or row["created_at"])
        age_days = (now - reference).days if reference else None
        action = "keep"
        if row["pinned"] or row["scheduled"]:
            action = "skip-pinned-or-scheduled"
        elif age_days is not None and age_days >= args.archive_days:
            action = "archive-candidate"
        elif age_days is not None and age_days >= args.stale_days:
            action = "stale"
        rows.append({
            "id": row["id"],
            "age_days": age_days,
            "action": action,
            "archive_path": str(
                (Path(args.archive_dir).expanduser().resolve() /
                 f"{now:%Y-%m-%d}-{row['id'].replace('/', '_')}")),
            "original_path": row["target_path"],
        })
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
