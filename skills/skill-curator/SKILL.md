---
name: skill-curator
description: Use when opportunistic maintenance is due, on a weekly backup schedule, or on demand to track skill usage, mark stale skills, archive long-unused managed skills, and show the ledger.
---

# Skill curator

The curator maintains skills created or adopted by Muse Adaptive Learning. Bundled, hub-installed, hand-written, and user-directed skills are out of scope unless the user adopts them by name.

## Transitions

- Unused for 14 days: stale. It stays usable and listed.
- Unused for 30 days: move the whole skill folder to `<skills-archive>/YYYY-MM-DD-<skill-name>/`. Archival is recoverable.
- Never-used skills get a 14-day grace floor before archival.
- Pinned skills and skills named by scheduled jobs are skipped.
- Consolidation is off by default. When enabled, snapshot the skill tree first and never flatten a skill package into only its SKILL.md.

## Never delete

The curator never auto-deletes. The worst automatic outcome is archival. Purging an archive requires an explicit user command and a ledger record first.

## Ledger

Record every transition, archive, restore, purge, and rollback in the central ledger. Usage counts are exact as recorded, but loads outside adaptive learning runs may not be recorded, so low counts are absence of evidence, not proof of disuse.

## Report

List transitioned, stale, archived, pinned, and locked skills, plus next likely candidates and the ledger.

## Archive path

Archived managed skills live under `<skills-archive>/YYYY-MM-DD-<skill-name>/`. Record the archive path, original path, date, and ledger row for every archive and restore.

## Opportunistic trigger

Maintenance runs automatically during chat, not only on a schedule. On the first substantive task of the day and after a finished work segment, check `python3 <repo>/tools/maintenance.py check --db <ledger>`. If maintenance is not due, do nothing. If it is due, finish the user's main task first, then follow these steps exactly:

1. Claim maintenance and save the returned owner token: `python3 <repo>/tools/maintenance.py claim --db <ledger>`
2. Run session review, independent verification, curator, and ledger updates.
3. Finish with `python3 <repo>/tools/maintenance.py mark-done --db <ledger> --source-range <reviewed-range> --owner-token <claim-owner-token>`

A weekly scheduled task is optional backup for periods without chat. Replace `<repo>` with the clone path, `<ledger>` with the ledger path, and `<skills-archive>` with the archive directory beside the installed skills.

A finished work segment is one complete, verified result delivered to the user, or the user saying stop, approving the result, or changing topic. It is not every message or tool call.
