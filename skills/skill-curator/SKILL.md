---
name: skill-curator
description: Use when running weekly or on demand to track skill usage, mark stale skills, archive long-unused managed skills, and show the ledger.
---

# Skill curator

The curator maintains skills created or adopted by Muse Adaptive Learning. Bundled, hub-installed, hand-written, and user-directed skills are out of scope unless the user adopts them by name.

## Transitions

- Unused for 14 days: stale. It stays usable and listed.
- Unused for 30 days: move the whole skill folder to the archive folder. Archival is recoverable.
- Never-used skills get a 14-day grace floor before archival.
- Pinned skills and skills named by scheduled jobs are skipped.
- Consolidation is off by default. When enabled, snapshot the skill tree first and never flatten a skill package into only its SKILL.md.

## Never delete

The curator never auto-deletes. The worst automatic outcome is archival. Purging an archive requires an explicit user command and a ledger record first.

## Ledger

Record every transition, archive, restore, purge, and rollback in the central ledger. Usage counts are exact as recorded, but loads outside adaptive learning runs may not be recorded, so low counts are absence of evidence, not proof of disuse.

## Report

List transitioned, stale, archived, pinned, and locked skills, plus next likely candidates and the ledger.
