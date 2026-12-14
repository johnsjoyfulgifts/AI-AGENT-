# Integration spec (RC2 0.9.0 dev copy `C:\Users\JONAH\JONAH-DEV\rc2-integration`)
Written after reading the real RC2 code: models.py, api/work.py, api/deps.py, engine/{orchestrator,approvals,jobs,worker}.py, security.py, audit.py, tools/base.py, agents.py.

## Facts about RC2 that shape the design
- Roles are `owner / admin / staff / viewer`. There is no `manager` role: **MANAGER = RC2 `admin`**. RC2 admins already see every project (`project_access`/`visible_project_ids`), so "visible projects" for MANAGER = all.
- A task runs with its **creator's** authority (`orchestrator._creator`); tools need `tool.permission` for that creator and the owning agent must list the tool.
- Approvals are RC2 `Approval` rows bound to `args_hash`; `approvals.decide` is the only way to approve; `usable()` re-checks the hash before execution (tamper => no execution).
- Audit is a hash chain (`audit.record`). Jobs have `idempotency_key` and leases.

## Design (all additive, flag `EMPLOYEE_BRIDGE_ENABLED`, default off)
Package `backend/jonah/employee_bridge/`: `registry.py` (runtime registration), `tool.py` (step `employee.claude_task`), `api.py` (3 endpoints), `core/` (vendored guarded `claude -p` runner, sandbox, PreToolUse guard from this repo).
Only existing file touched: `backend/jonah/api/app.py` (+3 lines: `maybe_register(app)`). No config.py change (flag read from environment). Permissions, the tool, and agent tool-list entry are registered at runtime and removed again when the flag is off.

| Endpoint | Who | Notes |
|---|---|---|
| `POST /api/employee/submit` | staff, admin, owner; needs `work` access to the project | creates ONE RC2 `Task` (status `open`, intent `employee_task`); duplicate (same key or same instruction/user/project, not final) returns the existing task |
| `POST /api/employee/run` | admin, owner | atomic claim open->queued through `orchestrator.requeue`; failed/blocked => `orchestrator.retry`, max 3; re-run of a queued/running task is a no-op |
| `GET /api/employee/status[?task_id]` | all roles | only employee tasks in `visible_project_ids`; same 404/empty answer for hidden tasks |
| approvals | existing `/api/approvals/{id}` | OWNER only for `employee.*` (wrapper around `approvals.decide`, active only when flag on); one approval = one step = one exact `args_hash` |

- Execution: RC2 worker -> `orchestrator.run` -> `employee.claude_task` (risk write, approval required) -> guarded `claude -p` with cwd and sandbox root = `<data_dir>/employee/workspaces/<project key>` only. Usage limit / CLI missing => task `blocked` (resume with Run = RC2 retry); crash => `failed`; both keep RC2 task state, so nothing is re-planned or duplicated.
- On Run, `task.created_by` becomes the runner (RC2 authority rule); the requester is kept in `task.plan.employee.requested_by` and the audit chain.
- Audit events: `employee.submit`, `employee.run`, `employee.retry`, `employee.claude_run` (usage tokens/cost), `employee.usage_limit`. Ledger/finance rows are never put in prompts or status output.
- Not implemented (pending): dashboard "Employee" panel (frontend is a built SPA; API is ready), converting Claude's blocked Bash commands into RC2 approvals (blocked tools are listed as warnings), API-key mode (CLI mode only).

## Phase 2 rules (supersede the Phase 1 "created_by reassigned" rule)
- `task.created_by` is never changed by submit/run/retry. Runner goes to `plan.employee.run_by` (+`run_by_role`) and audit `employee.run {requester, runner}`.
- Tool permission is `employee.submit` (so a STAFF requester's task passes RC2's creator check); starting it needs `employee.run` (admin/owner); deciding approvals is OWNER only (wrapper on `approvals.decide` for every `employee.*` action).
- Profile = narrower of requester and runner: `restricted` (STAFF/VIEWER) = project files + python/pytest/git status|diff only (CLI allow-list AND PreToolUse hook `JONAH_GUARD_PROFILE`); `standard` = guarded profile. No ledger data ever enters prompt/workspace.
- Run/retry is refused (409, nothing executed) if the requester is missing/disabled, role downgraded below submit, or lost `work` access; a downgrade while waiting for approval also blocks execution (RC2 re-checks the creator).

| Requester | Runner | Profile | created_by after | Result |
|---|---|---|---|---|
| STAFF | MANAGER(admin) | restricted | STAFF | runs, owner approval needed |
| STAFF | OWNER | restricted | STAFF | runs, owner approval needed |
| MANAGER | MANAGER / OWNER | standard | MANAGER | runs, owner approval needed |
| OWNER | OWNER / MANAGER | standard | OWNER | runs, owner approval needed |
| VIEWER | any | - | - | cannot submit (403) |
| any | STAFF / VIEWER | - | - | cannot run (403) |
| requester lost access / disabled / downgraded | any | - | - | 409, nothing runs |

## Blocked-command approvals
Non-final Bash denials that are not on the hard deny-list/risky classes create one RC2 `Approval` (`employee.allow_command`, args `{task_id, command}`, args_hash via RC2) per exact command; never re-asked on the same task; OWNER-only; edited args are refused; forged status/decider rows are ignored; the approval is consumed (status `used`) before the run and only that exact `Bash(command)` is added for that task. Approval -> task auto-retried (still needs the normal owner approval of the main step).
## Dashboard
`frontend/src/pages/employee.tsx`, nav entry gated by permission `employee.view` (exists only when the flag is on). Server enforces everything; text is rendered as escaped React text.
