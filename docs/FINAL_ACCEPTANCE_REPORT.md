# FINAL ACCEPTANCE REPORT — JONAH AI OS 0.9.0 RC + Personal AI Employee (Phase 2, DEV copy only)
Date 2026-12-15. Nothing promoted, deployed, upgraded, migrated. Original RC2, its ZIP, the trial and production data untouched.

**Deliverable:** `C:\Users\JONAH\JONAH-DEV\rc2-integration-0.9.0-employee-bridge-DEV2.zip` (+`.sha256`) SHA-256 `a487ef5d49b1a0df55d2b361b1cee2b256f2ebdb429c3404d47230cd3eaf6bff`, 135 files (no .env/keys/db/data/venv/node_modules/.git). Extracted into a fresh temp dir and the suite run from there: **269 passed / 3 skipped**.

## Originals (re-hashed at Phase 2 start and end)
Folder: 117/117 hashes = `rc2_original_manifest_before.json` (both times). ZIP SHA-256 `b13a47c3…ad62` = `.sha256` (both times). Trial: I started/stopped nothing of RC2's; my only server was the dev server on port 8791 with dev data dir `rc2-dev-data` (stopped after the UI check). No check against the trial itself was run.

## PASS / FAIL / NOT TESTED
| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | F1 reviewed (line by line) and applied to DEV copy only, as its own commit | PASS | `docs/F1_REVIEW.md`; `git apply --check` clean; commit "F1: finance project isolation (dev only)" |
| 2 | F1 leak reproduced red without patch, green with | PASS | 12 failed / 9 passed pre-patch; 24 passed after (`test_f1_finance_roles.py` + patch's own tests) |
| 3 | F1 residual leaks found and fixed (F1b) | PASS | 404 body identical to "missing"; access check before business-mismatch 422 |
| 4 | F1 x roles OWNER/MANAGER/STAFF/VIEWER/unauth: list, create, void, verify, budgets, own/other/no-project, cross-business, bridge never shows ledger | PASS | 24 tests |
| 5 | Creator authority: `created_by` never changes | PASS | `test_requester_runner_profile_table` x6 |
| 6 | Execution never wider than requester (profile reaches CLI args, env, hook) | PASS | `test_restricted_profile_cli_args_and_env`, 8x hook tests, live run recorded profile `restricted` |
| 7 | Run refused if requester lost access / deactivated / downgraded (also while waiting for approval) | PASS | 5 tests |
| 8 | Risky steps need OWNER approval; STAFF cannot self-approve, MANAGER cannot approve | PASS | admin 409, staff/viewer 403, unauth denied |
| 9 | Blocked commands -> RC2 approvals (exact, one per command, owner-only, one-time, no loops, risky/final never approvable) | PASS | `test_employee_commands.py` 16 tests |
| 10 | Tamper: edited args, forged status, forged decider, other task, replay | PASS | same file |
| 11 | Employee dashboard panel (additive, nav only when flag on) | PASS | `frontend/src/pages/employee.tsx`; `npm run build` OK (node v24.19.0, npm 12.2.3), `npm audit`: 0 vulnerabilities |
| 12 | Browser run on DEV server :8791 for OWNER/MANAGER/STAFF/VIEWER: controls match role; XSS inert; Tamil renders; approve works for OWNER only | PASS | `docs/evidence/ui/*.jpg` + README table; owner Approve click -> approval approved, task requeued. Non-owner approve refused server-side (tests); no Approve button shown to others |
| 12b | Frontend unit/component tests | NOT TESTED | RC2 has no frontend test harness (no vitest/jest); covered by the browser run + API tests |
| 13 | Role x flow tests incl. unauthenticated, one task + one approval row per action, audit chain verifies, flag-off unchanged | PASS | `test_employee_*` and `test_f1_*` files (109 new passing tests in total vs the 160 baseline) |
| 14 | RC2 suite flag OFF | PASS | 269 passed / 3 skipped (baseline 160/1; Phase 1 201/1) |
| 15 | RC2 suite flag ON | PASS | 268 passed / 3 skipped / 1 deselected (flag-off-only test) |
| 16 | This repo's suite | PASS | 98 passed / 3 skipped |
| 17 | `verify_cc_guard.py` and `--live` | PASS | 89 PASS / 0 FAIL / 1 NOT TESTED; live 96 PASS / 0 FAIL / 0 NOT TESTED |
| 18 | Live smoke: STAFF task run by OWNER ran with staff profile | PASS | real claude -p; profile `restricted`; file created in disposable workspace |
| 19 | Live smoke: blocked-command round trip | PASS | `ls` blocked -> approval -> owner approved -> retry ran with exactly `Bash(ls)` -> completed |
| 20 | Existing tests preserved | PASS (note) | no existing RC2 test edited. In MY Phase 1 test file I replaced the one test asserting the old reassignment rule (owner-approved change) and let the fake runner accept new kwargs |
| 21 | Trial never started/stopped/touched | PASS (by action) | see Originals |

## Existing RC2 files touched (before -> after SHA-256)
- `backend/jonah/api/app.py` `13f6780c…25` -> `2df53fff…65` (+3 lines, bridge hook)
- `backend/jonah/api/work.py` `00a47ae9…e0` -> after `574586d2a36724e5d9ff09d016d570f26f4c5bea65d49b1cb1cee6b53115994a` (F1 + F1b; intermediate after F1 verbatim `b86da833…d26`)
- `frontend/src/main.tsx` `afe317f3…2b` -> `2352daa4…28` (+2 lines: import, nav entry)
- `frontend/dist/index.html` `14290ff7…45` -> `272164c5…2e`; `frontend/dist/assets/index-CNrMFlDv.js` (`80548277…a6`) removed and replaced by `index-FsKQpK_Q.js` (rebuilt bundle)
Everything else is new files (19). Lists: `docs/evidence/rc2_devcopy_changes_phase2.json`.

## COMPLETED
Steps 1-7 of the Phase 2 prompt. ## PENDING
Owner decisions (below); optional: Employee page translations (nav label has no Tamil entry); `/finance/overview`, parties and finance tools are still business-wide for finance.view holders (pre-existing, only relevant if finance.view is ever given to non-admins).
## BLOCKED
Nothing.

## Known limitations
- A `python` command allowed for the STAFF profile can do anything Python can with the user's rights (CLI mode is weaker than API mode); keep project folders separate and review generated scripts.
- An approved command is consumed when the run starts; if that run crashes, the command is not re-approvable on the same task (by design: no loops).
- MANAGER = RC2 `admin` (no such RC2 role), and admins see all projects.
- Dev server login for the UI check used a generated dev-only password (stored in the git-ignored dev data folder, not in the repo).

## Owner decisions still open (NOT done)
1) Promote the integration to the trial? 2) Apply F1/F1b to the ORIGINAL RC2? Both need your explicit yes.
