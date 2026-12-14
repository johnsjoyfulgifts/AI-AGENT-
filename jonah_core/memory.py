"""Persistent human-readable memory. Never stores credentials; user can view/correct entries."""
import os, re, time
FILES = ["USER_PROFILE.md", "PROJECT_MEMORY.md"]
SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|api[_-]?key\s*[:=]\s*\S+|password\s*[:=]\s*\S+|token\s*[:=]\s*\S{12,}|-----BEGIN [A-Z ]*PRIVATE KEY)", re.I)

class Memory:
    def __init__(self, root):
        self.root = root; os.makedirs(root, exist_ok=True)
        for f, h in (("USER_PROFILE.md", "# User Profile\n\n_Only facts the owner has stated._\n"), ("PROJECT_MEMORY.md", "# Project Memory\n\n")):
            if not os.path.exists(self._p(f)):
                with open(self._p(f), "w", encoding="utf-8") as fh: fh.write(h)
    def _p(self, f): return os.path.join(self.root, f)
    def remember(self, file, text, source="owner"):
        if SECRET.search(text): raise ValueError("refusing to store credential-like text in memory")
        with open(self._p(file), "a", encoding="utf-8") as f: f.write(f"- [{time.strftime('%Y-%m-%d')}] ({source}) {text}\n")
    def show(self, file):
        with open(self._p(file), encoding="utf-8") as f: return f.read()
    def forget(self, file, contains):
        with open(self._p(file), encoding="utf-8") as f: lines = f.read().splitlines(True)
        keep = [l for l in lines if not (l.startswith("- [") and contains.lower() in l.lower())]
        with open(self._p(file), "w", encoding="utf-8") as f: f.writelines(keep)
        return len(lines) - len(keep)
