# Changelog

## Unreleased

- Invoke `install.sh` and `setup.sh` through `bash` so validation and setup work when the executable bit is absent, as in connector-pushed GitHub trees.

- Fixed ShellCheck SC2115 in `scripts/install.sh` (`${DEST:?}` guard on both `rm -rf` calls) so the GitHub Actions Validate workflow passes its Shellcheck step and actually runs the Python validation matrix.

- Defined finished work segment boundaries across README, skills, templates, and examples.

- Method lifecycle: active, superseded, and archived statuses with hard and soft expiry signals, conflict reconciliation, and archive-never-delete.
- `tools/recall.py`: deterministic offline recall with entity ranking over recency and archived exclusion.
- Doctor hardening: duplicate frontmatter keys fail, internal-whitespace duplicate headings, `--strict` and explicit-missing-path failures, verified-entry audit warning.
- Ledger audit backfill from snapshot manifests with absolute paths; missing after-hashes left blank, never reconstructed.

- External skill discovery gate with inventory, script review, read-only trial, and provenance recording.
- Immediate pitfall capture for repeated non-transient failures and user corrections.
- Mechanism trials with judge-by dates and effectiveness review during maintenance.
- Read-only doctor health check for skills, config, ledger, duplicate methods, and stale entries.

## 0.2.0 - 2026-12-12

- Added review watermarks, full ledger audit fields, duplicate fingerprints, usage outcomes with success rates, snapshot rollback, explicit curator archive path, installer backup and dry-run, deeper validation tests, and GitHub Actions.
- Moved weekly automation guidance into Quick start and removed the separate Activation model section.
- Added opportunistic maintenance during chat: curator and ledger checks run automatically when due, with a weekly schedule as optional offline backup.

## 0.1.1

- Documented the activation model: active learning triggers during work through `AGENTS.md`, while session review and curation need an explicit request or a scheduled weekly job.

## 0.1.0

- Combined active learning during work with session review after work.
- Added autonomous application of verified low-risk self-improvements.
- Added method library with 5-use and 2-improvement skill upgrade rule.
- Added independent verifier, curator, ledger, installer, and validation test.
