# Project Status — JONAH Personal AI Employee 1.0.0-rc1-core (NOT a finished integrated product)
**Done & tested (71 tests Linux; 56 on owner's Windows before latest additions):** sandbox, audit chain, task/approval store, executor (backup/rollback/zip+sha256, Windows fixes), encrypted backups, scheduler, 12 agent specs+router, Claude client (mock-tested), orchestrator, local dashboard with run button, memory, docs, Tanglish guide, release ZIP (dist/).
**Not done — needs the laptop (Claude Code on Windows):**
1. Audit of JONAH AI OS RC2 (source not reachable from cloud) -> docs/LAPTOP_AUDIT_PROMPT.md
2. Finance-task privacy leak: reproduce, fix on copy, OWNER/MANAGER/STAFF/VIEWER tests
3. JONAH AI OS integration (design only: docs/INTEGRATION_DESIGN.md)
4. Windows rerun of the new tests (crypto, scheduler, run button); real-folder permission tests; browser screenshots
5. Live Claude test (needs ANTHROPIC_API_KEY set locally); pip install cryptography on Windows
6. SIMTA (T002) / WINNEX real work: owner-supplied files needed. No business data invented.
Approvals pending: none. Nothing deployed.

## Update 2026-12-14 (rc4-core)
- claude -p backend: VERIFIED on Windows 11 (Python 3.12, Git Bash present): guard 89 PASS, live 96 PASS, 0 FAIL. Residual risk: allowed python scripts run with user rights.
- Pending owner decisions (nothing applied): (1) review/apply F1 finance-isolation patch to live RC2 (patches/rc2_F1_finance_project_isolation.patch); (2) start JONAH AI OS integration on a COPY per docs/INTEGRATION_DESIGN.md using RC2 schema from docs/RC2_AUDIT.md.
- Still not done: integration, browser screenshots tool, RC2 version confirmation (folder says 0.9.0, owner said 0.9.2), SIMTA/WINNEX inputs, final Windows trial package + Tamil/Tanglish guide polish.

## 2026-12-15 Phase 2 status
Dev copy `rc2-integration` has employee_bridge + F1/F1b + creator-authority + command approvals + Employee panel. DEV2 ZIP a487ef5d49b1a0df55d2b361b1cee2b256f2ebdb429c3404d47230cd3eaf6bff. Stopped for owner review (docs/FINAL_ACCEPTANCE_REPORT.md). Open: promote to trial? apply F1 to original?
