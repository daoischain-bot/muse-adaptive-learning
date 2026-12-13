---
name: adaptive-learning-orchestrator
description: Use when running the full autonomous adaptive learning system, reviewing finished work, upgrading a proven method, running doctor and recall, or maintaining the skill library.
---

# Adaptive learning orchestrator

This pack combines two learning modes:

1. **Active learning during work.** When stuck, check memory and the method library first, search for a method, apply verified low-risk improvements, and record what works.
2. **Session review after work.** Replay finished work, extract lessons, verify each proposal independently, apply verified low-risk changes, record them in the ledger, and curate stale skills.

## Autonomy rule

Verified low-risk improvements to the agent's own skills, memory, methods, or workflow are applied directly without per-proposal user approval, then reported. Approval is still required for real-money spend, sensitive data disclosure, destructive deletion, material new external permissions, and sending or posting on the user's behalf.

## Run order

1. During a task, invoke `active-learning` at the first real blocker.
2. After a session or work segment, invoke `session-review`.
3. Send every staged proposal to `independent-verify`. The author never verifies their own proposal.
4. Apply verified proposals with confidence 4 or 5. Candidate proposals may be revised and re-verified once. Rejected and blocked proposals do not land.
5. Record proposals, verdicts, installs, archives, and restores in the ledger.
6. Run `skill-curator` when opportunistic maintenance is due, on the optional weekly backup schedule, or on demand. Archive stale managed skills, never delete them automatically.
7. Report what changed, what was rejected or blocked, and what to check next time.

## Budgets

- Max 5 proposals per review.
- Max 3 review rounds per review.
- One lesson lives in exactly one place: memory for facts, methods for proven procedures, skills for reusable class-level workflows.
- Patch an existing skill before creating a new one.

## Watermark, snapshot, and usage tracking

- Before a scheduled review, read the watermark with `python3 <repo>/tools/ledger.py watermark get --db <ledger> --key weekly-review`. Review only work after that watermark. After a successful review, set the watermark to the review end time and reviewed source range.
- Before applying a verified change, snapshot the target with `python3 <repo>/tools/snapshot.py create --id <proposal-id> --target <path>`. Record author, verifier, target path, before and after hashes, source session, fingerprint, and snapshot path in the ledger.
- If an applied change regresses behavior, restore it with `python3 <repo>/tools/snapshot.py restore --snapshot <snapshot-path> --target <path>` and record the rollback in the ledger.
- Record every use of a learned skill or method with `python3 <repo>/tools/ledger.py use --db <ledger> --id <id> --outcome success|failure`.

## Opportunistic maintenance during chat

A finished work segment is one complete, verified result delivered to the user, such as a rendered video sent for review, a bug fix with passing tests reported, or a provider registration with a proven working key. It also ends when the user says stop, approves the result, or changes topic. It is not every message or tool call. User corrections mid-segment are captured as pitfalls immediately, without waiting for the segment to end.

Maintenance runs automatically during chat, not only on a schedule. On the first substantive task of the day and after a finished work segment, check `python3 <repo>/tools/maintenance.py check --db <ledger>`. If maintenance is not due, do nothing. If it is due, finish the user's main task first, then follow these steps exactly:

1. Claim maintenance and save the returned owner token: `python3 <repo>/tools/maintenance.py claim --db <ledger>`
2. Run session review, independent verification, curator, and ledger updates.
3. Finish with `python3 <repo>/tools/maintenance.py mark-done --db <ledger> --source-range <reviewed-range> --owner-token <claim-owner-token>`

A weekly scheduled task is optional backup for periods without chat. Replace `<repo>` with the clone path, `<ledger>` with the ledger path, and `<skills-archive>` with the archive directory beside the installed skills.

## Ledger audit recipe

For every applied change record absolute paths only: `before_hash` is the
snapshot manifest `sha256` (the pre-change digest), `after_hash` is the
target digest after the edit, and `snapshot_path` is the absolute path as
printed by `snapshot.py`. Never reconstruct a missing after-hash from a
later state of the file; leave it blank and say so in evidence. Doctor
warns on verified entries missing audit fields and fails under `--strict`.
