"""Persistent in-process scheduler. Each due schedule submits its instruction once per period (idempotent), then work is run.
Scheduled work obeys the same approval gates; nothing here can approve anything."""
import time, threading
from datetime import datetime

class Scheduler:
    def __init__(self, store, orch, clock=time.time):
        self.store, self.orch, self.clock = store, orch, clock

    def add(self, instruction, every_minutes):
        if every_minutes < 1: raise ValueError("every_minutes must be >= 1")
        db = self.store.db; n = db.execute("SELECT COUNT(*) FROM schedules").fetchone()[0] + 1; sid = f"S{n:03d}"
        db.execute("INSERT INTO schedules(id,instruction,every_minutes) VALUES(?,?,?)", (sid, instruction, every_minutes)); db.commit(); return sid

    def set_enabled(self, sid, on):
        self.store.db.execute("UPDATE schedules SET enabled=? WHERE id=?", (1 if on else 0, sid)); self.store.db.commit()

    def list(self): return [dict(r) for r in self.store.db.execute("SELECT * FROM schedules").fetchall()]

    def due(self):
        now = self.clock(); out = []
        for r in self.store.db.execute("SELECT * FROM schedules WHERE enabled=1").fetchall():
            last = float(r["last_run"] or 0)
            if now - last >= r["every_minutes"] * 60: out.append(r)
        return out

    def tick(self, run=True):
        """Submit due schedules. Marks last_run only after a successful submit; returns submitted ids."""
        done = []
        for r in self.due():
            period = int(self.clock() // (r["every_minutes"] * 60))
            res = self.orch.submit(f"{r['instruction']} (scheduled run {period})")   # period tag => one run per period, no duplicates
            if res["status"] == "queued":
                self.store.db.execute("UPDATE schedules SET last_run=? WHERE id=?", (str(self.clock()), r["id"])); self.store.db.commit(); done.append(r["id"])
        if run and done: self.orch.run_all()
        return done

    def loop(self, stop: threading.Event, poll=30):
        while not stop.is_set():
            try: self.tick()
            except Exception as e: self.orch.audit.log("scheduler", "error", {"error": str(e)[:300]}, "medium")
            stop.wait(poll)
