"""Tamper-evident audit log: JSONL, each entry hash-chained to the previous one."""
import hashlib, json, os, threading, time

class AuditLog:
    def __init__(self, path):
        self.path = path; self._lock = threading.Lock()
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self._last = self._tail()

    def _tail(self):
        h = "0" * 64
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    if line.strip(): h = json.loads(line)["hash"]
        return h

    def log(self, actor, action, detail=None, risk="low"):
        with self._lock:
            e = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "actor": actor, "action": action, "risk": risk,
                 "detail": detail or {}, "prev": self._last}
            e["hash"] = hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest()
            with open(self.path, "a", encoding="utf-8") as f: f.write(json.dumps(e) + "\n")
            self._last = e["hash"]; return e

    def verify(self):
        prev = "0" * 64; n = 0
        if not os.path.exists(self.path): return True, 0
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                if not line.strip(): continue
                e = json.loads(line); h = e.pop("hash")
                if e["prev"] != prev or hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest() != h:
                    return False, n
                prev = h; n += 1
        return True, n
