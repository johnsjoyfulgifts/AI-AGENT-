# JONAH Personal AI Employee v1.0 — architecture (built core)
User -> dashboard (`python -m jonah_core serve`, 127.0.0.1, token+CSRF) or CLI -> Orchestrator (project detect, route, plan, tasks)
-> Claude engine (`claude_client.py`, Messages API + tool use, key from env only) -> 12 agents (`agents.py`)
-> Executor (sandboxed files, allow-listed commands, backup/rollback, zip+sha256) -> Store (projects/tasks/approvals, shared IDs) + Audit (hash-chained) + Memory.
- **One state:** all components use `Store` task IDs; `add_task` is idempotent (duplicate prevention); `claim_next` is atomic; transitions validated; retry limit 3.
- **Approvals:** risky commands/deletes raise `ApprovalRequired`, create an HMAC-signed request; only the owner endpoint (`/approve`) can decide; agents cannot self-approve; approvals bind to the exact action.
- **Recovery:** `recover_interrupted`, `unblock_all`, checkpoint file after every run, usage-limit -> task blocked + checkpoint; done tasks never rerun.
- **New business without code:** add to `config/projects.json`.
- **Credentials:** `ANTHROPIC_API_KEY` environment variable only (API-console key; a Claude.ai subscription is a separate product and not an API credential). Subscription-based work continues through Claude Code sessions as before.
