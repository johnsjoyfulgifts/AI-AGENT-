# Laptop session task: RC2 version proof, verified dev copy, Personal AI Employee integration
Run inside Claude Code on the owner's Windows laptop, folder `C:\Users\JONAH\JONAH-DEV\AI-AGENT-` (branch claude/magical-meitner-1l97a3). Read CLAUDE.md, CONTINUATION_CHECKPOINT.md, docs/RC2_AUDIT.md, docs/INTEGRATION_DESIGN.md, docs/CLAUDE_CODE_MODE.md first.
Owner decision (approved): start integration on a SEPARATE DEV COPY only. F1 finance patch stays UNAPPLIED. Nothing is deployed, upgraded or migrated.

## HARD RULES (stop and ask the owner if any step would break one)
- Original RC2 folder (`C:\Users\JONAH\JONAH AI OS`), the RC2 release ZIP, and the RUNNING trial/production data are READ-ONLY. Never write, move, delete, start, stop or rebuild them. Never open `.env`, `*.key`, `*.db`, `data\`, `backups\`, `logs\`.
- All new files go to `C:\Users\JONAH\JONAH-DEV\rc2-integration\` (dev copy) and this repo. Dev copy uses a fresh dev database and dev secrets generated locally; never copy production secrets/data.
- Do not apply `patches/rc2_F1_finance_project_isolation.patch` to the original. (The bridge must nevertheless enforce project isolation itself, see 5.)
- No deployment, cloud, email/message, publishing, financial or account actions. No production data migration.
- Never weaken or delete existing tests. Keep progress notes short; commit small, push to this branch (git pull first).

## 1. Version mismatch (evidence only; assume nothing)
1. Snapshot the ORIGINAL first: `python tools\rc2_version_evidence.py --folder "C:\Users\JONAH\JONAH AI OS"` (auto-finds `*jonah*.zip` beside the folder and in Downloads; if none or several, list candidates and use `--zip` for each). It is read-only and writes only to this repo's `docs\RC2_VERSION_EVIDENCE.md/.json`.
2. Also record the SHA-256 of each ZIP and any `.sha256`/manifest/CHECKSUMS file, file timestamps, and any build metadata (VERSION, package.json, pyproject, `__version__`, release notes, docs/12_QA_REPORT.md header).
3. Write the conclusion in `docs/RC2_VERSION_EVIDENCE.md`: for the folder and for each ZIP, which version the authoritative declarations say, which version the docs mention, identical/differing/only-in files, and whether folder == ZIP. State "0.9.0", "0.9.2 DEV RC2", "differs" or "cannot be determined" strictly from this evidence. If the folder and ZIP differ, list which build is newer by evidence (declared versions, changelog, timestamps) without guessing; ask the owner only if the evidence is genuinely ambiguous.
4. Keep a pre-work hash manifest of the original (`rc2_original_manifest_before.json`, outside the RC2 folder) so step 7 can prove it is unchanged.

## 2. Verified dev copy
Create `C:\Users\JONAH\JONAH-DEV\rc2-integration` from the version the owner confirms as RC2 (default: the folder, if it equals the ZIP; otherwise use the ZIP's contents and say so). Copy with `robocopy` excluding: `.env*`, `*.key`, `*.pem`, `*.db`, `*.sqlite*`, `data`, `backups`, `logs`, `uploads`, `storage`, `dev`, `.git`, `node_modules`, `venv`, `.venv`, `__pycache__`. Verify the copy by SHA-256 against the original manifest (every copied file must match). Create a new venv in the copy from RC2's own requirements. Generate dev-only config/secrets locally (never printed, never committed). `git init` the copy locally and commit the pristine baseline (do not push it anywhere).

## 3. Baseline regression BEFORE any change
Run RC2's own test suite in the dev copy (expected from audit: 160 passed / 1 skipped; if different, record the exact difference and why). Run this repo's tests and `python tools\verify_cc_guard.py`. Record in TEST_RESULTS.md.

## 4. Integration design (write `docs/INTEGRATION_SPEC.md` after reading the REAL RC2 schema/API)
RC2 already has tasks, approvals, roles, scheduler, 12 agents, memory, audit chain, backup. Do NOT duplicate them. Make RC2 the system of record for task IDs, project records, approvals, audit. The Personal AI Employee provides what RC2 lacks: Claude execution (claude -p guarded mode, API mode when a key exists), the sandboxed executor, encrypted backups, orchestration/routing. Contract:
- New additive package in the copy only (e.g. `backend/jonah/employee_bridge/`), registered behind flag `EMPLOYEE_BRIDGE_ENABLED` (default false). No edits to existing modules except the minimal router include and config flag; list every touched existing file in the report.
- Endpoints: `POST /api/employee/submit` (instruction -> RC2 task rows via RC2's own task API/service), `POST /api/employee/run`, `GET /api/employee/status`, approvals via RC2's existing approval flow (OWNER-only decide; HMAC/integrity preserved; one approval = one exact action).
- Execution: idempotency key = RC2 task id (no duplicate execution; atomic claim; retries limited; resume after usage limit/crash from RC2 task state).
- Workspace per RC2 project; sandbox roots = that project's dev workspace only; originals read-only.
- Roles: OWNER all + approve/deny; MANAGER submit/run/view for visible projects; STAFF submit/view only visible projects, no run-risky, no approve; VIEWER read-only status. **Project isolation (visible_project_ids) enforced in every bridge endpoint**, finance data included, independent of whether the F1 patch is applied.
- Audit: bridge events written to RC2's audit chain; Claude usage recorded; no secrets in logs/memory.
- Dashboard: add an "Employee" panel/page to the dev copy's frontend only if RC2's frontend structure allows an additive component; otherwise expose the API and document the pending UI item.

## 5. Implement + test (TDD, small commits)
Tests (new files; do not touch existing tests): bridge endpoints for OWNER, MANAGER, STAFF, VIEWER (allowed/denied matrix, cross-project isolation incl. finance), duplicate-submit idempotency, approval integrity (only OWNER; exact action; tampered row rejected), usage-limit/crash resume, path traversal/credential-file denial through the bridge, flag-off = bridge routes absent and RC2 behaviour unchanged.
Then run: (a) full RC2 suite in the copy (must equal baseline + new tests, zero regressions), (b) this repo's suite, (c) `verify_cc_guard.py`, (d) a smoke run of one tiny task end to end via `claude -p` in a disposable project workspace (no real business data, no SIMTA/WINNEX data; keep those projects separate and untouched).

## 6. Prove originals untouched
Re-hash the original folder and ZIP and compare to the pre-work manifest/hash: must be identical. Confirm the running trial was not started/stopped/modified (no process, port, service or DB change by you).

## 7. Deliver
Update the 7 memory files, `docs/INTEGRATION_REPORT.md`, and commit/push. The report has three separate lists: **COMPLETED** (with evidence: test counts, hashes), **PENDING**, **BLOCKED** (what exactly is needed and why). Include: exact version conclusion, list of existing RC2 files touched, how to run the dev copy (dev ports only, never the trial's port), and the next decision for the owner (apply F1 patch? promote integration to trial?). Do not promote anything yourself.

---
## OWNER CONFIRMATIONS (2026-12-14) - binding for steps 4-7
- Target is **JONAH AI OS 0.9.0 Release Candidate** (not 0.9.2). Version question is closed by docs/RC2_VERSION_EVIDENCE.md.
- Before continuing: re-verify the ORIGINAL folder and `release\JONAH_AI_OS_FINAL.zip` against `rc2_original_manifest_before.json` and the ZIP's SHA-256; record result. Record the dev copy's baseline checksums (`rc2-integration` manifest) as a saved file before any change, and diff against it at the end to list exactly which files changed.
- Existing RC2 modules are NOT overwritten: new additive files + the minimal registration/config lines only; list each touched existing file with a before/after hash and the exact diff.
- RC2 remains system of record: bridge creates/updates RC2 tasks and approvals through RC2's own services; no parallel task/approval tables or duplicate records (add a test that submitting/running through the bridge leaves exactly one RC2 task row and one approval row per action).
- Backend/API enforcement for OWNER, MANAGER, STAFF, VIEWER, including project-level finance isolation inside the bridge; F1 patch stays unapplied (do not read it into the original).
- Regression: full RC2 suite (baseline 160 passed / 1 skipped) + new bridge tests, this repo's suite (+ `verify_cc_guard.py`), then final re-hash of original folder and ZIP: must equal the saved values.
- Deliver an integrated **development build** (zip of the dev copy, excluding secrets/data/venv, with SHA-256) and `docs/INTEGRATION_REPORT.md` with a PASS / FAIL / NOT TESTED table (one row per requirement above and per role/endpoint check, each with evidence), plus separate COMPLETED / PENDING / BLOCKED lists.
- STOP and ask before anything that would write to the original folder/ZIP, touch the running trial, deploy, upgrade, migrate data or apply F1.
