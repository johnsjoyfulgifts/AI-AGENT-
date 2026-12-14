import json, os, shutil, sys, tempfile, threading, unittest, urllib.request, urllib.error

def wr(p, s='', mode='w'):
    with open(p, mode, **({} if 'b' in mode else {'encoding': 'utf-8'})) as f: f.write(s)
def rd(p):
    with open(p, encoding='utf-8') as f: return f.read()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from jonah_core.sandbox import Sandbox, AccessDenied
from jonah_core.audit import AuditLog
from jonah_core.store import Store
from jonah_core.risk import classify
from jonah_core.executor import Executor, ApprovalRequired
from jonah_core.memory import Memory
from jonah_core import agents as ag, app
from jonah_core.claude_client import Claude, ClaudeUnavailable, UsageLimit, agent_loop

class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.ws = os.path.join(self.d, "ws"); os.makedirs(self.ws)
        self.orig = os.path.join(self.d, "orig"); os.makedirs(self.orig)
        self.ctx = app.build(self.d, roots=[self.ws, self.orig], read_only=[self.orig])
        self.ex = self.ctx["executor"]; self.store = self.ctx["store"]
    def tearDown(self): self.store.close(); shutil.rmtree(self.d, ignore_errors=True)

class TestSandbox(Base):
    def test_root_inside_appdata_dir_allowed_but_subdir_blocked(self):   # Windows regression: temp/user dirs live under AppData
        root = os.path.join(self.d, "AppData", "Local", "proj"); os.makedirs(os.path.join(root, ".ssh"))
        sb = Sandbox([root]); wr(os.path.join(root, "ok.txt"), "x"); sb.resolve("ok.txt")
        with self.assertRaises(AccessDenied): sb.resolve(".ssh/k")
        with self.assertRaises(AccessDenied): sb.resolve("f.txt:stream")
        with self.assertRaises(AccessDenied): sb.resolve("NUL.txt")
    def test_case_insensitive_roots_on_windows(self):
        if os.name != "nt": self.skipTest("Windows only")
        sb = Sandbox([self.ws]); sb.resolve(self.ws.upper() + "\\x.txt")
    def test_dir_backup_rollback(self):
        os.makedirs(os.path.join(self.ws, "d", "sub")); wr(os.path.join(self.ws, "d", "sub", "a.txt"), "orig")
        bk = self.ex.backup(["d"]); wr(os.path.join(self.ws, "d", "sub", "a.txt"), "changed"); self.ex.rollback(bk)
        self.assertEqual(rd(os.path.join(self.ws, "d", "sub", "a.txt")), "orig")

    def test_traversal_blocked(self):
        for p in ["../etc/passwd", "/etc/passwd", self.ws + "/../outside.txt"]:
            with self.assertRaises(AccessDenied): self.ex.read(p)
    def test_symlink_escape_blocked(self):
        try: os.symlink(os.path.dirname(self.d), os.path.join(self.ws, "lnk"), target_is_directory=True)
        except OSError: self.skipTest("symlink needs privilege on this Windows account")
        with self.assertRaises(AccessDenied): self.ex.read("lnk/anything")
    def test_credential_files_blocked(self):
        for n in [".env", "id_rsa", "my_passwords.txt", "server.pem"]:
            wr(os.path.join(self.ws, n))
            with self.assertRaises(AccessDenied): self.ex.read(n)
    def test_original_readonly(self):
        wr(os.path.join(self.orig, "a.txt"), "x")
        self.assertEqual(self.ex.read(os.path.join(self.orig, "a.txt")), "x")
        with self.assertRaises(AccessDenied): self.ex.write(os.path.join(self.orig, "a.txt"), "y")
        with self.assertRaises(AccessDenied): self.ex.delete(os.path.join(self.orig, "a.txt"))
    def test_null_byte(self):
        with self.assertRaises(AccessDenied): self.ex.read("a\x00b")

class TestExec(Base):
    def test_write_backup_rollback(self):
        p = self.ex.write("f.txt", "v1"); self.ex.write("f.txt", "v2")
        bk = sorted(os.listdir(self.ex.backup_dir))[-1]
        self.ex.rollback(os.path.join(self.ex.backup_dir, bk)); self.assertEqual(rd(p), "v1")
    def test_run_allowlist(self):
        self.assertEqual(self.ex.run("echo hi")[0], 0)
        for c in ["curl http://x", "powershell ls", "python -c 'print(1)'", "git push origin x", "cat /etc/passwd"]:
            with self.assertRaises((AccessDenied, ApprovalRequired)): self.ex.run(c)
    def test_secret_env_scrubbed(self):
        os.environ["MY_API_KEY"] = "s3cret"
        wr(os.path.join(self.ws, "e.py"), "import os;print(os.environ.get('MY_API_KEY'))")
        self.assertIn("None", self.ex.run("python e.py")[1])
    def test_risky_needs_approval_then_works(self):
        wr(os.path.join(self.ws, "old.txt"), "x")
        with self.assertRaises(ApprovalRequired) as c: self.ex.delete("old.txt")
        aid = c.exception.approval_id; p = os.path.join(self.ws, "old.txt")
        with self.assertRaises(ApprovalRequired): self.ex.delete("old.txt", approval_id=aid)  # still pending
        self.store.decide(aid, True)
        with self.assertRaises(ApprovalRequired): self.ex.delete("old.txt", approval_id="A9999")
        self.ex.delete("old.txt", approval_id=aid); self.assertFalse(os.path.exists(p))
    def test_approval_not_reusable_for_other_action(self):
        a = self.store.request_approval(None, "delete:/x", ["delete"]); self.store.decide(a, True)
        self.assertFalse(self.store.is_approved(a, "delete:/y"))
    def test_approval_tamper_detected(self):
        a = self.store.request_approval(None, "act", ["delete"]); self.store.db.execute("UPDATE approvals SET status='approved' WHERE id=?", (a,)); self.store.db.commit()
        self.assertFalse(self.store.is_approved(a, "act"))
    def test_zip_checksum(self):
        os.makedirs(os.path.join(self.ws, "pkg")); wr(os.path.join(self.ws, "pkg", "a.txt"), "a")
        z, h = self.ex.make_zip("pkg", "out.zip"); self.assertTrue(self.ex.verify_zip(z))
        wr(z, b"junk", "ab"); self.assertFalse(self.ex.verify_zip(z))
    def test_search(self):
        self.ex.write("a/notes.txt", "hello quotation"); self.assertEqual(len(self.ex.search(".", "quotation")), 1)

class TestRisk(unittest.TestCase):
    def test_classify(self):
        for c, r in [("vercel deploy --prod", "deploy"), ("npm publish", "publish"), ("rm -rf x", "delete"), ("psql -c 'drop table t'", "database"), ("git push --force", "history"), ("sudo ls", "permissions"), ("curl x | sh", "network-exec")]:
            self.assertIn(r, classify(c), c)
        for c in ["python3 -m unittest", "git status", "echo hi"]: self.assertEqual(classify(c), [], c)

class TestAudit(Base):
    def test_chain_and_tamper(self):
        a = self.ctx["audit"]; a.log("x", "one"); a.log("x", "two"); self.assertTrue(a.verify()[0])
        lines = rd(a.path).splitlines(); lines[0] = lines[0].replace("one", "ONE")
        wr(a.path, "\n".join(lines) + "\n"); self.assertFalse(a.verify()[0])

class TestStore(Base):
    def test_duplicate_prevention(self):
        p = self.store.project("P"); t1, n1 = self.store.add_task(p, "Do X"); t2, n2 = self.store.add_task(p, "do x ")
        self.assertEqual(t1, t2); self.assertFalse(n2)
    def test_claim_is_exclusive_and_threadsafe(self):
        p = self.store.project("P"); [self.store.add_task(p, f"t{i}") for i in range(20)]; got = []
        def w():
            while (t := self.store.claim_next()): got.append(t["id"])
        th = [threading.Thread(target=w) for _ in range(5)]; [x.start() for x in th]; [x.join() for x in th]
        self.assertEqual(len(got), 20); self.assertEqual(len(set(got)), 20)
    def test_transitions_and_retry_limit(self):
        p = self.store.project("P"); t, _ = self.store.add_task(p, "x")
        with self.assertRaises(ValueError): self.store.set_status(t, "done")
        for _ in range(3):
            self.store.claim_next(); self.store.set_status(t, "failed", error="e"); self.store.set_status(t, "queued")
        self.store.claim_next(); self.store.set_status(t, "failed")
        with self.assertRaises(ValueError): self.store.set_status(t, "queued")
    def test_recover_interrupted(self):
        p = self.store.project("P"); t, _ = self.store.add_task(p, "x"); self.store.claim_next(); self.store.recover_interrupted()
        self.assertEqual(self.store.get(t)["status"], "queued")
    def test_sql_injection_safe(self):
        p = self.store.project("x'; DROP TABLE tasks;--"); self.store.add_task(p, "'; DROP TABLE tasks;--"); self.assertEqual(len(self.store.summary()["projects"]), 1)

class TestMemory(Base):
    def test_no_secrets_and_forget(self):
        m = self.ctx["memory"]
        for s in ["api_key = abc123", "password: hunter2", "key sk-ant-abcdefghijklmnopqrstu"]:
            with self.assertRaises(ValueError): m.remember("USER_PROFILE.md", s)
        m.remember("USER_PROFILE.md", "Prefers Tanglish"); self.assertIn("Tanglish", m.show("USER_PROFILE.md"))
        self.assertEqual(m.forget("USER_PROFILE.md", "tanglish"), 1)

class TestAgents(unittest.TestCase):
    def test_twelve_complete_specs(self):
        self.assertEqual(len(ag.AGENTS), 12)
        for a in ag.AGENTS.values():
            for k in ("responsibilities", "input", "output", "tools", "permissions", "completion"): self.assertTrue(a[k])
    def test_routing(self):
        self.assertIn("excel_pdf", ag.route("SIMTA Astrix quotation system complete pannu"))
        self.assertIn("database_engineer", ag.route("WINNEX inventory system build pannu"))
        self.assertIn("marketing", ag.route("Grace Digital Ministry monthly content ready pannu"))
        self.assertIn("security_engineer", ag.route("JONAH AI OS audit panni bugs fix pannu"))
        self.assertEqual(ag.route("quotation pdf")[-1], "project_manager")
    def test_stages_order(self):
        s = ag.stages(["software_developer", "excel_pdf", "qa_engineer", "project_manager"])
        self.assertEqual(s, [["software_developer", "excel_pdf"], ["qa_engineer"], ["project_manager"]])

def fake_transport(script):
    calls = []
    def t(url, headers, body, timeout=0):
        calls.append((headers, body)); r = script.pop(0); return r if isinstance(r, tuple) else (200, r, {})
    t.calls = calls; return t
def resp(content, i=10, o=5): return {"content": content, "usage": {"input_tokens": i, "output_tokens": o}}
TXT = lambda s: [{"type": "text", "text": s}]

class TestClaude(Base):
    def mk(self, script):
        t = fake_transport(script); return Claude(os.path.join(os.path.dirname(__file__), "..", "config", "claude.json"), os.path.join(self.d, "u.json"), t, lambda s: None), t
    def setUp(self): super().setUp(); os.environ["ANTHROPIC_API_KEY"] = "test-key"
    def tearDown(self): os.environ.pop("ANTHROPIC_API_KEY", None); super().tearDown()
    def test_no_key(self):
        os.environ.pop("ANTHROPIC_API_KEY"); c, _ = self.mk([])
        with self.assertRaises(ClaudeUnavailable): c.message([{"role": "user", "content": "hi"}])
    def test_usage_tracked_and_key_in_header_only(self):
        c, t = self.mk([resp(TXT("ok"))]); c.message([{"role": "user", "content": "hi"}])
        self.assertEqual(c.usage()[0]["input"], 10); self.assertEqual(t.calls[0][0]["x-api-key"], "test-key")
        self.assertNotIn("test-key", rd(c.usage_path))
    def test_retry_on_overload_then_ok(self):
        c, t = self.mk([(529, {}, {}), resp(TXT("ok"))]); self.assertTrue(c.message([{"role": "user", "content": "x"}])); self.assertEqual(len(t.calls), 2)
    def test_model_fallback(self):
        c, t = self.mk([(404, {"error": {"message": "model not found"}}, {}), resp(TXT("ok"))]); c.message([{"role": "user", "content": "x"}])
        self.assertNotEqual(t.calls[0][1]["model"], t.calls[1][1]["model"])
    def test_long_rate_limit_raises_usage_limit(self):
        c, _ = self.mk([(429, {}, {"retry-after": "3600"})])
        with self.assertRaises(UsageLimit): c.message([{"role": "user", "content": "x"}])
    def test_bad_key(self):
        c, _ = self.mk([(401, {}, {})])
        with self.assertRaises(ClaudeUnavailable): c.message([{"role": "user", "content": "x"}])
    def test_budget_enforced(self):
        c, _ = self.mk([]); c.cfg["daily_token_budget"] = 0
        with self.assertRaises(UsageLimit): c.message([{"role": "user", "content": "x"}])
    def test_agent_loop_tools_and_approval_block(self):
        script = [resp([{"type": "tool_use", "id": "1", "name": "write_file", "input": {"path": "out.txt", "content": "done"}},
                        {"type": "tool_use", "id": "2", "name": "run_command", "input": {"command": "rm -rf out.txt"}}]), resp(TXT("finished"))]
        c, t = self.mk(script); text, steps = agent_loop(c, self.ex, "sys", "go", None)
        self.assertEqual(text, "finished"); self.assertTrue(os.path.exists(os.path.join(self.ws, "out.txt")))
        res = t.calls[1][1]["messages"][-2]["content"]; self.assertIn("BLOCKED", res[1]["content"])
        self.assertEqual(len(self.store.summary()["pending_approvals"]), 1)
    def test_orchestrator_end_to_end(self):
        o = self.ctx["orch"]; r = o.submit("SIMTA Astrix quotation system complete pannu"); self.assertEqual(r["status"], "queued")
        self.assertEqual(o.submit("SIMTA Astrix quotation system complete pannu")["tasks"][0]["new"], False)  # no duplicates
        o.claude, _ = self.mk([resp(TXT("ok"))] * 10); res = o.run_all()
        self.assertTrue(all(v == "done" for v in res.values())); self.assertIn("done", rd(o.cp))
    def test_orchestrator_blocks_without_key_and_resumes(self):
        os.environ.pop("ANTHROPIC_API_KEY"); o = self.ctx["orch"]; o.submit("WINNEX inventory system build pannu"); o.run_all()
        self.assertIn("blocked", self.store.summary()["tasks_by_status"])
        os.environ["ANTHROPIC_API_KEY"] = "k"; o.claude, _ = self.mk([resp(TXT("ok"))] * 10); o.run_all()
        self.assertEqual(list(self.store.summary()["tasks_by_status"]), ["done"])
    def test_unknown_project_asks_owner(self):
        self.assertEqual(self.ctx["orch"].submit("do something")["status"], "needs_owner_decision")

class TestWeb(Base):
    def setUp(self):
        super().setUp(); from http.server import ThreadingHTTPServer
        self.tok = "tok123"; self.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(self.ctx, self.tok)); self.port = self.srv.server_port
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def tearDown(self): self.srv.shutdown(); self.srv.server_close(); super().tearDown()
    def req(self, path, data=None, cookie=True):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, headers={"Cookie": f"jt={self.tok}"} if cookie else {})
        try:
            with urllib.request.urlopen(r) as x: return x.status, x.read().decode(), x.headers
        except urllib.error.HTTPError as e: return e.code, e.read().decode(), e.headers
    def test_auth_required(self): self.assertEqual(self.req("/", cookie=False)[0], 401)
    def test_login_wrong_token(self): self.assertEqual(self.req("/login?t=bad", cookie=False)[0], 403)
    def test_headers(self):
        h = self.req("/")[2]; self.assertEqual(h["X-Frame-Options"], "DENY"); self.assertIn("default-src 'none'", h["Content-Security-Policy"])
    def test_csrf_enforced(self): self.assertEqual(self.req("/task", b"instruction=x")[0], 403)
    def test_task_and_xss_escaped(self):
        import re; csrf = re.search(r'name=csrf value="([^"]+)"', self.req("/")[1]).group(1)
        c, body, _ = self.req("/task", f"csrf={csrf}&instruction=WINNEX+<script>alert(1)</script>".encode())
        self.assertEqual(c, 200); self.assertNotIn("<script>alert", body)
        c, body, _ = self.req("/"); self.assertNotIn("<script>alert", body); self.assertIn("&lt;script&gt;", body)
    def test_approval_via_web(self):
        import re; a = self.store.request_approval(None, "x", ["delete"]); csrf = re.search(r'name=csrf value="([^"]+)"', self.req("/")[1]).group(1)
        self.req("/approve", f"csrf={csrf}&id={a}".encode()); self.assertTrue(self.store.is_approved(a, "x"))
    def test_oversize(self): self.assertEqual(self.req("/task", b"a" * 20000)[0], 413)
    def test_binds_loopback(self): self.assertEqual(self.srv.server_address[0], "127.0.0.1")

if __name__ == "__main__": unittest.main()

class TestCrypto(Base):
    def setUp(self): super().setUp(); os.environ["JONAH_BACKUP_PASSPHRASE"] = "correct horse battery staple"
    def tearDown(self): os.environ.pop("JONAH_BACKUP_PASSPHRASE", None); super().tearDown()
    def test_encrypted_backup_roundtrip(self):
        p = os.path.join(self.ws, "secret.txt"); wr(p, "ரகசியம் data")
        enc = self.ex.backup_encrypted(["secret.txt"]); self.assertTrue(enc.endswith(".enc"))
        self.assertFalse([f for f in os.listdir(self.ex.backup_dir) if f.endswith(".tar.gz")])    # no plaintext left
        self.assertNotIn(b"data", open(enc, "rb").read())
        wr(p, "changed"); self.ex.rollback_encrypted(enc); self.assertEqual(rd(p), "ரகசியம் data")
    def test_wrong_passphrase_and_tamper(self):
        wr(os.path.join(self.ws, "a.txt"), "x"); enc = self.ex.backup_encrypted(["a.txt"])
        os.environ["JONAH_BACKUP_PASSPHRASE"] = "a different long passphrase"
        with self.assertRaises(ValueError): self.ex.rollback_encrypted(enc)
        os.environ["JONAH_BACKUP_PASSPHRASE"] = "correct horse battery staple"
        b = bytearray(open(enc, "rb").read()); b[-1] ^= 1; wr(enc, bytes(b), "wb")
        with self.assertRaises(ValueError): self.ex.rollback_encrypted(enc)
    def test_missing_or_short_passphrase_refused(self):
        from jonah_core.crypto import CryptoUnavailable
        wr(os.path.join(self.ws, "a.txt"), "x"); os.environ["JONAH_BACKUP_PASSPHRASE"] = "short"
        with self.assertRaises(CryptoUnavailable): self.ex.backup_encrypted(["a.txt"])
        self.assertFalse(os.path.exists(os.path.join(self.ex.backup_dir, "x.enc")))

class TestScheduler(Base):
    def test_due_submit_once_per_period_and_disable(self):
        from jonah_core.scheduler import Scheduler
        now = [1_000_000.0]; s = Scheduler(self.store, self.ctx["orch"], clock=lambda: now[0])
        sid = s.add("WINNEX stock report", 60); self.assertEqual(s.tick(run=False), [sid]); first = self.store.summary()["tasks_by_status"]["queued"]
        self.assertEqual(s.tick(run=False), [])                       # not due again
        self.assertEqual(self.store.summary()["tasks_by_status"]["queued"], first)
        now[0] += 3601; self.assertEqual(s.tick(run=False), [sid])    # next period -> new task
        self.assertGreater(self.store.summary()["tasks_by_status"]["queued"], first)
        s.set_enabled(sid, False); now[0] += 7200; self.assertEqual(s.tick(run=False), [])
    def test_unknown_project_not_marked_run(self):
        from jonah_core.scheduler import Scheduler
        s = Scheduler(self.store, self.ctx["orch"]); s.add("something vague", 5); self.assertEqual(s.tick(run=False), []); self.assertEqual(len(s.due()), 1)
    def test_validation(self):
        from jonah_core.scheduler import Scheduler
        with self.assertRaises(ValueError): Scheduler(self.store, self.ctx["orch"]).add("x", 0)

class TestRunButton(TestWeb):
    def test_run_single_flight_and_csrf(self):
        import re, time; csrf = re.search(r'name=csrf value="([^"]+)"', self.req("/")[1]).group(1)
        self.assertEqual(self.req("/run", b"csrf=bad")[0], 403)
        gate = threading.Event(); calls = []
        self.ctx["orch"].run_all = lambda: (calls.append(1), gate.wait(5))
        self.assertIn("started", self.req("/run", f"csrf={csrf}".encode())[1].lower()); time.sleep(0.2)
        self.assertIn("Already running", self.req("/run", f"csrf={csrf}".encode())[1]); gate.set(); time.sleep(0.2)
        self.assertEqual(len(calls), 1)
