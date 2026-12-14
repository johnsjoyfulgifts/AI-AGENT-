# INTEGRATION REPORT — JONAH AI OS 0.9.0 RC + Personal AI Employee bridge (DEV build)
Date 2026-12-15. Target: **JONAH AI OS 0.9.0 Release Candidate** (owner-confirmed). Nothing deployed, upgraded or migrated; F1 patch NOT applied/read.

**Deliverable:** `C:\Users\JONAH\JONAH-DEV\rc2-integration-0.9.0-employee-bridge-DEV.zip` — SHA-256 `ee7d4992e7adb1990a594f692a830c3c4ebdefff0b1ffa6453d38aeb1995ee0d` (127 files; no .env/keys/db/data/venv/.git). Dev copy git: `rc2-integration` (local only, 3 commits on the pristine baseline).

## PASS / FAIL / NOT TESTED
| # | Requirement / check | Result | Evidence |
|---|---|---|---|
| 1 | Original folder unchanged vs `rc2_original_manifest_before.json` | PASS | 117/117 hashes match, before work and again at the end |
| 2 | `release\JONAH_AI_OS_FINAL.zip` unchanged | PASS | SHA-256 `b13a47c3…ad62` equals `.sha256` file, before and after |
| 3 | Dev baseline manifest saved before changes | PASS | `docs/evidence/rc2_devcopy_manifest_baseline.json` (117 files) |
| 4 | Existing RC2 files touched listed with hashes + diff | PASS | only `backend/jonah/api/app.py` `13f6780c0d19…` -> `2df53fff80d1…`; diff = +3 lines (`maybe_register(app)`); `docs/evidence/rc2_devcopy_changes.json`; 0 removed |
| 5 | Existing modules not overwritten | PASS | 10 new files, 1 modified (above) |
| 6 | RC2 system of record: one task row + one approval row per action | PASS | `test_exactly_one_task_row_and_one_approval_row_per_action` |
| 7 | Baseline RC2 suite before change | PASS | 160 passed / 1 skipped |
| 8 | RC2 suite + bridge tests, flag off | PASS | 201 passed / 1 skipped (160 + 41 new), 0 regressions |
| 9 | Full RC2 suite with flag ON | PASS | 200 passed, 2 skipped, 1 deselected (the flag-off-only test) |
| 10 | This repo's suite | PASS | 98 passed / 3 skipped |
| 11 | `verify_cc_guard.py` | PASS | 89 PASS / 0 FAIL / 1 NOT TESTED (live item, covered by #25) |
| 12 | Flag off: routes absent, tool/permissions unregistered, RC2 unchanged | PASS | `test_flag_off_routes_and_registrations_absent` |
| 13 | Submit: OWNER / MANAGER(admin) / STAFF allowed, VIEWER 403 | PASS | `test_submit_matrix` x4 |
| 14 | Run: OWNER / MANAGER 202, STAFF / VIEWER 403 | PASS | `test_run_matrix` x4 |
| 15 | Status: all 4 roles, own visible projects only | PASS | `test_status_visible_to_every_role` x4; unauthenticated 401 |
| 16 | Project isolation (staff/viewer cannot submit/run/see non-member project) | PASS | `test_isolation_submit_run_status` |
| 17 | Finance isolation (ledger text/amount never in status or Claude prompt) | PASS | `test_finance_content_never_leaks_through_status` |
| 18 | Visibility lost when membership removed | PASS | `test_creator_loses_visibility_…` |
| 19 | Duplicate submit idempotent (key and no-key) | PASS | `test_duplicate_submit_returns_same_task` |
| 20 | Approval: only OWNER decides (admin 409, staff/viewer 403) | PASS | `test_only_owner_can_decide` x4; reject => blocked, no run |
| 21 | Approval integrity: changed action / forged row not executed | PASS | `test_tampered_action…`, `test_tampered_approval_row…` |
| 22 | Usage-limit, CLI-missing, crash => blocked/failed then resume; retries limited (3) | PASS | 3 tests |
| 23 | Path traversal / credential files / outside write denied; runner gets only the project workspace | PASS | 4 tests incl. real guard script subprocess |
| 24 | Audit chain has bridge events, chain verifies, no secrets | PASS | `test_audit_chain_records_bridge_events…` |
| 25 | Live smoke: 1 tiny task via real `claude -p` 2.1.332 (disposable project workspace, synthetic) | PASS | submit -> run -> owner approval -> completed; `hello.txt` = BRIDGE-OK; `JONAH_LIVE_CC=1` test |
| 26 | Running trial not started/stopped/modified | PASS (by action) | I started/stopped no service or process of RC2; tests used temp data dirs only. No port/DB check against the trial was run or needed |
| 27 | Dashboard "Employee" panel | NOT TESTED / not built | frontend is a built SPA; API ready |
| 28 | Real-world MANAGER role (no such RC2 role) | PASS with mapping | MANAGER = RC2 `admin`; admins see all projects by RC2 design |

## COMPLETED
Version proof (0.9.0, folder == ZIP); verified dev copy; baselines; spec (`docs/INTEGRATION_SPEC.md`); `employee_bridge` + 41 tests; live smoke; originals re-verified; dev ZIP with SHA-256.
## PENDING (owner decisions / later work)
- Apply F1 finance patch? (kept unapplied; bridge enforces isolation itself.)
- Promote the integration to the trial? (not done; no deployment.)
- Employee dashboard panel; turning Claude's blocked Bash commands into RC2 approvals; API-key mode; Windows-live re-check after Claude Code updates.
## BLOCKED
Nothing blocking. T002 (SIMTA quotation upgrade) still needs its source files and is untouched.

## Run the dev copy (dev ports only; never the trial's port)
```powershell
cd C:\Users\JONAH\JONAH-DEV\rc2-integration\backend
$env:JONAH_ENV="development"; $env:JONAH_DATA_DIR="C:\Users\JONAH\JONAH-DEV\rc2-dev-data"; $env:JONAH_PORT="8791"; $env:EMPLOYEE_BRIDGE_ENABLED="true"
.\.venv\Scripts\python.exe -m pytest tests -q        # 201 passed, 1 skipped (flag may be unset)
```
Then, once, with the same env vars: `.\.venv\Scripts\python.exe -m jonah init`, `-m jonah create-owner dev-owner --password-stdin`, `-m jonah serve` (browse `http://127.0.0.1:8791`; dev-only keys are generated in the dev data folder; the trial's port is never used). API: `/api/employee/{submit,run,status}`. Live test: `$env:JONAH_LIVE_CC="1"; pytest tests\test_employee_bridge_live.py`.

## Next decision for the owner
1) Apply F1 to the dev copy and re-run? 2) Promote the bridge to the trial? I will not do either without your yes.
