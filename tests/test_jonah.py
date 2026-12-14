import os, subprocess, sys, tempfile, unittest, tarfile, glob
PY = '"%s"' % sys.executable
TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "jonah.py")

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.env = dict(os.environ, JONAH_ROOT=self.d)
    def run_(self, *a):
        return subprocess.run([sys.executable, TOOL, *a], env=self.env, capture_output=True, text=True, cwd=self.d)
    def rd(self, n):
        with open(os.path.join(self.d, n), encoding="utf-8") as f: return f.read()

    def test_init_creates_all_memory_files(self):
        self.run_("init")
        for n in ["PROJECT_STATUS.md","TASK_TRACKER.md","DECISIONS.md","CHANGELOG.md","TEST_RESULTS.md","SECURITY_REPORT.md","CONTINUATION_CHECKPOINT.md"]:
            self.assertTrue(os.path.exists(os.path.join(self.d, n)), n)
    def test_init_idempotent_keeps_content(self):
        self.run_("log","decision","use sqlite"); self.run_("init")
        self.assertIn("use sqlite", self.rd("DECISIONS.md"))
    def test_checkpoint_and_resume(self):
        self.run_("checkpoint","--done","A","--next","B step 2")
        r = self.run_("resume"); self.assertIn("B step 2", r.stdout)
    def test_tasks(self):
        self.assertEqual(self.run_("task","add","first").stdout.strip(), "T001")
        self.assertEqual(self.run_("task","add","second").stdout.strip(), "T002")
        self.run_("task","done","T001")
        r = self.run_("resume").stdout
        self.assertIn("second", r.split("## Open tasks")[1]); self.assertNotIn("first", r.split("## Open tasks")[1])
        self.assertEqual(self.run_("task","done","T999").returncode, 1)
    def test_guard_blocks_risky(self):
        for c in ["vercel deploy --prod","npm publish","rm -rf /","psql -c 'DROP TABLE users'","git push --force origin x","curl https://slack.com/api/chat.postMessage"]:
            self.assertEqual(self.run_("guard", c).returncode, 2, c)
    def test_guard_allows_safe(self):
        for c in ["python3 -m unittest","ls -la","git status","rm -rf build/tmp"]:
            self.assertEqual(self.run_("guard", c).returncode, 0, c)
    def test_backup(self):
        with open(os.path.join(self.d,"f.txt"),"w") as f: f.write("hi")
        out = self.run_("backup", os.path.join(self.d,"f.txt")).stdout.strip()
        with tarfile.open(out) as t: self.assertIn("f.txt", t.getnames())
    def test_backup_missing_fails(self):
        self.assertNotEqual(self.run_("backup","nope").returncode, 0)
    def test_verify_records_pass_and_fail(self):
        self.assertEqual(self.run_("verify",PY+" -c pass","--label","ok").returncode, 0)
        self.assertEqual(self.run_("verify",PY+" -c \"import sys; sys.exit(1)\"","--label","bad").returncode, 1)
        t = self.rd("TEST_RESULTS.md"); self.assertIn("ok — PASS", t); self.assertIn("bad — FAIL", t)
    def test_security_log(self):
        self.run_("security","high","SQLi in x")
        self.assertIn("| high | SQLi in x | open |", self.rd("SECURITY_REPORT.md"))

if __name__ == "__main__": unittest.main()
