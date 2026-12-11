#!/usr/bin/env python3
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
skills = sorted((root / "skills").iterdir())
assert len(skills) == 6, f"expected 6 skills, got {len(skills)}"
for skill in skills:
    text = (skill / "SKILL.md").read_text()
    assert text.startswith("---\n"), skill
    assert f"name: {skill.name}" in text, skill
    assert "description: Use when" in text, skill
    assert (skill / "skill.yaml").exists(), skill
    assert len(text.splitlines()) < 500, skill

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([str(root / "scripts/install.sh"), tmp], check=True, capture_output=True, text=True)
    installed = sorted(p.name for p in Path(tmp).iterdir())
    assert installed == sorted(s.name for s in skills), installed
    db = Path(tmp) / "ledger.db"
    subprocess.run(["python3", str(root / "tools/ledger.py"), "init", "--db", str(db)], check=True, capture_output=True, text=True)
    out = subprocess.run(["python3", str(root / "tools/ledger.py"), "stats", "--db", str(db)], check=True, capture_output=True, text=True).stdout
    assert "total entries: 0" in out, out

print("validate ok: 6 skills, install ok, ledger ok")
