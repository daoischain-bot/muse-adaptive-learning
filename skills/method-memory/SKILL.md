---
name: method-memory
description: Use when recording, reusing, improving, recalling, or upgrading a proven method, and when applying method lifecycle, conflict, superseded, and archive rules.
---

# Method memory

The method library lives at `~/memory/methods.md` by default. It records procedures that actually worked, between raw memory facts and full skills.

## Entry rules

- Record only methods with evidence: a command that ran, a file that was created and checked, a test that passed, or a user-confirmed correction.
- Each entry records problem, solution or repo, use steps, limits, successful and failed use counts, improvement count, and last updated date.
- Increment successful uses only after successful reuse and failed uses after failed reuse.
- Increment improvement count only after a verified improvement works.
- Never store secrets, credentials, private keys, or personal data in a method entry.

## Upgrade rule

When a method reaches 5 successful uses, 2 verified improvements, and a recorded success rate of at least 80 percent, upgrade it into a standalone skill autonomously, register its route when needed, verify discovery, then replace the method entry with a one-line index to the skill path.

## Effectiveness

Track successful uses, failed uses, success rate, and last failure. Upgrade requires at least 5 successful uses, at least 2 verified improvements, and a success rate of at least 80 percent across recorded outcomes.

## Lifecycle

Status is exactly one of `active`, `superseded`, or `archived`. A soft-signal
flag is a caveat on an active entry, not a status value.

A verified entry has evidence (a run, checked file, passing test, or
user-confirmed correction), successful and failed use counts, improvement
count, status, and last updated date. Unverified notes never supersede a
verified entry.

Hard expiry signals move an entry to `## Archived` as a `###` subheading
with a `Superseded-by:` pointer when one exists: a user correction that
supersedes its scope, a tool or repo verified gone after an actual check,
two failed reuses since the last success or improvement, or an explicit
expiry date that has passed. Archived entries are preserved and are never
deleted without the user's explicit confirmation.

Soft signals flag an active entry for review while keeping it usable with
the caveat stated: 90 days without update, success rate below 50 percent
across at least 4 outcomes, or a conflicting entry. In a conflict, the
newer verified entry wins and the older is marked superseded; if both are
verified or neither is, flag both instead of auto-resolving.

Recall with `tools/recall.py` excludes archived and superseded entries by
default, so expired methods are not resurrected.
