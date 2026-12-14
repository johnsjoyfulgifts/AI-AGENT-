# JONAH AI OS RC2 — read-only audit (2026-12-14)

Target: `C:\Users\JONAH\JONAH AI OS` (VERSION 0.9.0, release candidate, not production accepted).
Method: read-only. Not opened: `.env`, `*.key`, `*.db`, `data/`. Tests were run on a scratchpad copy
(backend, agent_windows, config, scripts; secrets/DBs excluded) using RC2's own venv; the original folder was not written.

## Layout
FastAPI backend (`backend/jonah`: api, engine, tools, documents, backup, storage), migrations (SQLite + PostgreSQL/pgvector),
React frontend (src + dist), Windows agent, Docker/Caddy deploy, PowerShell scripts, 15 docs.
`dev/` holds rc3, rc_baseline and work copies (not audited in depth).

## Test result (reproduced on this laptop)
`pytest tests -q`: **160 passed, 1 skipped** (167 s). Matches docs/12_QA_REPORT.md (skip = PostgreSQL-only restore test).

## Status per RC2's own docs (confirmed present)
Done/tested: login/roles/project permissions, 12 agents + orchestrator, Tamil/Tanglish NLU (rule based), memory, tasks,
approvals, scheduler, finance (partial), Excel/PDF/DOCX/PPTX, Windows agent (local only), backup/restore, audit chain.
Blocked on owner: live Claude (no API key), cloud deploy, S3, email/Telegram, social publishing.
Not built: quotations/invoices/inventory/POS (separate ERPs), ERP connections, video, OCR, 2FA, backup retention,
encryption at rest.

## Finding F1 — finance API skips project isolation (latent, Medium)
`backend/jonah/api/work.py`:
- `GET /finance/entries` (l.433) returns every ledger entry of the business; no `visible_project_ids` filter.
- `GET/PUT /projects/{id}/budgets` (l.517, 522) no project-visibility check.
- `POST /finance/entries/{id}/void|verify` (l.456, 467) no project-visibility check.
The tool path (`tools/finance.py:32`) filters by visible projects for non-owner/admin roles; the API does not.
**Current exposure:** none: only `admin`/`owner` hold `finance.view`/`finance.write` (`security.py:31`), and both
are exempt from the project filter anyway. **It becomes a real leak** as soon as `finance.view` is granted to any
lower role (e.g. a project accountant).
**FIXED in work/rc2 (patches/rc2_F1_finance_project_isolation.patch), 3 new tests; full suite 163 passed/1 skipped.** Fix approach: in each endpoint, for roles other than owner/admin,
filter entries by `security.visible_project_ids(db, user)` and 404 for budgets/entries outside them. Add a test
that grants finance.view to a staff-like role and asserts no cross-project rows.

## Next
Integration work must happen on a copy (e.g. `dev/work` duplicated into this repo's workspace), per CLAUDE.md hard rule.
