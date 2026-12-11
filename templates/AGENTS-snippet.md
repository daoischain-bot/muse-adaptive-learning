## Adaptive learning routing

- When a task is stuck, the result does not match, or the agent is about to lower the bar, say it cannot be done, ask the user to pay, or ask for information that can be found independently, use `active-learning`.
- After a finished session or work segment, use `session-review`, then `independent-verify` for every proposal.
- Verified low-risk improvements to the agent's own skills, memory, methods, or workflow are applied directly without per-proposal approval, then reported.
- Record proven methods in `~/memory/methods.md`. Upgrade a method to a standalone skill after 5 successful uses and 2 verified improvements.
- Run `skill-curator` weekly or on demand. Archive stale managed skills, never auto-delete.
