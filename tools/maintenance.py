#!/usr/bin/env python3
"""Opportunistic maintenance check for Muse Adaptive Learning.

The agent calls this during chat or after a finished work segment.
It answers one cheap question: is curator/session-review maintenance due?
No LLM, no background process, no network.
"""
import argparse
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger import connect  # noqa: E402


def parse_time(value, required=False):
    if not value:
        if required:
            raise SystemExit("invalid timestamp: empty")
        return None
    text = value.strip().split("|", 1)[0].replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise SystemExit(f"invalid timestamp: {value}")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def get_state(conn, key):
    row = conn.execute("SELECT value FROM state WHERE key = ?", (key,)).fetchone()
    return row[0] if row else ""


def set_state(conn, key, value):
    cur = conn.execute(
        "UPDATE state SET value = ?, updated_at = datetime('now') WHERE key = ?",
        (value, key))
    if cur.rowcount == 0:
        conn.execute(
            "INSERT INTO state (key, value, updated_at) VALUES (?, ?, datetime('now'))",
            (key, value))


def cmd_check(args):
    if args.interval_days < 1:
        print("interval-days must be at least 1", file=sys.stderr)
        return 2
    now = parse_time(args.now) or datetime.now(timezone.utc)
    if not Path(args.db).expanduser().exists():
        print(json.dumps({"due": True, "interval_days": args.interval_days,
                          "last_curator_at": None,
                          "weekly_review_watermark": None,
                          "next_due_at": now.isoformat(),
                          "claimed_until": None,
                          "action": "initialise ledger, then run maintenance"}, indent=2))
        return 0
    conn = connect(args.db)
    last_curator = parse_time(get_state(conn, "last_curator_at"))
    watermark = get_state(conn, "weekly-review")
    claimed_until = parse_time(get_state(conn, "maintenance_claim_until"))
    claimed = claimed_until is not None and claimed_until > now
    due = (last_curator is None or now - last_curator >= timedelta(days=args.interval_days)) and not claimed
    result = {
        "due": due,
        "interval_days": args.interval_days,
        "last_curator_at": last_curator.isoformat() if last_curator else None,
        "weekly_review_watermark": watermark or None,
        "next_due_at": (
            (last_curator + timedelta(days=args.interval_days)).isoformat()
            if last_curator else now.isoformat()
        ),
        "claimed_until": claimed_until.isoformat() if claimed else None,
        "action": (
            "run session-review, independent-verify, skill-curator, "
            "update ledger, then mark-done"
            if due else "nothing"
        ),
    }
    print(json.dumps(result, indent=2))
    return 0


def cmd_claim(args):
    if args.minutes < 1:
        print("minutes must be at least 1", file=sys.stderr)
        return 2
    now = parse_time(args.now) or datetime.now(timezone.utc)
    conn = connect(args.db)
    conn.execute("BEGIN IMMEDIATE")
    claimed_until = parse_time(get_state(conn, "maintenance_claim_until"))
    if claimed_until is not None and claimed_until > now:
        conn.rollback()
        print(json.dumps({"claimed": False, "claimed_until": claimed_until.isoformat()}, indent=2))
        return 3
    until = now + timedelta(minutes=args.minutes)
    token = uuid.uuid4().hex
    set_state(conn, "maintenance_claim_until", until.isoformat())
    set_state(conn, "maintenance_claim_owner", token)
    conn.commit()
    print(json.dumps({"claimed": True, "claimed_until": until.isoformat(),
                      "owner_token": token}, indent=2))
    return 0


def cmd_mark_done(args):
    conn = connect(args.db)
    conn.execute("BEGIN IMMEDIATE")
    now = parse_time(args.now) or datetime.now(timezone.utc)
    stamp = now.isoformat()
    existing = get_state(conn, "weekly-review")
    existing_time = parse_time(existing) if existing else None
    if args.watermark:
        watermark_time = parse_time(args.watermark, required=True)
        if existing_time is not None and watermark_time < existing_time:
            print("watermark cannot move backwards", file=sys.stderr)
            return 2
        watermark = args.watermark
        if args.source_range and "|" not in watermark:
            watermark = f"{watermark}|{args.source_range}"
    elif args.source_range:
        watermark = f"{stamp}|{args.source_range}"
    else:
        watermark = existing or stamp
    set_state(conn, "last_curator_at", stamp)
    set_state(conn, "weekly-review", watermark)
    owner = get_state(conn, "maintenance_claim_owner")
    if owner and args.owner_token != owner:
        print("maintenance claim is owned by another run", file=sys.stderr)
        return 3
    set_state(conn, "maintenance_claim_until", "")
    set_state(conn, "maintenance_claim_owner", "")
    conn.commit()
    print(json.dumps({
        "last_curator_at": stamp,
        "weekly_review_watermark": watermark,
    }, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Opportunistic Muse Adaptive Learning maintenance")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="check whether maintenance is due")
    p.add_argument("--db", required=True)
    p.add_argument("--interval-days", type=int, default=7)
    p.add_argument("--now", default="")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("mark-done", help="record completed maintenance")
    p.add_argument("--db", required=True)
    p.add_argument("--now", default="")
    p.add_argument("--watermark", default="")
    p.add_argument("--source-range", default="")
    p.add_argument("--owner-token", default="")
    p.set_defaults(func=cmd_mark_done)

    p = sub.add_parser("claim", help="claim maintenance to prevent duplicate runs")
    p.add_argument("--db", required=True)
    p.add_argument("--now", default="")
    p.add_argument("--minutes", type=int, default=120)
    p.set_defaults(func=cmd_claim)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
