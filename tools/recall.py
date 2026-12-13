#!/usr/bin/env python3
"""Read-only local recall over the method library and memory notes.

Deterministic, offline, methods-first fallback. It does not replace
memory search. Exact entity matches (backtick terms, paths, tags)
dominate recency decay. Archived/superseded entries are excluded
unless --include-archived is passed, and are then labelled.
No writes, no cache or index files.
"""
import argparse
import json
import math
import re
import sys
from datetime import date
from pathlib import Path

STOP = {"the", "a", "an", "and", "or", "to", "of", "in", "on", "for",
        "with", "is", "are", "use", "using", "when", "how", "what"}


def sections(text):
    parts = re.split(r"(?m)^(#{2,3}) (.+)$", text)
    out = []
    in_archived = False
    for i in range(1, len(parts), 3):
        level, heading, body = parts[i], parts[i + 1].strip(), parts[i + 2]
        if level == "##":
            in_archived = heading.lower() == "archived"
        if heading.lower() in {"method template", "pitfalls", "archived"}:
            continue
        status = "archived" if in_archived and level == "###" else "active"
        m = re.search(r"(?mi)^-?\s*\**Status\**:\s*\**(\w+)", body)
        if m:
            status = m.group(1).lower()
        stamp = None
        m = re.search(r"\**(?:Last updated|Date)\**:\s*\**(\d{4}-\d{2}-\d{2})", body)
        if m:
            try:
                stamp = date.fromisoformat(m.group(1))
            except ValueError:
                pass
        out.append({"heading": heading, "body": body, "status": status,
                    "date": stamp, "level": len(level)})
    return out


def entities(text):
    found = set(re.findall(r"`([^`]{2,60})`", text))
    found |= set(re.findall(r"(?<![\w/])#([A-Za-z][\w-]{1,40})", text))
    found |= set(re.findall(r"(?:~|/)[\w./-]{3,80}", text))
    return {e.strip().lower() for e in found if e.strip()}


def search(query, files, now, include_archived=False, limit=10):
    terms = [w for w in re.findall(r"[\w./-]+", query.lower())
             if w not in STOP and len(w) > 1]
    hits = []
    for path in files:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        file_date = None
        m = re.search(r"(\d{4}-\d{2}-\d{2})", path.name)
        if m:
            try:
                file_date = date.fromisoformat(m.group(1))
            except ValueError:
                pass
        for sec in sections(text):
            if sec["status"] in {"archived", "superseded"} and not include_archived:
                continue
            body_l = sec["body"].lower()
            head_l = sec["heading"].lower()
            ents = entities(sec["heading"] + "\n" + sec["body"])
            score = 0.0
            for term in terms:
                if term in ents:
                    score += 10.0
                if term in head_l:
                    score += 4.0
                score += min(body_l.count(term), 5) * 1.0
            if score <= 0:
                continue
            stamp = sec["date"] or file_date
            if stamp:
                age = max((now - stamp).days, 0)
                score += 2.0 * math.exp(-age / 180.0)
            if sec["status"] in {"archived", "superseded"}:
                score *= 0.25
            snippet = " ".join(sec["body"].split())[:240]
            hits.append({"heading": sec["heading"], "path": str(path),
                         "status": sec["status"], "score": round(score, 3),
                         "date": stamp.isoformat() if stamp else None,
                         "snippet": snippet})
    return sorted(hits, key=lambda h: -h["score"])[:limit]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query")
    ap.add_argument("--methods", default=str(Path.home() / "memory" / "methods.md"))
    ap.add_argument("--notes-dir", default=str(Path.home() / "memory"))
    ap.add_argument("--now", default=None, help="YYYY-MM-DD override for tests")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--include-archived", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    now = date.fromisoformat(args.now) if args.now else date.today()
    files = [Path(args.methods)]
    notes = Path(args.notes_dir)
    if notes.is_dir():
        files += sorted(notes.glob("*.md"))
    seen, unique = set(), []
    for f in files:
        if str(f) not in seen:
            seen.add(str(f)); unique.append(f)
    hits = search(args.query, unique, now, args.include_archived, args.limit)
    if args.json:
        print(json.dumps(hits, indent=2))
    else:
        for h in hits:
            print(f"{h['score']:.2f} [{h['status']}] {h['heading']} "
                  f"({h['path']}, {h['date'] or 'undated'})")
            print(f"  {h['snippet']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
