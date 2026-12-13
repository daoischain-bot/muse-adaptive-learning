---
name: session-review
description: Use when reviewing after a finished session or work segment to extract reusable lessons, review mechanism trials, and stage verified skill, method, or memory changes.
---

# Session review

Replay finished work and turn evidence into proposed lessons. Do not review work that is still running unless the user named a finished segment.

## Signals

- The user corrected style, workflow, order of steps, or decision rules.
- A non-trivial technique, fix, workaround, or debugging path worked.
- A loaded skill was wrong, incomplete, or stale.
- The same mistake happened twice.
- Active learning found a method that should become permanent.

## Coexistence check

Before staging anything, list installed skills and search memory and the method library for the same lesson.

- Already covered: do not duplicate. Patch only when the lesson adds a step, pitfall, or correction.
- Partially covered: patch the covering skill or method.
- Not covered: create only when no existing skill covers the class.

## Preference order

1. Patch a skill used in the session.
2. Patch an existing umbrella skill.
3. Add a support file under an existing skill.
4. Create a new class-level skill.
5. Add a method or memory entry when the lesson is not a class-level procedure.

## Proposal format

Each proposal records name, action, evidence with exact quotes or commands, before and after text, why it generalizes, kind, and coexistence result. Max 5 proposals per review. A proposal without evidence is not staged.

## Do not capture

- One-off task narratives.
- Transient errors with no reusable retry pattern.
- Unresolved failures dressed up as a workflow.
- Facts that belong in memory when the proposal is a skill, or procedures that belong in a skill when the proposal is memory.
- Anything the evidence does not support.

## Watermark and fingerprint

- Start from the stored review watermark when one exists. Do not re-review sessions already covered by the watermark unless the user asks for a full review.
- Every proposal carries a fingerprint from kind, normalized title, and target path. Check the ledger for the same fingerprint before staging a duplicate.
- Record the source session or message range for every proposal.

## Mechanism trials and effectiveness

A mechanism is a standing rule, skill, or tool in the adaptive system. When adopting an external mechanism, create its trial record at adoption in ledger evidence with exact format `trial: scope=...; judge_by=YYYY-MM-DD; metric=...`, checked at the next session review. At the 7-day maintenance, review mechanisms by ledger use/success/failure and curator stale data; decide keep, consolidate, or retire. Zero recorded use is not failure for non-skill mechanisms, since use counts exist only where recorded. Retire means archive by type: skill folders via skill-curator, standing rules moved to an archived note with date, tools left in place but unrouted; never delete. Before delivery, self-check against independent-verify criteria; self-check never substitutes for independent verification.

A finished work segment is one complete, verified result delivered to the user, or the user saying stop, approving the result, or changing topic. It is not every message or tool call.
