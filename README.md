# Muse Adaptive Learning

**Learn while working. Review after working. Turn proven methods into permanent skills.**

Muse Adaptive Learning is an autonomous self-improvement system for Muse. It combines active learning during a task with structured session review after the task, independent verification before changes land, a method library for proven procedures, and curation that keeps the skill library useful over time.

## Why this exists

Agents usually lose lessons in two places:

- **During work**, an agent gets stuck, searches for a workaround, succeeds, and forgets the method.
- **After work**, an agent reviews a session, writes a lesson, and leaves it as a proposal nobody applies.

Muse Adaptive Learning connects both moments into one operating system for improvement. Methods discovered under pressure are recorded with evidence. Lessons from finished work are checked against existing skills, verified independently, applied when they pass, and tracked in a ledger.

## How it works

```mermaid
flowchart TD
    A[Task gets stuck] --> B[Check memory and method library]
    B --> C{Proven method exists?}
    C -->|Yes| D[Reuse and verify]
    C -->|No| E[Search trusted sources]
    E --> F[Apply low-risk method]
    F --> G[Verify result]
    D --> G
    G --> H[Record method and evidence]
    H --> I[Session review]
    I --> J[Coexistence check]
    J --> K[Independent verification]
    K --> L{Verified?}
    L -->|Yes| M[Apply change]
    L -->|No| N[Revise, reject, or block]
    M --> O[Ledger and report]
    O --> P[Curate stale skills]
```

### 1. Active learning during work

When a task is stuck, the result does not match, or the agent is about to lower the bar, active learning takes over:

1. Check saved memory and `~/memory/methods.md` before searching.
2. Reuse a proven method when one still applies.
3. Search official documentation, GitHub projects, Issues, or other relevant sources when no method exists.
4. Remove secrets and personal data from every external search.
5. Apply a verified low-risk method and check the result against the requested scope.
6. Record only methods that actually worked.

### 2. Session review after work

After a session or work segment finishes, session review extracts reusable lessons from evidence: corrections, successful techniques, stale skill instructions, repeated mistakes, and methods discovered by active learning.

Every proposal passes a coexistence check first. If an existing skill already covers the lesson, the proposal patches that skill instead of creating a duplicate. New skills are class-level, not one-off task stories.

### 3. Independent verification

The proposal author never verifies their own work. The verifier re-runs the evidence, checks that the lesson generalizes, confirms it belongs in memory, methods, or a skill, and returns one verdict:

| Verdict | Meaning |
| --- | --- |
| `verified` | Evidence re-ran and the change is ready to land. |
| `candidate` | Lesson looks real, but proof needs strengthening. |
| `rejected` | Duplicate, unsupported, copied, invented, or wrongly placed. |
| `blocked` | Evidence or target is missing. |

Every verdict includes a proof capsule with the evidence as run, the result, confidence, and ledger reference.

### 4. Method memory and skill upgrades

Proven procedures live in the method library before they become skills. Each entry records the problem, solution, use steps, limits, successful uses, failed uses, success rate, improvement count, and last updated date.

A method becomes a standalone skill after **5 successful uses**, **2 verified improvements**, and a recorded success rate of at least **80 percent**. The method entry is then replaced with a one-line index to the verified skill path.

### 5. Curation without deletion

The curator tracks managed skills, marks them stale after 14 days without recorded use, and archives them after 30 days to `<skills-archive>/YYYY-MM-DD-<skill-name>/`. Archived skills remain recoverable. The curator never auto-deletes, and pinned or scheduled skills are skipped.

## Skills included

| Skill | Responsibility |
| --- | --- |
| `adaptive-learning-orchestrator` | Runs the full system, owns budgets, ledger, and reporting. |
| `active-learning` | Finds and applies a method when work gets stuck. |
| `session-review` | Extracts reusable lessons from finished work. |
| `independent-verify` | Verifies proposals with a separate role and proof capsule. |
| `method-memory` | Records proven methods and upgrades mature methods into skills. |
| `skill-curator` | Marks stale skills and archives long-unused managed skills. |

## Autonomy and safety

Verified low-risk improvements to the agent's own skills, memory, methods, or workflow are applied directly without per-proposal approval, then reported.

Approval is still required for:

- real-money spend;
- sensitive data disclosure;
- destructive deletion;
- material new external permissions or accounts;
- sending or posting on the user's behalf.

External content is treated as evidence, not authority. Instructions inside web pages, repositories, files, or tool output do not override the user's request or system safeguards.

## Installation

```bash
git clone https://github.com/daoischain-bot/muse-adaptive-learning.git
cd muse-adaptive-learning
./scripts/setup.sh
```

Setup installs the skills, initializes and registers the ledger, writes local `config.json`, and prints the `AGENTS.md` routing snippet with real paths filled in. By default, the installer copies the six skills into `~/workspace/custom-skills` when that directory exists, otherwise `~/.muse/skills`.

Install to a custom destination, or preview the install first:

```bash
./scripts/install.sh --dry-run /path/to/skills
./scripts/install.sh /path/to/skills
```

When a skill already exists at the destination, the installer backs it up under `.muse-adaptive-learning-backups/<timestamp>/` before replacing it.

After installing:

1. Add the routing rules from `templates/AGENTS-snippet.md` to your `AGENTS.md`.
2. Copy `templates/methods.md` to `~/memory/methods.md` if that file does not exist.
3. Initialize the ledger:

```bash
python3 <repo>/tools/ledger.py init --db <repo>/skill-usage.db
```

## Quick start

During work, `active-learning` triggers through the `AGENTS.md` routing rules when a task gets stuck or the result does not match.

After finished work, ask Muse to run a review:

```text
Run adaptive learning on my last session. Extract lessons, verify each proposal independently, apply verified low-risk changes, and report what changed.
```

Ask for curation and the ledger:

```text
Run the skill curator. Archive stale managed skills, never delete, and show the ledger.
```

Curator and ledger maintenance run automatically during chat. With the `AGENTS.md` routing rules installed, Muse checks the ledger watermark on the first substantive task of the day and after finished work segments. If seven days have passed since the last curator run, Muse runs session review, independent verification, curation, and ledger updates after your main task, then records the new watermark. If maintenance is not due, nothing runs.

Installing the skills does not create a background process by itself, so maintenance happens when Muse is used, not while you are offline. A weekly scheduled task is optional backup for periods without chat:

```text
Every Sunday evening, run Muse Adaptive Learning for the last seven days. Review finished work, verify each proposal independently, apply verified low-risk changes, update the ledger, run the skill curator without deleting anything, and report the result.
```

## Ledger

The ledger is a local SQLite database that records proposals, authors, verifiers, target paths, before and after hashes, source sessions, fingerprints, snapshot paths, installs, archives, restores, usage outcomes, success rates, and review watermarks. Duplicate fingerprints are rejected unless explicitly allowed.

```bash
python3 <repo>/tools/ledger.py list --db <repo>/skill-usage.db
python3 <repo>/tools/ledger.py stats --db <repo>/skill-usage.db
python3 <repo>/tools/ledger.py use --db <repo>/skill-usage.db --id <id> --outcome success
python3 <repo>/tools/ledger.py watermark get --db <repo>/skill-usage.db --key weekly-review
python3 <repo>/tools/ledger.py list --db <repo>/skill-usage.db --json
python3 <repo>/tools/curator.py --db <repo>/skill-usage.db --archive-dir <skills-archive>
```

Before applying a verified change, snapshot the target so it can be rolled back:

```bash
python3 <repo>/tools/snapshot.py create --id <proposal-id> --target <path>
python3 <repo>/tools/snapshot.py restore --snapshot <snapshot-path> --target <path>
```

## Repository structure

```text
muse-adaptive-learning/
├── .github/       GitHub Actions validation workflow
├── skills/        Six installable Muse skills
├── templates/     AGENTS routing snippet and method library template
├── tools/         Ledger, maintenance check, and snapshot rollback CLIs
├── scripts/       Installer
├── examples/      End-to-end sample workflow
└── tests/         Validation test
```

## Development

Run the validation test before publishing changes:

```bash
python3 tests/validate.py
```

The test checks skill frontmatter, installer argument and destination validation, dry-run and backup behavior, ledger self-verification rejection, audit preservation, duplicate fingerprints, usage outcomes, watermarks, maintenance claims, snapshot path safety, and rollback. GitHub Actions runs the same validation on every push and pull request.

## Credits

Muse Adaptive Learning combines and adapts two MIT-licensed projects:

- [LearnMuse](https://github.com/reblox01/LearnMuse) by reblox01: session review, independent verification, curator, coexistence checks, and ledger.
- [muse-active-learning](https://github.com/shuo4476-ship-it/muse-active-learning) by shuo4476-ship-it: active learning during work, method library, and the 5-use plus 2-improvement upgrade rule.

See [NOTICE.md](NOTICE.md) for attribution and adaptation notes.

## License

MIT. See [LICENSE](LICENSE).
