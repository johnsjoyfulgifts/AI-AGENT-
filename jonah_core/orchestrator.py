"""Main orchestrator: instruction -> project -> plan -> tasks -> agent runs -> checkpoint -> summary."""
import json, os, re
from concurrent.futures import ThreadPoolExecutor
from . import agents as ag
from .claude_client import agent_loop, ClaudeUnavailable, UsageLimit
from .claude_code_backend import denial_pattern

class Orchestrator:
    def __init__(self, store, executor, audit, claude, memory, projects_cfg, checkpoint_path, cc=None, workspace_root=None):
        self.cc, self.ws_root = cc, workspace_root
        self.store, self.ex, self.audit, self.claude, self.memory, self.cp = store, executor, audit, claude, memory, checkpoint_path
        with open(projects_cfg, encoding="utf-8") as f: self.projects = json.load(f)["projects"]

    def identify_project(self, text):
        t = text.lower(); best = None
        for name, p in self.projects.items():
            for a in [name.lower()] + p.get("aliases", []):
                if a in t and (best is None or len(a) > best[1]): best = (name, len(a))
        return best[0] if best else None

    def plan(self, instruction):
        proj = self.identify_project(instruction)
        ids = ag.route(instruction)
        return {"project": proj, "agents": ids, "stages": ag.stages(ids)}

    def submit(self, instruction, priority=3):
        pl = self.plan(instruction)
        if not pl["project"]:
            return {"status": "needs_owner_decision", "question": "Which project? Known: " + ", ".join(self.projects), "plan": pl}
        pid = self.store.project(pl["project"]); created = []
        for stage in pl["stages"]:
            for a in stage:
                tid, new = self.store.add_task(pid, f"[{a}] {instruction}", agent=a, priority=priority)
                created.append({"task": tid, "agent": a, "new": new})
        self.audit.log("orchestrator", "submit", {"instruction": instruction[:200], "project": pl["project"], "tasks": created})
        return {"status": "queued", "project": pl["project"], "tasks": created, "plan": pl}

    def _system(self, agent_id, project):
        a = ag.AGENTS[agent_id]; wk = self.projects[project]["workspace"]
        return (f"You are the {a['name']} for JONAH Personal AI Employee. Project: {project}. Workspace: {wk}. "
                f"Responsibilities: {a['responsibilities']}. Permissions: {a['permissions']}. Done when: {a['completion']}. "
                "Rules: do real work with tools, verify outputs by running tests, never invent business data/specs/policies (list them as PENDING owner decisions), "
                "never store or print secrets, never touch JONAH AI OS running installs. If a tool says BLOCKED for approval, continue other independent work and report it. "
                "Finish with a short summary: files changed, tests run, pending items.\n\nProject memory:\n" + self.memory.show("PROJECT_MEMORY.md")[-3000:])

    def backend(self):
        mode = self.claude.cfg.get("backend", "auto")
        if mode == "api" or (mode == "auto" and self.claude.has_credential()): return "api" if self.claude.has_credential() else None
        if mode in ("claude_code", "auto") and self.cc and self.cc.available(): return "claude_code"
        return None

    def _run_cc(self, task, proj):
        tid, a = task["id"], task["agent"]
        ws = os.path.join(self.ws_root, os.path.basename(self.projects[proj]["workspace"])); os.makedirs(ws, exist_ok=True)
        ws = self.ex.sb.resolve(ws)                                    # must be an approved folder
        extra = []
        for r in self.store.db.execute("SELECT id, action FROM approvals WHERE task_id=? AND status='approved' AND action LIKE 'cc:%'", (tid,)).fetchall():
            if self.store.is_approved(r["id"], r["action"]): extra.append(r["action"][3:])   # exact, signature-checked
        text, denials = self.cc.run(task["description"], ws, system=self._system(a, proj), extra_allow=extra, roots=self.ex.sb.roots, read_only=self.ex.sb.read_only)
        pending = []
        for d in denials:
            pat = denial_pattern(d)
            seen = self.store.db.execute("SELECT 1 FROM approvals WHERE task_id=? AND action=?", (tid, "cc:" + pat)).fetchone() if pat else True
            if pat and not seen:
                pending.append(self.store.request_approval(tid, "cc:" + pat, ["claude-code-denied"]))
                self.audit.log(a, "approval-requested", {"tool": d["tool"], "approval": pending[-1]}, "high")
        return text, pending

    def run_task(self, task):
        tid = task["id"]; a = task["agent"]
        proj = self.store.db.execute("SELECT name FROM projects WHERE id=?", (task["project_id"],)).fetchone()["name"]
        be = self.backend()
        if not be:
            self.store.set_status(tid, "blocked", error="No Claude access: set ANTHROPIC_API_KEY, or install/sign in to Claude Code CLI"); return "blocked"
        try:
            if be == "claude_code":
                text, pending = self._run_cc(task, proj)
                if pending:
                    self.store.set_status(tid, "awaiting_approval", outputs=[text[:2000]], error=f"needs owner approval: {pending}"); return "awaiting_approval"
                self.store.set_status(tid, "done", outputs=[text[:2000]]); self.audit.log(a, "task-done", {"task": tid, "backend": "claude_code"}); return "done"
            text, steps = agent_loop(self.claude, self.ex, self._system(a, proj), task["description"], tid, max_steps=self.claude.cfg["max_tool_steps"],
                                     tier="complex" if a in ("orchestrator", "security_engineer") else "routine")
            self.store.set_status(tid, "done", outputs=[text[:2000]], test_result=None); self.audit.log(a, "task-done", {"task": tid, "steps": steps}); return "done"
        except UsageLimit as e:
            self.store.set_status(tid, "blocked", error=str(e)); self.checkpoint(f"usage limit at {tid}"); return "blocked"
        except ClaudeUnavailable as e:
            self.store.set_status(tid, "failed", error=str(e)); return "failed"

    def run_all(self, workers=3):
        """Run queued tasks. Tasks within the same agent-stage are independent; QA/PM tasks are queued after, so ordering is by priority then id.
        Parallelism is used only for tasks of non-dependent agents."""
        self.store.recover_interrupted(); self.store.unblock_all(); results = {}
        while True:
            batch = []
            while len(batch) < workers:
                t = self.store.claim_next()
                if not t: break
                if t["agent"] in ("qa_engineer", "project_manager") and batch: self.store.db.execute("UPDATE tasks SET status='queued' WHERE id=?", (t["id"],)); self.store.db.commit(); break
                batch.append(t)
                if t["agent"] in ("qa_engineer", "project_manager"): break
            if not batch: break
            with ThreadPoolExecutor(len(batch)) as pool:
                for t, r in zip(batch, pool.map(self.run_task, batch)): results[t["id"]] = r
            if all(r == "blocked" for r in results.values()) and not self.store.db.execute("SELECT 1 FROM tasks WHERE status='queued'").fetchone(): break
            if any(r == "blocked" for r in results.values()): break
        self.checkpoint("run_all finished"); return results

    def checkpoint(self, note=""):
        s = self.store.summary()
        with open(self.cp, "w", encoding="utf-8") as f:
            f.write("# Continuation Checkpoint\n\n" + f"- Note: {note}\n- Tasks by status: {s['tasks_by_status']}\n- Pending approvals: {[a['id'] for a in s['pending_approvals']]}\n"
                    f"- Failed: {[x['id'] for x in s['failed']]}\n- Next: resume with `jonah run` (queued/blocked tasks continue; done tasks are never repeated)\n")
