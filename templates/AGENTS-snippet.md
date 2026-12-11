Replace `<repo>` with the absolute path where you cloned Muse Adaptive Learning, and `<skills-archive>` with the archive directory beside your installed skills.

## Adaptive learning routing

- When a task is stuck, the result does not match, or the agent is about to lower the bar, say it cannot be done, ask the user to pay, or ask for information that can be found independently, use `active-learning`.
- After a finished session or work segment, use `session-review`, then `independent-verify` for every proposal.
- Verified low-risk improvements to the agent's own skills, memory, methods, or workflow are applied directly without per-proposal approval, then reported.
- Record proven methods in `~/memory/methods.md`. Upgrade a method to a standalone skill after 5 successful uses, 2 verified improvements, and a recorded success rate of at least 80 percent.
- Opportunistic maintenance: on the first substantive task of the day and after a finished work segment, run `python3 <repo>/tools/maintenance.py check --db <repo>/skill-usage.db`. If it reports `"due": true`, after the user's main task, first claim it with `maintenance.py claim` and keep the returned owner token, then run session review, independent verification, `skill-curator`, and ledger updates, then finish with `maintenance.py mark-done --source-range <reviewed-range> --owner-token <claim-owner-token>`. Do not interrupt urgent work for maintenance, and do not run it more than once per interval.
- A weekly scheduled task is optional backup for periods without chat; opportunistic maintenance during chat is the default.
- Scheduled reviews read and update the ledger watermark so reviewed sessions are not processed again.
- Snapshot targets before applying verified changes, record author, verifier, hashes, source session, fingerprint, and snapshot path in the ledger, and record success or failure every time a learned skill or method is reused.
- Archive stale managed skills to `<skills-archive>/YYYY-MM-DD-<skill-name>/`, never auto-delete.
