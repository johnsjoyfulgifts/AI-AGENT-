# Security Report

| Date | Severity | Finding | Status |
|------|----------|---------|--------|
| 2026-12-13 | info | Sample inventory uses parameterised SQL; injection test passes | closed |
| 2026-12-14 | medium | Backup encryption not implemented (key management decision needed) | open |
| 2026-12-14 | medium | Windows local agent: sandbox/allow-list tested on Linux only; Windows path/ACL behaviour unverified | open |
| 2026-12-14 | low | Dashboard is HTTP on loopback only; do not expose to internet until independently reviewed (not certified) | accepted |
| 2026-12-14 | info | Sandbox traversal/symlink/credential-file, approval tamper, CSRF, XSS escape, auth, rate-limit, SQLi tests pass | closed |
| 2026-12-14 | low | Command allow-list is a heuristic; npm/pip/python scripts can run arbitrary code inside workspace | open |
| 2026-12-14 | medium | Backup encryption implemented (AES-GCM); passphrase loss = unrecoverable backups; no key rotation yet | mitigated |
| 2026-12-14 | low | Scheduler runs unattended but cannot approve; risky actions still queue for owner approval | accepted |
| 2026-12-14 | high | FOUND+FIXED: bare Read/Write allow rules let claude -p write outside workspace and read .env (live test). Fix: PreToolUse sandbox guard hook, fail-closed; live confinement test added | fixed |
| 2026-12-14 | medium | Claude Code mode weaker than API mode: allowed python scripts run with user rights; Windows hook behaviour unverified | open |

## 2026-12-14 RC2 finding F1 (Medium, latent) - FIXED in working copy
Finance API (list/void/verify/add entry, budgets get/put) ignored project isolation for roles below admin. Fix: project_access checks + visible-project filter, 404 for out-of-scope. Patch: patches/rc2_F1_finance_project_isolation.patch. Original RC2 NOT modified; applying to RC2 needs owner approval.
| 2026-12-14 | high | FOUND+FIXED: Bash path args unvetted (cat .env / ../ / $HOME / globs bypassed guard) | fixed |
| 2026-12-14 | high | FOUND+FIXED: hook interpreter missing => claude -p FAILS OPEN (live-proven). Self-check + cwd-scoped allow rules | fixed |
| 2026-12-14 | medium | FOUND+FIXED: pip/npm install, npx allowed in guard and API executor | fixed |
| 2026-12-14 | medium | Windows run of tools/verify_cc_guard.py not yet done (ADS, UNC, junction, Git Bash hook quoting = NOT TESTED on Linux) | open |
| 2026-12-14 | medium | FOUND ON WINDOWS+FIXED: drive-relative path (C:x.txt) allowed by guard; now denied on Windows (sandbox, vet_command, guard) | fixed |
| 2026-12-14 | info | Windows verify run #1: 13 PASS / 76 FAIL: 75 caused by test harness using WSL bash.exe (System32) as 'git-bash' (no distro); default-shell verdicts all correct except C:x.txt. Harness fixed (Git for Windows bash only) | closed |
| 2026-12-14 | info | Windows verification of claude -p guard (rc4): 89 PASS guard (cmd.exe + Git Bash), 96 PASS live, 0 FAIL, 0 NOT TESTED. Evidence: docs/verification/CC_GUARD_Windows_2026-12-14*.md | closed |
| 2026-12-14 | medium | Windows run of tools/verify_cc_guard.py not yet done (ADS, UNC, junction, Git Bash hook quoting = NOT TESTED on Linux) | closed-see-above |
