"""Local execution engine: sandboxed files, allow-listed commands, backups, zip, checksums, rollback."""
import hashlib, io, json, os, re, shlex, shutil, subprocess, sys, tarfile, time, zipfile
from .risk import classify
from . import crypto
from .sandbox import AccessDenied, is_drive_relative

ALLOWED_EXE = {"python", "python3", "pytest", "pip", "node", "npm", "git", "ls", "dir", "cat", "type", "echo", "pwd", "wc", "head", "tail", "grep", "tar", "unzip", "true", "false"}
SAFE_SUB = {"pip": {"list", "show", "freeze", "check", "--version"}, "npm": {"test", "run", "ls", "list", "--version", "view"}}   # no install/publish/exec (remote code)
SAFE_GIT = {"status", "diff", "log", "add", "commit", "branch", "checkout", "show", "stash", "restore", "init"}
SECRET_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH", re.I)

SHELL_META = re.compile(r"[;&|<>`\n*?\[\]{}$%]|\$\(")     # chaining, redirection, expansion, globs: all denied

def vet_command(command, sb, cwd):
    """Shared by API-mode executor and the Claude Code guard. Returns argv or raises AccessDenied. Every non-flag argument that could be a
    path (contains a separator/dot/colon, starts with ~, or exists relative to cwd) is resolved through the sandbox against cwd."""
    if SHELL_META.search(command): raise AccessDenied("shell chaining/redirection/expansion/glob characters not allowed")
    argv = shlex.split(command, posix=(os.name != "nt"))
    argv = [a[1:-1] if len(a) > 1 and a[0] == a[-1] and a[0] in "\"'" else a for a in argv]
    if not argv: raise ValueError("empty command")
    for a in argv[1:]:
        cand = a.split("=", 1)[1] if a.startswith("-") and "=" in a else (None if a.startswith("-") else a)
        if not cand: continue
        pathish = any(c in cand for c in "/\\.:") or cand.startswith("~") or os.path.exists(os.path.join(cwd, cand))
        if os.name == "nt" and is_drive_relative(cand): raise AccessDenied(f"drive-relative path not allowed: {cand}")
        if pathish: sb.resolve(os.path.expanduser(cand) if cand.startswith("~") else (cand if os.path.isabs(cand) else os.path.join(cwd, cand)))
    return argv

def exe_problem(argv):
    """Reason string if the executable/subcommand is not allowed, else None. Shared by executor and Claude Code guard."""
    exe = os.path.basename(argv[0]).lower().removesuffix(".exe")
    if exe not in ALLOWED_EXE: return f"executable not allow-listed: {exe}"
    if exe == "git" and (len(argv) < 2 or argv[1] not in SAFE_GIT): return "git subcommand not allowed"
    if exe in SAFE_SUB and (len(argv) < 2 or argv[1] not in SAFE_SUB[exe]): return f"{exe} subcommand not allowed (install/exec/publish blocked)"
    if exe in ("python", "python3") and "-c" in argv[1:2]: return "inline python blocked"
    if exe in ("python", "python3") and "-m" in argv[1:2] and len(argv) > 2 and argv[2] in ("pip", "ensurepip"): return "pip via python -m blocked"
    return None

class ApprovalRequired(Exception):
    def __init__(self, approval_id, risks): super().__init__(f"approval {approval_id} required for {risks}"); self.approval_id = approval_id; self.risks = risks

class Executor:
    def __init__(self, sandbox, store, audit, backup_dir, actor="executor"):
        self.sb, self.store, self.audit, self.backup_dir, self.actor = sandbox, store, audit, backup_dir, actor
        os.makedirs(backup_dir, exist_ok=True)

    def _gate(self, task_id, action, risks, approval_id):
        if not risks: return
        if approval_id and self.store.is_approved(approval_id, action):
            self.audit.log(self.actor, "risky-action-approved", {"action": action, "approval": approval_id, "risks": risks}, "high"); return
        aid = self.store.request_approval(task_id, action, risks)
        self.audit.log(self.actor, "approval-requested", {"action": action, "approval": aid, "risks": risks}, "high")
        raise ApprovalRequired(aid, risks)

    # ---- files
    def read(self, path, max_bytes=2_000_000):
        p = self.sb.resolve(path)
        with open(p, "rb") as f: data = f.read(max_bytes)
        self.audit.log(self.actor, "read", {"path": p}); return data.decode("utf-8", "replace")

    def write(self, path, text, task_id=None):
        p = self.sb.resolve(path, write=True)
        if os.path.exists(p): self.backup([p])           # backup before overwrite
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f: f.write(text)
        self.audit.log(self.actor, "write", {"path": p, "sha256": self.sha256(p)}); return p

    def search(self, root, needle, limit=50):
        base = self.sb.resolve(root); hits = []
        for d, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x.lower() not in {".git", "node_modules", "__pycache__"}]
            for fn in files:
                try: p = self.sb.resolve(os.path.join(d, fn))
                except AccessDenied: continue
                if needle.lower() in fn.lower(): hits.append(p)
                else:
                    try:
                        with open(p, "rb") as f:
                            if needle.lower().encode() in f.read(500_000).lower(): hits.append(p)
                    except OSError: pass
                if len(hits) >= limit: return hits
        return hits

    def delete(self, path, task_id=None, approval_id=None):
        p = self.sb.resolve(path, write=True); self._gate(task_id, f"delete:{p}", ["delete"], approval_id)
        self.backup([p]); (shutil.rmtree if os.path.isdir(p) else os.remove)(p); self.audit.log(self.actor, "delete", {"path": p}, "high")

    # ---- commands
    def run(self, command, cwd=None, task_id=None, approval_id=None, timeout=300):
        risks = classify(command); self._gate(task_id, f"run:{command}", risks, approval_id)
        wd = self.sb.resolve(cwd or ".")
        argv = vet_command(command, self.sb, wd)
        exe = os.path.basename(argv[0]).lower().removesuffix(".exe")
        prob = exe_problem(argv)
        if prob: raise AccessDenied(prob)
        if exe == "echo": self.audit.log(self.actor, "run", {"cmd": command, "cwd": wd, "code": 0}, "low"); return 0, " ".join(argv[1:]) + "\n"   # builtin on Windows
        if exe in ("python", "python3", "pytest", "pip"):               # no 'python3' on Windows; always use this interpreter
            argv = [sys.executable] + (["-m", exe] if exe in ("pytest", "pip") else []) + argv[1:]
        env = {k: v for k, v in os.environ.items() if not SECRET_ENV.search(k)}
        t0 = time.time()
        try: r = subprocess.run(argv, cwd=wd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env, shell=False); code, out = r.returncode, (r.stdout + r.stderr)
        except subprocess.TimeoutExpired: code, out = 124, "timeout"
        except FileNotFoundError: code, out = 127, f"command not found: {exe}"
        self.audit.log(self.actor, "run", {"cmd": command, "cwd": wd, "code": code, "secs": round(time.time() - t0, 2)}, "medium")
        return code, out[-20000:]

    # ---- backup / zip / integrity
    @staticmethod
    def sha256(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
        return h.hexdigest()

    def backup(self, paths):
        name = os.path.join(self.backup_dir, f"bk-{time.strftime('%Y%m%d-%H%M%S')}-{int(time.time()*1000)%1000:03d}.tar.gz")
        manifest = {}
        with tarfile.open(name, "w:gz") as t:
            for i, p in enumerate(paths):
                rp = self.sb.resolve(p); manifest[f"n{i}"] = rp; t.add(rp, arcname=f"n{i}")
            data = json.dumps(manifest).encode(); ti = tarfile.TarInfo("manifest.json"); ti.size = len(data); t.addfile(ti, io.BytesIO(data))
        self.audit.log(self.actor, "backup", {"archive": name, "paths": list(manifest.values())}); return name

    def backup_encrypted(self, paths):
        """Backup then encrypt (AES-256-GCM); the plaintext archive is removed. Raises CryptoUnavailable if passphrase/library missing."""
        plain = self.backup(paths)
        try: out = crypto.encrypt_file(plain, plain + ".enc")
        finally:
            if os.path.exists(plain + ".enc"): os.remove(plain)
        self.audit.log(self.actor, "backup-encrypted", {"archive": out}); return out

    def rollback_encrypted(self, enc_archive):
        tmp = enc_archive[:-4] + ".tmp.tar.gz"
        try: crypto.decrypt_file(enc_archive, tmp); self.rollback(tmp)
        finally:
            if os.path.exists(tmp): os.remove(tmp)

    def rollback(self, archive):
        """Restore to original locations recorded in the archive manifest; every target re-checked by the sandbox."""
        with tarfile.open(archive) as t:
            manifest = json.loads(t.extractfile("manifest.json").read())
            for m in t.getmembers():
                if not m.isfile() or m.name == "manifest.json": continue
                key, _, rest = m.name.partition("/")
                if key not in manifest or ".." in rest.split("/"): raise AccessDenied(f"bad archive member {m.name}")
                target = self.sb.resolve(os.path.join(manifest[key], *rest.split("/")) if rest else manifest[key], write=True)
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as f: f.write(t.extractfile(m).read())
        self.audit.log(self.actor, "rollback", {"archive": archive}, "medium")

    def make_zip(self, src, out_zip):
        s = self.sb.resolve(src); o = self.sb.resolve(out_zip, write=True)
        with zipfile.ZipFile(o, "w", zipfile.ZIP_DEFLATED) as z:
            for d, dirs, files in os.walk(s):
                dirs[:] = [x for x in dirs if x not in {".git", "__pycache__"}]
                for fn in files:
                    fp = os.path.join(d, fn)
                    try: self.sb.resolve(fp)
                    except AccessDenied: continue
                    z.write(fp, os.path.relpath(fp, s))
        digest = self.sha256(o)
        with open(o + ".sha256", "w") as f: f.write(f"{digest}  {os.path.basename(o)}\n")
        self.audit.log(self.actor, "zip", {"zip": o, "sha256": digest}); return o, digest

    def verify_zip(self, zip_path):
        z = self.sb.resolve(zip_path)
        with open(z + ".sha256") as f: want = f.read().split()[0]
        return self.sha256(z) == want and zipfile.ZipFile(z).testzip() is None
