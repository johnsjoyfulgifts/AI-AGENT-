"""Single source of truth: projects, tasks, approvals (SQLite; schema is Postgres-portable)."""
import hashlib, hmac, json, os, secrets, sqlite3, threading, time

STATUSES = ("queued", "running", "awaiting_approval", "blocked", "failed", "done")
TRANSITIONS = {"queued": {"running", "blocked"}, "running": {"done", "failed", "awaiting_approval", "blocked"},
               "awaiting_approval": {"running", "queued", "blocked", "failed"}, "blocked": {"queued"}, "failed": {"queued"}, "done": set()}
MAX_RETRIES = 3

class _Res:
    def __init__(self, rows, rowcount): self._r, self.rowcount, self._i = rows, rowcount, 0
    def fetchone(self):
        if self._i < len(self._r): self._i += 1; return self._r[self._i - 1]
    def fetchall(self): r = self._r[self._i:]; self._i = len(self._r); return r

class _LockedDB:
    """Serialises all access to the shared sqlite connection (worker threads)."""
    def __init__(self, conn): self.c, self.lock = conn, threading.RLock()
    def execute(self, sql, params=()):
        with self.lock:
            cur = self.c.execute(sql, params); return _Res(cur.fetchall() if cur.description else [], cur.rowcount)
    def executescript(self, sql):
        with self.lock: self.c.executescript(sql)
    def commit(self):
        with self.lock: self.c.commit()

class Store:
    def __init__(self, path, secret_path=None):
        conn = sqlite3.connect(path, check_same_thread=False); conn.row_factory = sqlite3.Row; self.db = _LockedDB(conn)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, status TEXT DEFAULT 'active', created TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, project_id TEXT REFERENCES projects(id), description TEXT NOT NULL,
          priority INTEGER DEFAULT 3, agent TEXT, status TEXT DEFAULT 'queued', idem TEXT UNIQUE, retries INTEGER DEFAULT 0,
          started TEXT, completed TEXT, outputs TEXT DEFAULT '[]', test_result TEXT, error TEXT);
        CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, task_id TEXT, action TEXT NOT NULL, risks TEXT, status TEXT DEFAULT 'pending',
          decided TEXT, sig TEXT);
        CREATE TABLE IF NOT EXISTS schedules(id TEXT PRIMARY KEY, instruction TEXT NOT NULL, every_minutes INTEGER NOT NULL, enabled INTEGER DEFAULT 1, last_run TEXT);
        """)
        self._lock = threading.RLock()
        self.secret_path = secret_path or path + ".key"
        if not os.path.exists(self.secret_path):
            fd = os.open(self.secret_path, os.O_WRONLY | os.O_CREAT, 0o600)
            with os.fdopen(fd, "w") as f: f.write(secrets.token_hex(32))
        with open(self.secret_path) as f: self._key = f.read().strip().encode()

    def close(self):
        with self.db.lock: self.db.c.close()

    def _now(self): return time.strftime("%Y-%m-%dT%H:%M:%S")
    def _id(self, prefix, table):
        n = self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] + 1
        return f"{prefix}{n:04d}"

    def project(self, name):
        r = self.db.execute("SELECT id FROM projects WHERE name=?", (name,)).fetchone()
        if r: return r["id"]
        pid = self._id("P", "projects"); self.db.execute("INSERT INTO projects VALUES(?,?,?,?)", (pid, name, "active", self._now())); self.db.commit(); return pid

    def add_task(self, project_id, description, agent=None, priority=3):
        """Idempotent: same project+description while not finished returns the existing task (duplicate prevention)."""
        idem = hashlib.sha256(f"{project_id}|{description.strip().lower()}".encode()).hexdigest()
        r = self.db.execute("SELECT id, status FROM tasks WHERE idem=?", (idem,)).fetchone()
        if r:
            if r["status"] != "done": return r["id"], False
            idem += f"|{self._now()}|{secrets.token_hex(2)}"
        tid = self._id("T", "tasks")
        self.db.execute("INSERT INTO tasks(id,project_id,description,priority,agent,idem) VALUES(?,?,?,?,?,?)", (tid, project_id, description, priority, agent, idem))
        self.db.commit(); return tid, True

    def claim_next(self):
        """Atomic claim so two workers never run the same task."""
        with self._lock:
            r = self.db.execute("SELECT id FROM tasks WHERE status='queued' ORDER BY priority, id LIMIT 1").fetchone()
            if not r: return None
            cur = self.db.execute("UPDATE tasks SET status='running', started=? WHERE id=? AND status='queued'", (self._now(), r["id"])); self.db.commit()
            return self.get(r["id"]) if cur.rowcount else None

    def unblock_all(self):
        """blocked -> queued; awaiting_approval -> queued once none of its approvals is still pending (approved OR denied)."""
        self.db.execute("UPDATE tasks SET status='queued' WHERE status='blocked'")
        self.db.execute("UPDATE tasks SET status='queued' WHERE status='awaiting_approval' AND id NOT IN (SELECT task_id FROM approvals WHERE status='pending' AND task_id IS NOT NULL)")
        self.db.commit()

    def set_status(self, tid, new, **kw):
        t = self.get(tid)
        if new not in TRANSITIONS[t["status"]]: raise ValueError(f"illegal transition {t['status']} -> {new}")
        if new == "queued" and t["status"] == "failed":
            if t["retries"] >= MAX_RETRIES: raise ValueError("retry limit reached")
            self.db.execute("UPDATE tasks SET retries=retries+1 WHERE id=?", (tid,))
        sets = ["status=?"]; vals = [new]
        if new == "done": sets.append("completed=?"); vals.append(self._now())
        for k in ("outputs", "test_result", "error"):
            if k in kw: sets.append(f"{k}=?"); vals.append(json.dumps(kw[k]) if k == "outputs" else kw[k])
        self.db.execute(f"UPDATE tasks SET {','.join(sets)} WHERE id=?", (*vals, tid)); self.db.commit()

    def get(self, tid):
        r = self.db.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        if not r: raise KeyError(tid)
        return r

    def recover_interrupted(self):
        """After a crash/limit: running tasks go back to queued (retry-counted)."""
        self.db.execute("UPDATE tasks SET status='queued', retries=retries+1 WHERE status='running' AND retries<?", (MAX_RETRIES,))
        self.db.execute("UPDATE tasks SET status='failed', error='interrupted; retry limit' WHERE status='running'"); self.db.commit()

    # approvals: the signature binds id+action+decision; only the owner channel holds decide()
    def _sig(self, aid, action, status): return hmac.new(self._key, f"{aid}|{action}|{status}".encode(), hashlib.sha256).hexdigest()
    def request_approval(self, task_id, action, risks):
        aid = self._id("A", "approvals"); self.db.execute("INSERT INTO approvals(id,task_id,action,risks,sig) VALUES(?,?,?,?,?)", (aid, task_id, action, json.dumps(risks), self._sig(aid, action, "pending")))
        self.db.commit(); return aid
    def decide(self, aid, approve):
        a = self.db.execute("SELECT * FROM approvals WHERE id=?", (aid,)).fetchone()
        if not a or a["status"] != "pending": raise ValueError("not pending")
        st = "approved" if approve else "denied"
        self.db.execute("UPDATE approvals SET status=?, decided=?, sig=? WHERE id=?", (st, self._now(), self._sig(aid, a["action"], st), aid)); self.db.commit()
    def is_approved(self, aid, action):
        a = self.db.execute("SELECT * FROM approvals WHERE id=?", (aid,)).fetchone()
        return bool(a and a["status"] == "approved" and a["action"] == action and hmac.compare_digest(a["sig"], self._sig(aid, action, "approved")))

    def summary(self):
        q = lambda s, *a: self.db.execute(s, a).fetchall()
        return {"projects": [dict(r) for r in q("SELECT * FROM projects")],
                "tasks_by_status": {r[0]: r[1] for r in q("SELECT status, COUNT(*) FROM tasks GROUP BY status")},
                "pending_approvals": [dict(r) for r in q("SELECT id,task_id,action,risks FROM approvals WHERE status='pending'")],
                "failed": [dict(r) for r in q("SELECT id,description,error FROM tasks WHERE status='failed'")]}
