"""Wiring + local dashboard server (127.0.0.1 only, token auth, CSRF, rate limit, security headers)."""
import hmac, html, json, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from .audit import AuditLog
from .claude_client import Claude
from .claude_code_backend import ClaudeCodeRunner
from .executor import Executor
from .memory import Memory
from .orchestrator import Orchestrator
from .sandbox import Sandbox
from .store import Store

def build(base, roots=None, read_only=()):
    base = os.path.abspath(base); d = os.path.join(base, "data"); os.makedirs(d, exist_ok=True)
    roots = roots or [os.path.join(base, "workspaces")]
    for r in roots: os.makedirs(r, exist_ok=True)
    sb = Sandbox(roots, read_only); audit = AuditLog(os.path.join(d, "audit.jsonl")); store = Store(os.path.join(d, "jonah.db"))
    ex = Executor(sb, store, audit, os.path.join(d, "backups")); mem = Memory(os.path.join(base, "memory"))
    cl = Claude(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "claude.json"), os.path.join(d, "usage.json"))
    orch = Orchestrator(store, ex, audit, cl, mem, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "projects.json"), os.path.join(base, "CONTINUATION_CHECKPOINT.md"), cc=ClaudeCodeRunner(os.path.join(d, "usage.json")), workspace_root=roots[0])
    return dict(sandbox=sb, audit=audit, store=store, executor=ex, memory=mem, claude=cl, orch=orch)

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>JONAH Personal AI Employee</title>
<style>body{font-family:system-ui,'Noto Sans Tamil',sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1a1a1a}
input[type=text]{width:100%%;padding:.8rem;font-size:1.1rem;border:2px solid #345;border-radius:8px}button{padding:.5rem 1rem;margin:.3rem 0}
.card{border:1px solid #ccd;border-radius:8px;padding:.8rem;margin:.6rem 0}.warn{background:#fff4e0}table{border-collapse:collapse;width:100%%}td,th{border-bottom:1px solid #ddd;padding:.3rem;text-align:left}</style>
<h1>JONAH Personal AI Employee</h1>
<p>Claude: <b>%(claude)s</b> &middot; Local agent: <b>connected (sandboxed)</b> &middot; Tokens today: %(tok)s</p>
<form method=post action=/task><input type=hidden name=csrf value="%(csrf)s"><input type=text name=instruction placeholder="Enna work pannanum?" autofocus required maxlength=2000>
<button>Add task</button></form>
<form method=post action=/run><input type=hidden name=csrf value="%(csrf)s"><button>Run queued work now</button> %(running)s</form>%(msg)s
<h2>Approval requests</h2>%(appr)s<h2>Projects &amp; tasks</h2>%(tasks)s<h2>Failed / blocked</h2>%(fail)s"""

def make_handler(ctx, token):
    csrf = secrets.token_hex(16); hits = {}; lock = threading.Lock(); runner = {"thread": None}
    def start_run():
        """Single-flight background run: a second click while running does nothing (no duplicate execution)."""
        with lock:
            t = runner["thread"]
            if t and t.is_alive(): return False
            runner["thread"] = threading.Thread(target=ctx["orch"].run_all, daemon=True); runner["thread"].start(); return True
    ctx["_runner"] = runner
    def esc(x): return html.escape(str(x))
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, body, ctype="text/html; charset=utf-8", extra=()):
            b = body.encode(); self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
            for k, v in (("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'"), ("X-Frame-Options", "DENY"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), ("Cache-Control", "no-store"), *extra):
                self.send_header(k, v)
            self.end_headers(); self.wfile.write(b)
        def _authed(self):
            c = self.headers.get("Cookie", ""); got = next((p.split("=", 1)[1] for p in c.split("; ") if p.startswith("jt=")), "")
            return hmac.compare_digest(got, token)
        def _limited(self):
            with lock:
                now = time.time(); h = [t for t in hits.get(self.client_address[0], []) if now - t < 60]; h.append(now); hits[self.client_address[0]] = h
                return len(h) > 120
        def do_GET(self):
            if self._limited(): return self._send(429, "slow down")
            if self.path.startswith("/login"):
                q = parse_qs(self.path.partition("?")[2])
                if hmac.compare_digest(q.get("t", [""])[0], token):
                    return self._send(200, "Logged in. <a href=/>Open</a>", extra=[("Set-Cookie", f"jt={token}; HttpOnly; SameSite=Strict; Path=/")])
                return self._send(403, "denied")
            if not self._authed(): return self._send(401, "Open the login link printed in the terminal.")
            self._send(200, self.render(""))
        def do_POST(self):
            if self._limited(): return self._send(429, "slow down")
            if not self._authed(): return self._send(401, "login required")
            n = int(self.headers.get("Content-Length", 0))
            if n > 10_000: return self._send(413, "too large")
            f = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}
            if not hmac.compare_digest(f.get("csrf", ""), csrf): return self._send(403, "bad csrf")
            if self.path == "/task":
                r = ctx["orch"].submit(f.get("instruction", "")[:2000])
                msg = f"<div class=card>Queued {len(r['tasks'])} task(s) for <b>{esc(r['project'])}</b>: {esc([t['agent'] for t in r['tasks']])}</div>" if r["status"] == "queued" else f"<div class='card warn'>{esc(r['question'])}</div>"
                return self._send(200, self.render(msg))
            if self.path == "/run":
                started = start_run(); ctx["audit"].log("owner", "run-queued-work", {"started": started})
                return self._send(200, self.render("<div class=card>Work started in background. Refresh to see progress.</div>" if started else "<div class='card warn'>Already running.</div>"))
            if self.path in ("/approve", "/deny"):
                try: ctx["store"].decide(f.get("id", ""), self.path == "/approve"); ctx["audit"].log("owner", self.path[1:], {"approval": f.get("id")}, "high")
                except ValueError: pass
                return self._send(200, self.render(""))
            self._send(404, "not found")
        def render(self, msg):
            s = ctx["store"].summary(); u, _ = ctx["claude"].usage()
            appr = "".join(f"<div class='card warn'><b>{esc(a['id'])}</b> {esc(a['action'])} <i>{esc(a['risks'])}</i><form method=post action=/approve style=display:inline><input type=hidden name=csrf value={csrf}><input type=hidden name=id value={esc(a['id'])}><button>Approve</button></form><form method=post action=/deny style=display:inline><input type=hidden name=csrf value={csrf}><input type=hidden name=id value={esc(a['id'])}><button>Deny</button></form></div>" for a in s["pending_approvals"]) or "None"
            rows = ctx["store"].db.execute("SELECT t.id,p.name,t.agent,t.status,t.description FROM tasks t JOIN projects p ON p.id=t.project_id ORDER BY t.id DESC LIMIT 30").fetchall()
            tasks = "<table><tr><th>Task<th>Project<th>Agent<th>Status<th>Work</tr>" + "".join(f"<tr><td>{esc(r[0])}<td>{esc(r[1])}<td>{esc(r[2])}<td>{esc(r[3])}<td>{esc(r[4][:80])}</tr>" for r in rows) + "</table>" if rows else "No tasks yet."
            fail = "".join(f"<div class=card>{esc(x['id'])}: {esc(x['error'])}</div>" for x in s["failed"]) or "None"
            return PAGE % dict(claude={"api": "ready (API key)", "claude_code": "ready (Claude Code login, no API key)", None: "not configured"}[ctx["orch"].backend()], tok=u["input"] + u["output"], running=("<b>(running...)</b>" if (runner["thread"] and runner["thread"].is_alive()) else ""), csrf=csrf, msg=msg, appr=appr, tasks=tasks, fail=fail)
    return H

def serve(base, port=8765):
    ctx = build(base); token = secrets.token_urlsafe(24)
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(ctx, token))   # loopback only
    print(f"Open: http://127.0.0.1:{port}/login?t={token}"); srv.serve_forever()
