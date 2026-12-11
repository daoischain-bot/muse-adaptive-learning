---
name: adaptive-learning-orchestrator
description: Use when running the full autonomous adaptive learning system, reviewing finished work, upgrading a proven method, or maintaining the skill library.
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
6. Run `skill-curator` weekly or on demand. Archive stale managed skills, never delete them automatically.
7. Report what changed, what was rejected or blocked, and what to check next time.

## Budgets

- Max 5 proposals per review.
- Max 3 review rounds per review.
- One lesson lives in exactly one place: memory for facts, methods for proven procedures, skills for reusable class-level workflows.
- Patch an existing skill before creating a new one.
