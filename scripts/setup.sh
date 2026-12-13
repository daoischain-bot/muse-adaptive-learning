#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILLS_DIR="${1:-$HOME/workspace/custom-skills}"
LEDGER="${2:-$ROOT/skill-usage.db}"
ARCHIVE_DIR="${3:-$(dirname "$SKILLS_DIR")/custom-skills-archive}"
bash "$ROOT/scripts/install.sh" --dry-run --ledger "$LEDGER" "$SKILLS_DIR" >/dev/null
mkdir -p "$(dirname "$LEDGER")" "$ARCHIVE_DIR"
bash "$ROOT/scripts/install.sh" --ledger "$LEDGER" "$SKILLS_DIR"
python3 - "$ROOT" "$LEDGER" "$SKILLS_DIR" "$ARCHIVE_DIR" <<'PYEOF'
import json, sys
from pathlib import Path
root, ledger, skills, archive = sys.argv[1:]
import os, tempfile
config = Path(root, "config.json")
fd, tmp_name = tempfile.mkstemp(prefix=".config.", dir=root)
os.close(fd)
tmp = Path(tmp_name)
try:
    tmp.write_text(json.dumps({
    "repo_path": root, "ledger_path": ledger,
    "skills_dir": skills, "archive_dir": archive,
    }, indent=2) + "\n")
    if config.exists():
        import shutil
        shutil.copy2(config, Path(root, "config.json.bak"))
    tmp.replace(config)
finally:
    tmp.unlink(missing_ok=True)
PYEOF
echo
echo "Add this to AGENTS.md:"
python3 -c 'import sys; from pathlib import Path; print(Path(sys.argv[1]).read_text().replace("<repo>", sys.argv[2]).replace("<skills-archive>", sys.argv[3]))' "$ROOT/templates/AGENTS-snippet.md" "$ROOT" "$ARCHIVE_DIR"
