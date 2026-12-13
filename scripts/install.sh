#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/skills"
DEST=""
DRY_RUN=0
LEDGER=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --ledger)
      [ "$#" -ge 2 ] || { echo "--ledger requires a path" >&2; exit 2; }
      case "$2" in --*) echo "--ledger requires a path, not an option" >&2; exit 2 ;; esac
      LEDGER="$2"; shift 2 ;;
    --*) echo "unknown option: $1" >&2; exit 2 ;;
    *)
      [ -z "$DEST" ] || { echo "only one destination allowed" >&2; exit 2; }
      DEST="$1"; shift ;;
  esac
done

if [ -z "$DEST" ]; then
  if [ -d "$HOME/workspace/custom-skills" ]; then
    DEST="$HOME/workspace/custom-skills"
  else
    DEST="$HOME/.muse/skills"
  fi
fi

# Resolve symlinks in the existing portion and normalize the rest.
DEST="$(python3 -c 'import os,sys; print(os.path.realpath(os.path.expanduser(sys.argv[1])))' "$DEST")"
HOME_REAL="$(python3 -c 'import os; print(os.path.realpath(os.path.expanduser("~")))')"
case "$DEST" in
  ""|"/"|"$HOME_REAL"|"$ROOT"|"$SRC")
    echo "refusing unsafe install destination: $DEST" >&2; exit 2 ;;
esac
case "$DEST/" in
  "$ROOT/"*) echo "refusing destination inside repository: $DEST" >&2; exit 2 ;;
esac

if [ -n "$LEDGER" ]; then
  LEDGER="$(python3 -c 'import os,sys; print(os.path.realpath(os.path.expanduser(sys.argv[1])))' "$LEDGER")"
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "would register skills in ledger $LEDGER"
    if [ -f "$LEDGER" ]; then
      python3 - "$ROOT" "$LEDGER" "$DEST" "$SRC" <<'PYEOF'
import sqlite3, sys
from pathlib import Path
root, ledger, dest, src = sys.argv[1:]
sys.path.insert(0, str(Path(root) / "tools"))
from ledger import fingerprint
conn = sqlite3.connect(f"file:{ledger}?mode=ro", uri=True)
for skill in sorted(Path(src).iterdir()):
    if skill.is_dir():
        fp = fingerprint("skill", skill.name, f"{dest}/{skill.name}")
        row = conn.execute("SELECT id FROM entries WHERE fingerprint=? AND id!=?", (fp, skill.name)).fetchone()
        if row:
            print(f"duplicate fingerprint for {skill.name}: already recorded as {row[0]}", file=sys.stderr)
            raise SystemExit(3)
PYEOF
    fi
  else
    python3 "$ROOT/tools/ledger.py" init --db "$LEDGER" >/dev/null
    # Preflight every ledger registration before changing installed files.
    python3 - "$ROOT" "$LEDGER" "$DEST" "$SRC" <<'PYEOF'
import sqlite3, sys
from pathlib import Path
root, ledger, dest, src = sys.argv[1:]
sys.path.insert(0, str(Path(root) / "tools"))
from ledger import fingerprint
conn = sqlite3.connect(ledger)
for skill in sorted(Path(src).iterdir()):
    if not skill.is_dir():
        continue
    fp = fingerprint("skill", skill.name, f"{dest}/{skill.name}")
    row = conn.execute("SELECT id FROM entries WHERE fingerprint=? AND id!=?", (fp, skill.name)).fetchone()
    if row:
        print(f"duplicate fingerprint for {skill.name}: already recorded as {row[0]}", file=sys.stderr)
        raise SystemExit(3)
PYEOF
  fi
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_ROOT="$DEST/.muse-adaptive-learning-backups/$STAMP"
[ "$DRY_RUN" -eq 1 ] || mkdir -p "$DEST"
INSTALLED_NAMES=""
rollback_install() {
  status=$?
  if [ "$status" -ne 0 ] && [ "$DRY_RUN" -eq 0 ]; then
    for name in $INSTALLED_NAMES; do
      rm -rf -- "${DEST:?}/$name"
      if [ -e "$BACKUP_ROOT/$name" ]; then
        cp -r "$BACKUP_ROOT/$name" "$DEST/$name"
      fi
    done
    echo "installation failed; rolled back" >&2
  fi
  exit "$status"
}
trap rollback_install EXIT

for skill in "$SRC"/*/; do
  name="$(basename "$skill")"
  case "$name" in *[!A-Za-z0-9._-]*|"") echo "unsafe skill name: $name" >&2; exit 2 ;; esac
  if [ "$DRY_RUN" -eq 1 ]; then
    [ ! -e "$DEST/$name" ] || echo "would backup $DEST/$name to $BACKUP_ROOT/$name"
    echo "would install $name to $DEST/$name"
    continue
  fi
  if [ -e "$DEST/$name" ] || [ -L "$DEST/$name" ]; then
    mkdir -p "$BACKUP_ROOT"
    cp -rL "$DEST/$name" "$BACKUP_ROOT/$name"
    echo "backed up $name to $BACKUP_ROOT/$name"
  fi
  INSTALLED_NAMES="$INSTALLED_NAMES $name"
  if [ -e "$DEST/$name" ] || [ -L "$DEST/$name" ]; then
    rm -rf -- "${DEST:?}/$name"
  fi
  cp -r "$skill" "$DEST/$name"
  echo "installed $name"
done

if [ "$DRY_RUN" -eq 0 ] && [ -n "$LEDGER" ]; then
  python3 - "$ROOT" "$LEDGER" "$DEST" "$SRC" <<'PYEOF'
import sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path
root, ledger, dest, src = sys.argv[1:]
sys.path.insert(0, str(Path(root) / "tools"))
from ledger import fingerprint
conn = sqlite3.connect(ledger)
try:
    conn.execute("BEGIN IMMEDIATE")
    now = datetime.now(timezone.utc).isoformat()
    for skill in sorted(Path(src).iterdir()):
        if not skill.is_dir():
            continue
        target = f"{dest}/{skill.name}"
        fp = fingerprint("skill", skill.name, target)
        duplicate = conn.execute(
            "SELECT id FROM entries WHERE fingerprint=? AND id!=?",
            (fp, skill.name)).fetchone()
        if duplicate:
            raise SystemExit(f"duplicate fingerprint for {skill.name}")
        conn.execute(
            "INSERT INTO entries (id,title,kind,status,confidence,author,"
            "evidence,target_path,fingerprint,managed,pinned,scheduled,"
            "installed_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET title=excluded.title,"
            "status='installed',confidence=5,author='installer',"
            "target_path=excluded.target_path,fingerprint=excluded.fingerprint,"
            "managed=1,pinned=1,scheduled=1,"
            "installed_at=COALESCE(entries.installed_at,excluded.installed_at),"
            "updated_at=excluded.updated_at",
            (skill.name, skill.name, "skill", "installed", 5, "installer",
             "installed by scripts/install.sh", target, fp, 1, 1, 1, now, now))
    conn.commit()
except Exception:
    conn.rollback()
    raise
PYEOF
fi

trap - EXIT
if [ "$DRY_RUN" -eq 1 ]; then
  echo "dry run complete; no files changed"
else
  echo "muse-adaptive-learning skills installed to $DEST"
fi
