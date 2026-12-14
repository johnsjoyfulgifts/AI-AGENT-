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
