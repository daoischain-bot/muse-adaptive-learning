#!/usr/bin/env python3
"""Snapshot and rollback helper for Muse Adaptive Learning.

Create a snapshot before applying a verified change. Restore it if the
change regresses behavior. Snapshots are plain file or directory copies
with a JSON manifest containing SHA-256 hashes.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    if path.is_file():
        h.update(path.read_bytes())
        return h.hexdigest()
    for child in sorted(p for p in path.rglob("*") if p.is_file()):
        h.update(str(child.relative_to(path)).encode("utf-8"))
        h.update(child.read_bytes())
    return h.hexdigest()


def cmd_create(args):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", args.id):
        print("invalid snapshot id: use letters, numbers, dot, underscore, or hyphen", file=sys.stderr)
        return 2
    raw_target = Path(args.target).expanduser()
    target = raw_target.resolve()
    store = Path(args.store).expanduser().resolve()
    if raw_target.is_symlink() or (target.is_dir() and any(p.is_symlink() for p in target.rglob("*"))):
        print("refusing snapshot containing symlinks", file=sys.stderr)
        return 2
    if not target.exists():
        print(f"target does not exist: {target}", file=sys.stderr)
        return 2
    if target.is_dir() and (store == target or target in store.parents):
        print("refusing snapshot store inside target directory", file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    snapshot = store / f"{stamp}-{args.id}"
    if snapshot.exists():
        print(f"snapshot already exists: {snapshot}", file=sys.stderr)
        return 2
    snapshot.mkdir(parents=True)
    payload = snapshot / "payload"
    if target.is_dir():
        shutil.copytree(target, payload)
        kind = "directory"
    else:
        shutil.copy2(target, payload)
        kind = "file"
    manifest = {
        "id": args.id,
        "created_at": stamp,
        "target": str(target),
        "kind": kind,
        "sha256": digest(target),
    }
    (snapshot / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(snapshot)
    return 0


def cmd_restore(args):
    snapshot = Path(args.snapshot).expanduser()
    manifest_path = snapshot / "manifest.json"
    payload = snapshot / "payload"
    if not manifest_path.exists() or not payload.exists():
        print(f"invalid snapshot: {snapshot}", file=sys.stderr)
        return 2
    try:
        manifest = json.loads(manifest_path.read_text())
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"invalid snapshot manifest: {exc}", file=sys.stderr)
        return 2
    if not {"id", "target", "kind", "sha256"}.issubset(manifest):
        print("invalid snapshot manifest: missing required fields", file=sys.stderr)
        return 2
    if payload.is_symlink() or manifest.get("kind") not in {"file", "directory"} or (manifest["kind"] == "directory") != payload.is_dir():
        print("invalid snapshot payload", file=sys.stderr)
        return 2
    if not args.target:
        print("restore requires explicit --target; manifest target is not trusted", file=sys.stderr)
        return 2
    raw_target = Path(args.target).expanduser()
    target = raw_target.resolve()
    home = Path.home().resolve()
    if target in {Path("/").resolve(), home} or snapshot.resolve() == target or snapshot.resolve() in target.parents or target in snapshot.resolve().parents:
        print(f"refusing unsafe restore target: {target}", file=sys.stderr)
        return 2
    if digest(payload) != manifest["sha256"]:
        print("snapshot hash mismatch; refusing restore", file=sys.stderr)
        return 3
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".snapshot-restore-", dir=target.parent))
    staged = staging / "payload"
    backup = None
    try:
        if manifest["kind"] == "directory":
            shutil.copytree(payload, staged)
        else:
            shutil.copy2(payload, staged)
        if target.exists():
            backup = Path(tempfile.mkdtemp(prefix=".snapshot-backup-", dir=target.parent)) / "old"
            os.replace(target, backup)
        try:
            os.replace(staged, target)
        except Exception:
            if backup is not None and backup.exists() and not target.exists():
                os.replace(backup, target)
            raise
        if backup is not None:
            shutil.rmtree(backup.parent, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    print(f"restored {target} from {snapshot}")
    return 0


def cmd_list(args):
    store = Path(args.store).expanduser().resolve()
    if not store.exists():
        return 0
    for snapshot in sorted(store.iterdir()):
        manifest = snapshot / "manifest.json"
        if manifest.exists():
            data = json.loads(manifest.read_text())
            print(f"{snapshot} id={data['id']} target={data['target']} "
                  f"sha256={data['sha256'][:12]}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Snapshot and rollback helper")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create", help="snapshot a file or directory")
    p.add_argument("--id", required=True)
    p.add_argument("--target", required=True)
    p.add_argument("--store", default=str(Path(__file__).resolve().parents[1] / "snapshots"))
    p.set_defaults(func=cmd_create)

    p = sub.add_parser("restore", help="restore a snapshot")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--target", default="")
    p.set_defaults(func=cmd_restore)

    p = sub.add_parser("list", help="list snapshots")
    p.add_argument("--store", default=str(Path(__file__).resolve().parents[1] / "snapshots"))
    p.set_defaults(func=cmd_list)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
