# Project Status
- Architecture: CLAUDE.md (orchestrator rules) + .claude/agents (12 roles) + .claude/commands (/jonah, /resume) + tools/jonah.py (memory, backup, guard, verify) + tests/.
- Completed: v0.1.0 infrastructure; smoke test on samples/inventory_demo (8/8 tests pass); tooling tests (10/10).
- Pending: first real project; user approval for any deployment.
- Known limitations: guard is a regex heuristic (aid, not a security boundary); subagents are prompts, not enforced sandboxes.
