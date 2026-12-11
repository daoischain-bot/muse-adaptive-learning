---
name: independent-verify
description: Use when verifying a proposed skill, method, or memory change before it lands. The verifier is never the proposal author.
---

# Independent verify

The author proposes, the verifier judges, and verified low-risk changes land autonomously under the user's standing autonomy rule.

## Checks

1. Read the proposal, target, and evidence fresh.
2. Re-run the evidence unchanged: exact command, file, transcript excerpt, or test.
3. Check the lesson is general, not a one-off story.
4. Check it is in the right place: fact in memory, proven procedure in methods, class-level workflow in a skill.
5. Check coexistence against installed skills, memory, and methods. A new skill for an already covered lesson is rejected as a duplicate.
6. Check text for invented commands, copied passages, unsupported claims, and secrets.
7. Check shape: class-level name, description starting with "Use when", and a skill file under 500 lines.

## Verdicts

- `verified`: proof re-ran, lesson general and correctly placed, not a duplicate. Confidence 4 or 5.
- `candidate`: lesson looks real but proof is thin or one check is unclear. Confidence 2 or 3.
- `rejected`: proof failed, duplicate, wrong place, invented, or copied. Confidence 0 or 1.
- `blocked`: evidence or target is missing. Name what is missing.

Every verdict ships with a proof capsule: proposal, evidence as run, result, verdict, confidence, and ledger row id. A verdict without a proof capsule is blocked.

## Audit fields

A verified verdict records author, verifier, target path, before hash, after hash when known, source session, fingerprint, and snapshot path. The ledger rejects verified rows when author and verifier match.
