# Changelog

- 2026-12-13 23:12 — v0.1.0: agent infrastructure (CLAUDE.md, 12 subagents, tools/jonah.py, memory files) + inventory sample
- 2026-12-14 03:08 — v1.0.0-dev: jonah_core (sandbox, hash-chained audit, store, approvals, executor, 12 agents, Claude client, orchestrator, local dashboard), docs, release ZIP+sha256
- 2026-12-14 03:24 — Windows fixes from laptop run: sandbox deny-dirs relative to root, case-insensitive paths, ADS/device-name block, python3/echo mapping, manifest-based rollback, utf-8, test portability (+3 regression tests)
- 2026-12-14 04:13 — Scheduler (persistent, idempotent per period), AES-256-GCM encrypted backups (scrypt key from env), dashboard 'Run queued work' (single-flight, CSRF), integration design, Tanglish guide, laptop audit prompt. 71 tests.
- 2026-12-14 04:57 — claude -p backend (claude_code_backend.py, cc_guard.py), backend=auto, approvals for denied Bash, docs/CLAUDE_CODE_MODE.md; live CLI confinement verified on Linux
- 2026-12-14 16:30 — CC guard hardening + tools/verify_cc_guard.py (90 PASS Linux live), 2 ResourceWarnings fixed, 92 unit tests
- 2026-12-14 17:25 — rc4-core: drive-relative path denial, exe-reason ordering, verify script uses real Git Bash only + quiet output, +1 unit test (93)
- 2026-12-14 17:33 — Windows verification of claude -p guard complete (rc4): reports added by owner commit a00d0f6
- 2026-12-14 17:36 — tools/rc2_version_evidence.py (read-only folder-vs-ZIP SHA-256/manifest/version evidence, 7 tests) + docs/LAPTOP_INTEGRATION_PROMPT.md; 100 unit tests
- 2026-12-14 18:10 — evidence tool: runtime dir skip rule now top-level only (backend/jonah/storage hashed); owner confirmations appended to laptop prompt; 101 tests
- 2026-12-15 00:01 — Integration: employee_bridge built in dev copy (41 tests, live smoke PASS); dev ZIP ee7d4992...; see docs/INTEGRATION_REPORT.md
- 2026-12-14 18:36 — docs/LAPTOP_PHASE2_PROMPT.md written (F1 dev apply, creator-authority rules, approvals bridge, dashboard panel, 4-role tests, regression, DEV2 zip, acceptance report)
- 2026-12-15 00:42 — Phase 2 done in dev copy: F1(+F1b), creator authority, command approvals, Employee panel, live smoke; DEV2 ZIP a487ef5d...; docs/FINAL_ACCEPTANCE_REPORT.md
