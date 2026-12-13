#!/usr/bin/env python3
from pathlib import Path
import json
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

curator = (root / "skills/skill-curator/SKILL.md").read_text()
assert "<skills-archive>/YYYY-MM-DD-<skill-name>/" in curator

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    dry = subprocess.run(
        ["bash", str(root / "scripts/install.sh"), "--dry-run", tmp],
        check=True, capture_output=True, text=True).stdout
    assert "dry run complete" in dry
    assert list(tmp_path.iterdir()) == []

    subprocess.run(["bash", str(root / "scripts/install.sh"), tmp],
                   check=True, capture_output=True, text=True)
    installed = sorted(p.name for p in tmp_path.iterdir()
                       if not p.name.startswith("."))
    assert installed == sorted(s.name for s in skills), installed

    marker = tmp_path / "active-learning" / "local-marker.txt"
    marker.write_text("keep me in backup")
    subprocess.run(["bash", str(root / "scripts/install.sh"), tmp],
                   check=True, capture_output=True, text=True)
    backups = list((tmp_path / ".muse-adaptive-learning-backups").glob(
        "*/active-learning/local-marker.txt"))
    assert backups and backups[0].read_text() == "keep me in backup"

    db = tmp_path / "ledger.db"
    ledger = ["python3", str(root / "tools/ledger.py")]
    subprocess.run(ledger + ["init", "--db", str(db)],
                   check=True, capture_output=True, text=True)
    out = subprocess.run(ledger + ["stats", "--db", str(db)],
                         check=True, capture_output=True, text=True).stdout
    assert "total entries: 0" in out, out

    self_verified = subprocess.run(
        ledger + ["add", "--db", str(db), "--id", "self-check",
                  "--title", "Self verified lesson", "--kind", "skill",
                  "--status", "verified", "--confidence", "4",
                  "--verdict", "verified", "--author", "same-agent",
                  "--verified-by", "same-agent"],
        capture_output=True, text=True)
    assert self_verified.returncode != 0
    assert "cannot be self-certified" in self_verified.stderr

    subprocess.run(
        ledger + ["add", "--db", str(db), "--id", "method-one",
                  "--title", "Use the proven method", "--kind", "method",
                  "--status", "installed", "--confidence", "4",
                  "--author", "review-agent", "--verified-by", "verify-agent",
                  "--target-path", "skills/example/SKILL.md",
                  "--source-session", "chat-123"],
        check=True, capture_output=True, text=True)

    duplicate = subprocess.run(
        ledger + ["add", "--db", str(db), "--id", "method-two",
                  "--title", "Use the proven method", "--kind", "method",
                  "--target-path", "skills/example/SKILL.md"],
        capture_output=True, text=True)
    assert duplicate.returncode == 3
    assert "duplicate fingerprint" in duplicate.stderr

    subprocess.run(ledger + ["use", "--db", str(db), "--id", "method-one",
                             "--outcome", "success"],
                   check=True, capture_output=True, text=True)
    subprocess.run(ledger + ["use", "--db", str(db), "--id", "method-one",
                             "--outcome", "failure"],
                   check=True, capture_output=True, text=True)
    listing = subprocess.run(ledger + ["list", "--db", str(db)],
                             check=True, capture_output=True, text=True).stdout
    assert "uses=2 success=1 failure=1 rate=50%" in listing, listing
    assert "author=review-agent" in listing, listing

    subprocess.run(
        ledger + ["watermark", "set", "--db", str(db),
                  "--key", "weekly-review", "--value", "2026-12-13T20:55:00+07:00"],
        check=True, capture_output=True, text=True)
    watermark = subprocess.run(
        ledger + ["watermark", "get", "--db", str(db), "--key", "weekly-review"],
        check=True, capture_output=True, text=True).stdout.strip()
    assert watermark == "2026-12-13T20:55:00+07:00"

    target = tmp_path / "target.txt"
    target.write_text("before")
    snapshot = subprocess.run(
        ["python3", str(root / "tools/snapshot.py"), "create",
         "--id", "proposal-one", "--target", str(target),
         "--store", str(tmp_path / "snapshots")],
        check=True, capture_output=True, text=True).stdout.strip()
    target.write_text("after")
    subprocess.run(
        ["python3", str(root / "tools/snapshot.py"), "restore",
         "--snapshot", snapshot, "--target", str(target)],
        check=True, capture_output=True, text=True)
    assert target.read_text() == "before"

    old_db = tmp_path / "old-ledger.db"
    import sqlite3
    conn = sqlite3.connect(old_db)
    conn.execute("CREATE TABLE entries (id TEXT PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'proposed', confidence INTEGER NOT NULL DEFAULT 0, verdict TEXT, verified_by TEXT, evidence TEXT, use_count INTEGER NOT NULL DEFAULT 0, last_used_at TEXT, created_at TEXT DEFAULT (datetime('now')))")
    conn.execute("INSERT INTO entries (id, title, kind, status) VALUES ('old-one', 'Old lesson', 'skill', 'installed')")
    conn.commit(); conn.close()
    subprocess.run(ledger + ["init", "--db", str(old_db)], check=True, capture_output=True, text=True)
    old_stats = subprocess.run(ledger + ["stats", "--db", str(old_db)], check=True, capture_output=True, text=True).stdout
    assert "total entries: 1" in old_stats, old_stats

    maintenance = ["python3", str(root / "tools/maintenance.py")]
    due = subprocess.run(
        maintenance + ["check", "--db", str(db), "--now", "2026-12-12T04:00:00+07:00"],
        check=True, capture_output=True, text=True).stdout
    assert '"due": true' in due, due
    subprocess.run(
        maintenance + ["mark-done", "--db", str(db), "--now", "2026-12-12T04:00:00+07:00"],
        check=True, capture_output=True, text=True)
    not_due = subprocess.run(
        maintenance + ["check", "--db", str(db), "--now", "2026-12-15T04:00:00+07:00"],
        check=True, capture_output=True, text=True).stdout
    assert '"due": false' in not_due, not_due
    due_again = subprocess.run(
        maintenance + ["check", "--db", str(db), "--now", "2026-12-19T04:00:00+07:00"],
        check=True, capture_output=True, text=True).stdout
    assert '"due": true' in due_again, due_again

    # Review edge cases.
    bad_install = subprocess.run(["bash", str(root / "scripts/install.sh"), "--bogus"], capture_output=True, text=True)
    assert bad_install.returncode != 0 and "unknown option" in bad_install.stderr
    two_dest = subprocess.run(["bash", str(root / "scripts/install.sh"), "--dry-run", "a", "b"], capture_output=True, text=True)
    assert two_dest.returncode != 0 and "only one destination" in two_dest.stderr
    escape = subprocess.run(["python3", str(root / "tools/snapshot.py"), "create", "--id", "../../escape", "--target", str(target), "--store", str(tmp_path / "snapshots")], capture_output=True, text=True)
    assert escape.returncode != 0 and "invalid snapshot id" in escape.stderr
    no_target = subprocess.run(["python3", str(root / "tools/snapshot.py"), "restore", "--snapshot", snapshot], capture_output=True, text=True)
    assert no_target.returncode != 0 and "explicit --target" in no_target.stderr
    invalid_combo = subprocess.run(ledger + ["add", "--db", str(db), "--id", "bad-combo", "--title", "Bad combo", "--kind", "skill", "--status", "installed", "--verdict", "rejected"], capture_output=True, text=True)
    assert invalid_combo.returncode != 0 and "invalid status/verdict" in invalid_combo.stderr
    subprocess.run(ledger + ["add", "--db", str(db), "--id", "method-one", "--title", "Use the proven method", "--kind", "method", "--status", "archived"], check=True, capture_output=True, text=True)
    listing = subprocess.run(ledger + ["list", "--db", str(db)], check=True, capture_output=True, text=True).stdout
    assert "author=review-agent" in listing and "verified_by=verify-agent" in listing, listing
    bad_now = subprocess.run(maintenance + ["check", "--db", str(db), "--now", "garbage"], capture_output=True, text=True)
    assert bad_now.returncode != 0 and "invalid timestamp" in bad_now.stderr
    bad_interval = subprocess.run(maintenance + ["check", "--db", str(db), "--interval-days", "-1"], capture_output=True, text=True)
    assert bad_interval.returncode != 0
    claim = subprocess.run(maintenance + ["claim", "--db", str(db), "--now", "2026-12-19T04:00:00+07:00"], check=True, capture_output=True, text=True).stdout
    assert '"claimed": true' in claim
    claimed_check = subprocess.run(maintenance + ["check", "--db", str(db), "--now", "2026-12-19T04:30:00+07:00"], check=True, capture_output=True, text=True).stdout
    assert '"due": false' in claimed_check and '"claimed_until"' in claimed_check

    recursive = subprocess.run(["python3", str(root / "tools/snapshot.py"), "create", "--id", "recursive", "--target", str(tmp_path), "--store", str(tmp_path / "snapshots")], capture_output=True, text=True)
    assert recursive.returncode != 0 and "inside target" in recursive.stderr
    ancestor = subprocess.run(["python3", str(root / "tools/snapshot.py"), "restore", "--snapshot", snapshot, "--target", str(Path(snapshot).parent)], capture_output=True, text=True)
    assert ancestor.returncode != 0 and "unsafe restore target" in ancestor.stderr
    bad_ledger = subprocess.run(["bash", str(root / "scripts/install.sh"), "--ledger", "--dry-run", str(tmp_path / "partial")], capture_output=True, text=True)
    assert bad_ledger.returncode != 0 and not (tmp_path / "partial").exists()
    wrong_owner = subprocess.run(maintenance + ["mark-done", "--db", str(db), "--now", "2026-12-19T05:00:00+07:00", "--owner-token", "wrong"], capture_output=True, text=True)
    assert wrong_owner.returncode != 0 and "owned by another run" in wrong_owner.stderr

    dry_ledger = tmp_path / "dry" / "ledger.db"
    subprocess.run(["bash", str(root / "scripts/install.sh"), "--dry-run", "--ledger", str(dry_ledger), str(tmp_path / "dry-skills")], check=True, capture_output=True, text=True)
    assert not dry_ledger.exists() and not (tmp_path / "dry-skills").exists()
    inside_repo = subprocess.run(["bash", str(root / "scripts/install.sh"), "--dry-run", str(root / "tools")], capture_output=True, text=True)
    assert inside_repo.returncode != 0 and "inside repository" in inside_repo.stderr
    json_list = subprocess.run(ledger + ["list", "--db", str(db), "--json"], check=True, capture_output=True, text=True).stdout
    assert '"managed"' in json_list and '"archive_path"' in json_list
    curator_out = subprocess.run(["python3", str(root / "tools/curator.py"), "--db", str(db), "--archive-dir", str(tmp_path / "archive")], check=True, capture_output=True, text=True).stdout
    assert curator_out.strip().startswith("[")

    dir_target = tmp_path / "dir-target"; dir_target.mkdir(); (dir_target / "a.txt").write_text("old")
    snap_out = subprocess.run(["python3", str(root / "tools/snapshot.py"), "create", "--id", "dir-snap", "--target", str(dir_target), "--store", str(tmp_path / "snaps")], check=True, capture_output=True, text=True).stdout.strip()
    (dir_target / "a.txt").write_text("new")
    subprocess.run(["python3", str(root / "tools/snapshot.py"), "restore", "--snapshot", snap_out, "--target", str(dir_target)], check=True)
    assert (dir_target / "a.txt").read_text() == "old"

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    methods = tmp_path / "methods.md"
    methods.write_text("## Alpha\n- Last updated: 2026-12-12\n## Alpha\n- Last updated: YYYY-MM-DD\n")
    doctor = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--methods", str(methods),
         ],
        capture_output=True, text=True)
    assert doctor.returncode == 0, doctor.stdout + doctor.stderr
    assert "duplicate method heading x2: Alpha" in doctor.stdout, doctor.stdout
    assert "0 failures" in doctor.stdout, doctor.stdout

    # Regression: duplicate detection trims whitespace and case-folds.
    methods.write_text("## Alpha \n## alpha\n## ALPHA\n")
    doctor = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--methods", str(methods),
         ],
        capture_output=True, text=True)
    assert "duplicate method heading x3" in doctor.stdout, doctor.stdout

    # Regression: frontmatter strings in the body cannot bypass a bad
    # frontmatter name; structural failure must exit 1.
    evil_repo = tmp_path / "evil-repo"
    for skill in skills:
        dest = evil_repo / "skills" / skill.name
        dest.mkdir(parents=True)
        if skill.name == "active-learning":
            (dest / "SKILL.md").write_text(
                "---\nname: evil\ndescription: whatever\n---\n"
                "name: active-learning\n"
                "description: Use when testing bypass\n")
        else:
            (dest / "SKILL.md").write_text((skill / "SKILL.md").read_text())
    doctor = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--repo", str(evil_repo),
         "--methods", str(methods),
         ],
        capture_output=True, text=True)
    assert doctor.returncode == 1, doctor.stdout + doctor.stderr
    assert "bad frontmatter" in doctor.stdout, doctor.stdout


    # Regression (full optimization): duplicate frontmatter keys fail,
    # internal-whitespace duplicate headings warn, --strict and explicit
    # missing paths fail, recall ranks exact entity over recency and
    # demotes archived entries, every tool is documented in README.
    methods.write_text("## Alpha  Beta\n## Alpha Beta\n## Alpha\tBeta\n")
    doctor = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--methods", str(methods)],
        capture_output=True, text=True)
    assert "duplicate method heading x3" in doctor.stdout, doctor.stdout

    dup_repo = tmp_path / "dup-repo"
    for skill in skills:
        dest = dup_repo / "skills" / skill.name
        dest.mkdir(parents=True)
        if skill.name == "active-learning":
            (dest / "SKILL.md").write_text(
                "---\nname: evil\nname: active-learning\n"
                "description: Use when testing duplicate keys\n---\nbody\n")
        else:
            (dest / "SKILL.md").write_text((skill / "SKILL.md").read_text())
    doctor = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--repo", str(dup_repo),
         "--methods", str(methods)],
        capture_output=True, text=True)
    assert doctor.returncode == 1, doctor.stdout + doctor.stderr
    assert "duplicate frontmatter" in doctor.stdout, doctor.stdout

    doctor = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--repo", str(root),
         "--methods", str(methods), "--db", str(tmp_path / "missing.db")],
        capture_output=True, text=True)
    assert doctor.returncode == 1, doctor.stdout + doctor.stderr

    recall_methods = tmp_path / "recall-methods.md"
    recall_methods.write_text(
        "# Method library\n\n"
        "## Old ssstik method\n- Use: `ssstik.io` download frames\n"
        "- Status: active\n- Last updated: 2020-01-01\n\n"
        "## New unrelated note\n- ssstik mentioned in passing\n"
        "- Status: active\n- Last updated: 2026-12-13\n\n"
        "## Archived\n\n### ssstik old way\n- Use: `ssstik.io`\n"
        "- Status: archived\n- Last updated: 2026-12-13\n")
    recall = subprocess.run(
        ["python3", str(root / "tools/recall.py"), "ssstik.io",
         "--methods", str(recall_methods), "--notes-dir", str(tmp_path), "--now", "2026-12-13", "--json"],
        capture_output=True, text=True)
    assert recall.returncode == 0, recall.stdout + recall.stderr
    hits = json.loads(recall.stdout)
    assert hits and hits[0]["heading"] == "Old ssstik method", hits
    assert all(h["status"] != "archived" for h in hits), hits


    # Final-review regressions: Archived section exclusion without status
    # line, bold-label dates, strict mode, audit warning, hermetic recall.
    recall_methods.write_text(
        "# Method library\n\n"
        "## Archived\n\n### `ssstik.io` old way\n"
        "- Superseded-by: new way\n- **Last updated**: 2026-12-13\n\n"
        "## Bold date method\n- Use: `boldtool`\n"
        "- **Status**: active\n- **Last updated**: 2026-12-12\n")
    recall = subprocess.run(
        ["python3", str(root / "tools/recall.py"), "ssstik.io",
         "--methods", str(recall_methods), "--notes-dir", str(tmp_path),
         "--now", "2026-12-13", "--json"], capture_output=True, text=True)
    assert json.loads(recall.stdout) == [], recall.stdout
    recall = subprocess.run(
        ["python3", str(root / "tools/recall.py"), "boldtool",
         "--methods", str(recall_methods), "--notes-dir", str(tmp_path),
         "--now", "2026-12-13", "--json"], capture_output=True, text=True)
    hits = json.loads(recall.stdout)
    assert hits and hits[0]["date"] == "2026-12-12", hits

    strict = subprocess.run(
        ["python3", str(root / "tools/doctor.py"), "--repo", str(tmp_path),
         "--methods", str(recall_methods), "--strict"],
        capture_output=True, text=True)
    assert strict.returncode == 1, strict.stdout

    readme = (root / "README.md").read_text()
    for tool in sorted((root / "tools").glob("*.py")):
        assert tool.name in readme, f"{tool.name} not documented in README"

print("validate ok: 6 skills, installer backup/dry-run, ledger audit/dedupe/outcomes/watermark, snapshot rollback, opportunistic maintenance, doctor, recall")
