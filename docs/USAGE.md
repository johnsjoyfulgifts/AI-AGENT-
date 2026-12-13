# JONAH Claude Agent — Usage
## Install
Needs Python 3.8+. Clone this repo, open it in Claude Code. No dependencies. Run tests: `python3 -m unittest discover -s tests`.
## Use
- `/jonah <task in Tamil/Tanglish/English>` — full autonomous workflow. e.g. `/jonah SIMTA quotation system-ah complete pannu`
- `/resume` — continue from last checkpoint (also automatic at session start via CLAUDE.md).
- To work on an existing project: copy/clone it under `projects/<name>/` (or add its repo) — never point the agent at the live JONAH AI OS install.
## CLI (tools/jonah.py)
`init | resume | task add/done/set | log change/decision | security <sev> <text> | backup <paths> | guard "<cmd>" | verify "<cmd>" --label X | checkpoint --done --next --blockers | version`
## Approval gates
Deploy, send messages, payments, deleting important data, live DB changes, external publishing, sensitive accounts: the agent stops and asks. `guard` exits 2 when a command matches.
## Limits
Context/usage limits: run `checkpoint` after each milestone; next session reads it first.
