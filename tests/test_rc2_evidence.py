import json, os, shutil, subprocess, sys, tempfile, unittest, zipfile, hashlib
TOOL = os.path.join(os.path.dirname(__file__), "..", "tools", "rc2_version_evidence.py")

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.f = os.path.join(self.d, "JONAH AI OS"); os.makedirs(os.path.join(self.f, "backend", "jonah")); os.makedirs(os.path.join(self.f, "data"))
        self.w("VERSION", "0.9.0"); self.w("backend/jonah/__init__.py", '__version__ = "0.9.0"'); self.w("backend/jonah/app.py", "print(1)"); self.w("docs/R.md", "JONAH 0.9.2 DEV RC2 notes")
        self.w(".env", "SECRET=CANARY"); self.w("data/prod.db", "CANARY"); self.w("backend/x.key", "CANARY")
        self.out = os.path.join(self.d, "out", "ev")
    def w(self, rel, s):
        p = os.path.join(self.f, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh: fh.write(s)
    def mkzip(self, name="rel.zip", mutate=None, extra=None):
        zp = os.path.join(self.d, name)
        with zipfile.ZipFile(zp, "w") as z:
            for dd, ds, fs in os.walk(self.f):
                for fn in fs:
                    p = os.path.join(dd, fn); rel = os.path.relpath(p, self.f).replace("\\", "/")
                    with open(p, "rb") as fh: data = fh.read()
                    if mutate and rel in mutate: data = mutate[rel]
                    z.writestr("JONAH AI OS/" + rel, data)
            for k, v in (extra or {}).items(): z.writestr("JONAH AI OS/" + k, v)
        return zp
    def run_(self, *zips):
        args = [sys.executable, TOOL, "--folder", self.f, "--out", self.out]
        for z in zips: args += ["--zip", z]
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8"); self.assertEqual(r.returncode, 0, r.stderr)
        with open(self.out + ".json", encoding="utf-8") as fh: return json.load(fh), r.stdout
    def test_identical(self):
        rep, out = self.run_(self.mkzip()); c = rep["zips"][0]["compare_to_folder"]
        self.assertEqual((c["differing"], c["only_in_folder"], c["only_in_zip"]), (0, 0, 0)); self.assertGreaterEqual(c["identical_files"], 4)
    def test_difference_detected_and_version_declarations(self):
        rep, _ = self.run_(self.mkzip(mutate={"VERSION": b"0.9.2"}, extra={"new.txt": "x"}))
        z = rep["zips"][0]; self.assertEqual(z["compare_to_folder"]["differing_sample"], ["VERSION"]); self.assertEqual(z["compare_to_folder"]["only_in_zip"], 1)
        self.assertIn(["VERSION", "0.9.2"], [list(x) for x in z["authoritative_version_declarations"]]); self.assertIn(["VERSION", "0.9.0"], [list(x) for x in rep["folder_authoritative_version_declarations"]])
    def test_secrets_never_read_or_reported(self):
        rep, out = self.run_(self.mkzip())
        with open(self.out + ".md", encoding="utf-8") as fh: md = fh.read()
        self.assertNotIn("CANARY", out + md + json.dumps(rep)); self.assertIn("data", rep["folder_excluded"]["dirs"]); self.assertGreaterEqual(rep["folder_excluded"]["files_by_name"], 2)
    def test_never_modifies_folder_or_zip(self):
        zp = self.mkzip(); snap = lambda: sorted((os.path.relpath(os.path.join(dd, fn), self.d), os.path.getmtime(os.path.join(dd, fn)), os.path.getsize(os.path.join(dd, fn))) for dd, _, fs in os.walk(self.d) for fn in fs if "out" + os.sep not in os.path.join(dd, fn))
        a = snap(); self.run_(zp); self.assertEqual(a, snap())
    def test_refuses_to_write_inside_folder(self):
        r = subprocess.run([sys.executable, TOOL, "--folder", self.f, "--out", os.path.join(self.f, "ev")], capture_output=True, text=True); self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(os.path.join(self.f, "ev.md")))
    def test_sha256sums_manifest_and_sidecar(self):
        h = hashlib.sha256(b"print(1)").hexdigest(); self.w("SHA256SUMS.txt", f"{h}  backend/jonah/app.py\n{'0'*64}  VERSION\n")
        zp = self.mkzip(); 
        with open(zp, "rb") as fh: zh = hashlib.sha256(fh.read()).hexdigest()
        with open(zp + ".sha256", "w") as fh: fh.write(f"{zh}  rel.zip\n")
        rep, _ = self.run_(zp); m = rep["folder_manifest_checks"][0]; self.assertEqual((m["match"], m["MISMATCH"]), (1, 1)); self.assertTrue(rep["zips"][0]["sidecar_sha256_check"]["actual_matches"])
    def test_version_mentions_reported_without_choosing(self):
        rep, _ = self.run_(self.mkzip()); self.assertTrue(any("0.9.2" in k for k in rep["folder_version_mentions"])); self.assertTrue(any("0.9.0" in k for k in rep["folder_version_mentions"]))
    def test_source_package_named_storage_is_hashed_but_top_level_storage_is_not(self):    # regression found on the laptop
        self.w("backend/jonah/storage/db.py", "x = 1"); self.w("storage/blob.bin", "CANARY")
        rep, out = self.run_(self.mkzip()); self.assertEqual(rep["zips"][0]["compare_to_folder"]["differing"], 0)
        self.assertNotIn("CANARY", out); self.assertIn("storage", rep["folder_excluded"]["dirs"]); self.assertNotIn("backend/jonah/storage", rep["folder_excluded"]["dirs"])
        files = json.dumps(rep); self.assertGreaterEqual(rep["folder_files_hashed"], 5)

if __name__ == "__main__": unittest.main()
