#!/usr/bin/env python3
"""Muse Adaptive Learning ledger. Standard library only, no dependencies.

A SQLite store for proposals, verdicts, installs, archives, methods,
usage outcomes, review watermarks, and rollback references.

Never store secrets, tokens, passwords, session cookies, or other
users' real data in it. A ledger row holds evidence references and
proof capsules, not credentials.

Examples:
  python3 tools/ledger.py init --db skill-usage.db
  python3 tools/ledger.py add --db skill-usage.db --id deploy-staging \
      --title "Deploy staging: run migrate before restart" --kind skill \
      --status verified --confidence 4 --verdict verified \
      --author review-agent --verified-by verify-agent \
      --target-path skills/deploy/SKILL.md --source-session chat-123 \
      --evidence "verifier re-ran the proof unchanged"
  python3 tools/ledger.py use --db skill-usage.db --id deploy-staging --outcome success
  python3 tools/ledger.py watermark get --db skill-usage.db --key weekly-review
  python3 tools/ledger.py watermark set --db skill-usage.db --key weekly-review \
      --value 2026-12-13T20:55:00+07:00
"""
import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path
import sys

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'proposed',
    confidence INTEGER NOT NULL DEFAULT 0,
    verdict TEXT,
    author TEXT,
    verified_by TEXT,
    evidence TEXT,
    target_path TEXT,
    before_hash TEXT,
    after_hash TEXT,
    source_session TEXT,
    fingerprint TEXT,
    snapshot_path TEXT,
    use_count INTEGER NOT NULL DEFAULT 0,
    success_count INTEGER NOT NULL DEFAULT 0,
    failure_count INTEGER NOT NULL DEFAULT 0,
    last_used_at TEXT,
    last_failed_at TEXT,
    managed INTEGER NOT NULL DEFAULT 0,
    pinned INTEGER NOT NULL DEFAULT 0,
    scheduled INTEGER NOT NULL DEFAULT 0,
    archive_path TEXT,
    original_path TEXT,
    installed_at TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT DEFAULT (datetime('now'))
);
"""

MIGRATIONS = {
    "title": "TEXT NOT NULL DEFAULT ''",
    "kind": "TEXT NOT NULL DEFAULT 'skill'",
    "status": "TEXT NOT NULL DEFAULT 'proposed'",
    "confidence": "INTEGER NOT NULL DEFAULT 0",
    "verdict": "TEXT",
    "evidence": "TEXT",
    "use_count": "INTEGER NOT NULL DEFAULT 0",
    "last_used_at": "TEXT",
    "created_at": "TEXT",
    "author": "TEXT",
    "verified_by": "TEXT",
    "target_path": "TEXT",
    "before_hash": "TEXT",
    "after_hash": "TEXT",
    "source_session": "TEXT",
    "fingerprint": "TEXT",
    "snapshot_path": "TEXT",
    "success_count": "INTEGER NOT NULL DEFAULT 0",
    "failure_count": "INTEGER NOT NULL DEFAULT 0",
    "last_failed_at": "TEXT",
    "updated_at": "TEXT",
    "managed": "INTEGER NOT NULL DEFAULT 0",
    "pinned": "INTEGER NOT NULL DEFAULT 0",
    "scheduled": "INTEGER NOT NULL DEFAULT 0",
    "archive_path": "TEXT",
    "original_path": "TEXT",
    "installed_at": "TEXT",
}

KINDS = {"skill", "memory", "method", "support-file"}
STATUSES = {"proposed", "verified", "candidate", "rejected", "blocked",
            "installed", "archived", "restored"}
VERDICTS = {"verified", "candidate", "rejected", "blocked", None}


def connect(db):
    parent = Path(db).expanduser().parent
    if str(parent) and not parent.exists():
        raise SystemExit(f"ledger directory does not exist: {parent}")
    conn = sqlite3.connect(str(Path(db).expanduser()))
    conn.executescript(SCHEMA)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(entries)")]
    for column, definition in MIGRATIONS.items():
        if column not in cols:
            conn.execute(f"ALTER TABLE entries ADD COLUMN {column} {definition}")
    state_cols = [r[1] for r in conn.execute("PRAGMA table_info(state)")]
    if "key" not in state_cols:
        conn.execute("ALTER TABLE state ADD COLUMN key TEXT")
        if "name" in state_cols:
            conn.execute("UPDATE state SET key = name WHERE key IS NULL")
    if "value" not in state_cols:
        conn.execute("ALTER TABLE state ADD COLUMN value TEXT NOT NULL DEFAULT ''")
    if "updated_at" not in state_cols:
        conn.execute("ALTER TABLE state ADD COLUMN updated_at TEXT")
    conn.execute(
        "DELETE FROM state WHERE key IS NOT NULL AND rowid NOT IN "
        "(SELECT rowid FROM state s WHERE key IS NOT NULL AND rowid = "
        "(SELECT rowid FROM state WHERE key = s.key "
        "ORDER BY COALESCE(updated_at, '') DESC, rowid DESC LIMIT 1))")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_state_key ON state(key)")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_entries_fingerprint "
        "ON entries(fingerprint)")
    conn.commit()
    return conn


def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def fingerprint(kind, title, target_path):
    basis = "|".join([kind, normalize(title), normalize(target_path)])
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()


def cmd_init(args):
    connect(args.db)
    print(f"initialised {args.db}")
    return 0


def cmd_add(args):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}", args.id):
        print("invalid id: use letters, numbers, dot, underscore, or hyphen", file=sys.stderr)
        return 2
    if args.kind not in KINDS:
        print(f"bad kind: {args.kind}", file=sys.stderr)
        return 2
    if args.status not in STATUSES:
        print(f"bad status: {args.status}", file=sys.stderr)
        return 2
    if args.verdict not in VERDICTS:
        print(f"bad verdict: {args.verdict}", file=sys.stderr)
        return 2
    if not 0 <= args.confidence <= 5:
        print("confidence must be 0-5", file=sys.stderr)
        return 2
    allowed = {
        "proposed": {None, "candidate"},
        "verified": {"verified"},
        "candidate": {"candidate"},
        "rejected": {"rejected"},
        "blocked": {"blocked"},
        "installed": {None, "verified"},
        "archived": {None, "verified"},
        "restored": {None, "verified"},
    }
    if args.verdict not in allowed[args.status]:
        print(f"invalid status/verdict combination: {args.status}/{args.verdict}", file=sys.stderr)
        return 2
    if (args.verdict == "verified" or args.status == "verified") and args.confidence < 4:
        print("verified entries require confidence 4 or 5", file=sys.stderr)
        return 2
    if args.verdict == "verified" or args.status == "verified":
        if not args.verified_by:
            print("refused: verified entries need --verified-by "
                  "with a separate verifier identity", file=sys.stderr)
            return 2
        if normalize(args.verified_by) == normalize(args.author):
            print("refused: verified entries cannot be self-certified: "
                  "--verified-by must differ from --author", file=sys.stderr)
            return 2

    fp = args.fingerprint or fingerprint(args.kind, args.title, args.target_path)
    conn = connect(args.db)
    conn.execute("BEGIN IMMEDIATE")
    duplicate = conn.execute(
        "SELECT id FROM entries WHERE fingerprint = ? AND id != ?",
        (fp, args.id),
    ).fetchone()
    if duplicate and not args.allow_duplicate:
        print(f"duplicate fingerprint: already recorded as {duplicate[0]}",
              file=sys.stderr)
        return 3

    conn.row_factory = sqlite3.Row
    existing = conn.execute(
        "SELECT * FROM entries WHERE id = ?", (args.id,)).fetchone()
    def keep(value, field):
        return value if value not in ("", None) else (existing[field] if existing else value)
    args.author = keep(args.author if args.author != "author" else "", "author") or "author"
    args.verified_by = keep(args.verified_by, "verified_by")
    args.evidence = keep(args.evidence, "evidence")
    args.target_path = keep(args.target_path, "target_path")
    args.before_hash = keep(args.before_hash, "before_hash")
    args.after_hash = keep(args.after_hash, "after_hash")
    args.source_session = keep(args.source_session, "source_session")
    args.snapshot_path = keep(args.snapshot_path, "snapshot_path")
    args.archive_path = keep(args.archive_path, "archive_path")
    args.original_path = keep(args.original_path, "original_path")
    if existing and not args.managed:
        args.managed = bool(existing["managed"])
    if existing and not args.pinned:
        args.pinned = bool(existing["pinned"])
    if existing and not args.scheduled:
        args.scheduled = bool(existing["scheduled"])
    counts = (
        (existing["use_count"], existing["success_count"],
         existing["failure_count"], existing["last_used_at"],
         existing["last_failed_at"], existing["created_at"])
        if existing else (0, 0, 0, None, None, None))
    if not args.fingerprint:
        fp = fingerprint(args.kind, args.title, args.target_path)
    duplicate = conn.execute(
        "SELECT id FROM entries WHERE fingerprint = ? AND id != ?",
        (fp, args.id)).fetchone()
    if duplicate and not args.allow_duplicate:
        print(f"duplicate fingerprint: already recorded as {duplicate[0]}", file=sys.stderr)
        return 3
    from datetime import datetime, timezone
    installed_at = existing["installed_at"] if existing else None
    if args.status == "installed" and not installed_at:
        installed_at = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT OR REPLACE INTO entries "
        "(id, title, kind, status, confidence, verdict, author, verified_by, "
        "evidence, target_path, before_hash, after_hash, source_session, "
        "fingerprint, snapshot_path, use_count, success_count, failure_count, "
        "last_used_at, last_failed_at, managed, pinned, scheduled, "
        "archive_path, original_path, installed_at, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
        "?, ?, ?, ?, ?, COALESCE(?, datetime('now')), "
        "COALESCE(?, datetime('now')), datetime('now'))",
        (args.id, args.title, args.kind, args.status, args.confidence,
         args.verdict, args.author, args.verified_by, args.evidence,
         args.target_path, args.before_hash, args.after_hash,
         args.source_session, fp, args.snapshot_path,
         counts[0], counts[1], counts[2], counts[3], counts[4],
         int(args.managed), int(args.pinned), int(args.scheduled),
         args.archive_path, args.original_path,
         installed_at, counts[5]),
    )
    conn.commit()
    print(f"stored {args.id} ({args.status}, confidence {args.confidence}, "
          f"fingerprint {fp[:12]})")
    return 0


def cmd_list(args):
    conn = connect(args.db)
    conn.row_factory = sqlite3.Row
    if args.json:
        query = "SELECT * FROM entries"
        params = []
        if args.status:
            query += " WHERE status = ?"; params.append(args.status)
        if args.kind:
            query += " AND kind = ?" if params else " WHERE kind = ?"; params.append(args.kind)
        print(json.dumps([dict(r) for r in conn.execute(query + " ORDER BY created_at", params)], indent=2))
        return 0
    query = "SELECT * FROM entries"
    params = []
    if args.status:
        query += " WHERE status = ?"
        params.append(args.status)
    if args.kind:
        query += " AND kind = ?" if params else " WHERE kind = ?"
        params.append(args.kind)
    query += " ORDER BY created_at"
    for row in conn.execute(query, params):
        total = row["success_count"] + row["failure_count"]
        rate = f"{row['success_count'] / total:.0%}" if total else "-"
        print(f"{row['id']} [{row['kind']}] {row['status']} "
              f"conf={row['confidence']} verdict={row['verdict'] or '-'} "
              f"author={row['author'] or '-'} "
              f"verified_by={row['verified_by'] or '-'} "
              f"managed={row['managed']} pinned={row['pinned']} "
              f"scheduled={row['scheduled']} archive={row['archive_path'] or '-'} "
              f"original={row['original_path'] or '-'} "
              f"uses={row['use_count']} success={row['success_count']} "
              f"failure={row['failure_count']} rate={rate} :: {row['title']}")
    return 0


def cmd_stats(args):
    conn = connect(args.db)
    total = conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    if args.json:
        print(json.dumps({
            "total": total,
            "by_status": dict(conn.execute("SELECT status, COUNT(*) FROM entries GROUP BY status")),
            "by_kind": dict(conn.execute("SELECT kind, COUNT(*) FROM entries GROUP BY kind")),
        }, indent=2))
        return 0
    print(f"total entries: {total}")
    for status, count in conn.execute(
            "SELECT status, COUNT(*) FROM entries GROUP BY status "
            "ORDER BY status"):
        print(f"  {status}: {count}")
    for kind, count in conn.execute(
            "SELECT kind, COUNT(*) FROM entries GROUP BY kind "
            "ORDER BY kind"):
        print(f"  {kind}: {count}")
    return 0


def cmd_export(args):
    conn = connect(args.db)
    conn.row_factory = sqlite3.Row
    payload = {
        "entries": [dict(r) for r in conn.execute(
            "SELECT * FROM entries ORDER BY created_at")],
        "state": {r["key"]: r["value"] for r in conn.execute(
            "SELECT key, value FROM state ORDER BY key")},
    }
    out_parent = Path(args.out).expanduser().parent
    if str(out_parent) and not out_parent.exists():
        print(f"export directory does not exist: {out_parent}", file=sys.stderr)
        return 2
    with open(Path(args.out).expanduser(), "w") as fh:
        json.dump(payload, fh, indent=2)
    print(f"exported {len(payload['entries'])} entries to {args.out}")
    return 0


def cmd_use(args):
    conn = connect(args.db)
    if args.outcome == "success":
        sql = ("UPDATE entries SET use_count = use_count + 1, "
               "success_count = success_count + 1, "
               "last_used_at = datetime('now'), updated_at = datetime('now') "
               "WHERE id = ?")
    elif args.outcome == "failure":
        sql = ("UPDATE entries SET use_count = use_count + 1, "
               "failure_count = failure_count + 1, "
               "last_used_at = datetime('now'), "
               "last_failed_at = datetime('now'), "
               "updated_at = datetime('now') WHERE id = ?")
    else:
        sql = ("UPDATE entries SET use_count = use_count + 1, "
               "last_used_at = datetime('now'), updated_at = datetime('now') "
               "WHERE id = ?")
    cur = conn.execute(sql, (args.id,))
    conn.commit()
    if cur.rowcount == 0:
        print(f"no entry: {args.id}", file=sys.stderr)
        return 2
    print(f"recorded {args.outcome} use of {args.id}")
    return 0


def cmd_watermark(args):
    conn = connect(args.db)
    if args.action == "get":
        row = conn.execute(
            "SELECT value FROM state WHERE key = ?", (args.key,)).fetchone()
        print(row[0] if row else "")
        return 0
    cur = conn.execute(
        "UPDATE state SET value = ?, updated_at = datetime('now') WHERE key = ?",
        (args.value, args.key))
    if cur.rowcount == 0:
        conn.execute(
            "INSERT INTO state (key, value, updated_at) VALUES (?, ?, datetime('now'))",
            (args.key, args.value))
    conn.commit()
    print(f"watermark {args.key} = {args.value}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Muse Adaptive Learning ledger")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create or migrate the ledger database")
    p.add_argument("--db", required=True)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("add", help="add or replace a ledger entry")
    p.add_argument("--db", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--kind", required=True, choices=sorted(KINDS))
    p.add_argument("--status", default="proposed", choices=sorted(STATUSES))
    p.add_argument("--confidence", type=int, default=0)
    p.add_argument("--verdict", default=None,
                   choices=["verified", "candidate", "rejected", "blocked"])
    p.add_argument("--author", default="author")
    p.add_argument("--verified-by", default=None)
    p.add_argument("--evidence", default="")
    p.add_argument("--target-path", default="")
    p.add_argument("--before-hash", default="")
    p.add_argument("--after-hash", default="")
    p.add_argument("--source-session", default="")
    p.add_argument("--fingerprint", default="")
    p.add_argument("--snapshot-path", default="")
    p.add_argument("--allow-duplicate", action="store_true")
    p.add_argument("--managed", action="store_true")
    p.add_argument("--pinned", action="store_true")
    p.add_argument("--scheduled", action="store_true")
    p.add_argument("--archive-path", default="")
    p.add_argument("--original-path", default="")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="list ledger entries")
    p.add_argument("--db", required=True)
    p.add_argument("--status", default=None, choices=sorted(STATUSES))
    p.add_argument("--kind", default=None, choices=sorted(KINDS))
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("stats", help="counts by status and kind")
    p.add_argument("--db", required=True)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("export", help="export entries and state as JSON")
    p.add_argument("--db", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("use", help="record one use and its outcome")
    p.add_argument("--db", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--outcome", default="unknown",
                   choices=["success", "failure", "unknown"])
    p.set_defaults(func=cmd_use)

    p = sub.add_parser("watermark", help="get or set a review watermark")
    p.add_argument("action", choices=["get", "set"])
    p.add_argument("--db", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--value", default="")
    p.set_defaults(func=cmd_watermark)

    args = parser.parse_args()
    if args.command == "watermark" and args.action == "set" and not args.value:
        parser.error("watermark set requires --value")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
