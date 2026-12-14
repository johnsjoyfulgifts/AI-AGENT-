# JONAH AI OS <-> Personal AI Employee integration (DESIGN — not implemented; RC2 source not yet audited)
Principle: JONAH AI OS keeps all existing modules; the Personal AI Employee is added alongside and talks to it only through a narrow, authenticated, local API. No RC2 file is replaced.
1. **Shared IDs/state:** AI Employee `Store` (tasks/projects/approvals/audit) is the single task source. JONAH AI OS Command Center reads it via a read-only local endpoint (`GET /api/summary`) and shows the existing dashboard cards (projects, tasks, approvals, failed, backup status). Mapping to RC2's own task tables is decided AFTER the RC2 schema audit.
2. **Auth:** reuse RC2 login/roles. Roles map: OWNER = approve/deny + all; MANAGER = submit + run + view; STAFF = submit/view own projects; VIEWER = read-only. Approve/deny requires OWNER only. Finance project data restricted by role (see privacy leak review).
3. **Actions:** RC2 -> `POST /task` (CSRF + session) ; AI Employee never writes RC2 DB directly; RC2 production/trial data is read only through approved export folders.
4. **Deployment:** side-by-side in a separate dev folder first; cut-over only with owner approval.
Blocked until laptop audit: RC2 schema, role model, finance-task leak reproduction (step 4), Windows agent/scheduler reuse.
