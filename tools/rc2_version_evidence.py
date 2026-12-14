#!/usr/bin/env python3
"""READ-ONLY evidence: compare an RC2 folder with a release ZIP (SHA-256 per file, manifests, build metadata, version strings).
Never writes inside the folder or ZIP; never reads secret/DB/data files (excluded by name, only counted). Output goes to --out (default: this repo's docs/).
Usage: python tools/rc2_version_evidence.py --folder "C:\\Users\\JONAH\\JONAH AI OS" [--zip path\\to\\release.zip ...]"""
import argparse, fnmatch, glob, hashlib, io, json, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALWAYS_SKIP = {".git", "node_modules", "venv", ".venv", "__pycache__", ".pytest_cache"}
TOP_ONLY_SKIP = {"data", "backups", "logs", "uploads", "storage", "dev", "work"}   # runtime/data folders: only at the project TOP level (so source packages like backend/jonah/storage/ are hashed)
SKIP_DIRS = ALWAYS_SKIP | TOP_ONLY_SKIP
SKIP_FILES = [".env", ".env.*", "*.key", "*.pem", "*.pfx", "*.db", "*.sqlite*", "*.sqlite3", "id_rsa*", "credentials*", "secrets*", "*password*", "*.kdbx", "*.pyc"]
META_NAMES = ["VERSION", "VERSION.txt", "package.json", "pyproject.toml", "setup.cfg", "__init__.py", "manifest.json", "MANIFEST*", "RELEASE*", "BUILD*", "CHECKSUMS*", "SHA256SUMS*", "*.sha256", "CHANGELOG*", "RELEASE_NOTES*", "*.md"]
VER_RX = re.compile(r"\b(0\.\d+\.\d+)(?:[ _-]?(?:DEV[ _-]?)?(RC\d+|rc\d+|dev|DEV))?")
BIG = 5_000_000

def skipped(name): return any(fnmatch.fnmatch(name.lower(), p.lower()) for p in SKIP_FILES)
def sha(data): return hashlib.sha256(data).hexdigest()
def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def scan_folder(folder):
    files, excluded, unreadable = {}, {"dirs": set(), "files": 0}, []
    for d, dirs, fs in os.walk(folder):
        keep = []
        top = os.path.normpath(d) == os.path.normpath(folder)
        for x in dirs:
            if x.lower() in ALWAYS_SKIP or (top and x.lower() in TOP_ONLY_SKIP): excluded["dirs"].add(os.path.relpath(os.path.join(d, x), folder).replace("\\", "/"))
            else: keep.append(x)
        dirs[:] = keep
        for fn in fs:
            rel = os.path.relpath(os.path.join(d, fn), folder).replace("\\", "/")
            if skipped(fn): excluded["files"] += 1; continue
            try: files[rel] = (sha_file(os.path.join(d, fn)), os.path.getsize(os.path.join(d, fn)))
            except OSError as e: unreadable.append(f"{rel}: {e.__class__.__name__}")
    excluded["dirs"] = sorted(excluded["dirs"]); return files, excluded, unreadable

def scan_zip(path):
    files, excluded, texts = {}, {"dirs": [], "files": 0}, {}
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        tops = {n.split("/", 1)[0] for n in names}; strip = (list(tops)[0] + "/") if len(tops) == 1 and all("/" in n for n in names) else ""
        for n in names:
            rel = n[len(strip):] if strip and n.startswith(strip) else n
            parts = rel.split("/")
            if any(p.lower() in ALWAYS_SKIP for p in parts[:-1]) or (len(parts) > 1 and parts[0].lower() in TOP_ONLY_SKIP) or skipped(parts[-1]): excluded["files"] += 1; continue
            data = z.read(n); files[rel] = (sha(data), len(data))
            if is_meta(parts[-1]) and len(data) < BIG: texts[rel] = data.decode("utf-8", "replace")
    return files, excluded, texts, strip

def is_meta(name): return any(fnmatch.fnmatch(name, p) for p in META_NAMES)

def folder_texts(folder, files):
    out = {}
    for rel in files:
        if is_meta(rel.rsplit("/", 1)[-1]) and files[rel][1] < BIG:
            with open(os.path.join(folder, *rel.split("/")), "rb") as f: out[rel] = f.read().decode("utf-8", "replace")
    return out

def authoritative(texts):
    """Version declarations in files that are the source of truth for a build."""
    found = []
    for rel, t in texts.items():
        n = rel.rsplit("/", 1)[-1]
        if n in ("VERSION", "VERSION.txt"): found.append((rel, t.strip()[:80]))
        elif n == "package.json":
            m = re.search(r'"version"\s*:\s*"([^"]+)"', t); m and found.append((rel, m.group(1)))
        elif n == "pyproject.toml":
            m = re.search(r'^version\s*=\s*"([^"]+)"', t, re.M); m and found.append((rel, m.group(1)))
        elif n == "__init__.py":
            m = re.search(r'__version__\s*=\s*["\']([^"\']+)', t); m and found.append((rel, m.group(1)))
        elif n == "manifest.json":
            m = re.search(r'"version"\s*:\s*"([^"]+)"', t); m and found.append((rel, m.group(1)))
    return found

def mentions(texts):
    c = {}
    for rel, t in texts.items():
        for m in VER_RX.finditer(t):
            k = m.group(0).strip(); c.setdefault(k, set()).add(rel)
    return {k: sorted(v)[:6] for k, v in sorted(c.items(), key=lambda kv: -len(kv[1]))[:12]}

def verify_sums(texts, files):
    """Check any SHA256SUMS/CHECKSUMS-style manifest ('<64hex>  path') against the scanned hashes."""
    res = []
    for rel, t in texts.items():
        if not re.search(r"(sha256|checksums)", rel.lower()): continue
        ok = bad = missing = 0; base = rel.rsplit("/", 1)[0] + "/" if "/" in rel else ""
        for m in re.finditer(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", t, re.M):
            p = m.group(2).replace("\\", "/").lstrip("./"); h = files.get(p) or files.get(base + p)
            if not h: missing += 1
            elif h[0].lower() == m.group(1).lower(): ok += 1
            else: bad += 1
        if ok + bad + missing: res.append({"manifest": rel, "match": ok, "MISMATCH": bad, "not_found": missing})
    return res

def compare(a, b):
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    diff = sorted(k for k in set(a) & set(b) if a[k][0] != b[k][0])
    return {"identical": len(set(a) & set(b)) - len(diff), "differ": diff, "only_in_folder": only_a, "only_in_zip": only_b}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--folder", required=True); ap.add_argument("--zip", action="append", default=[]); ap.add_argument("--out", default=os.path.join(ROOT, "docs", "RC2_VERSION_EVIDENCE"))
    a = ap.parse_args(); folder = os.path.abspath(a.folder)
    if os.path.commonpath([os.path.abspath(a.out), folder]) == folder: sys.exit("refusing to write evidence inside the RC2 folder")
    zips = a.zip or sorted({p for pat in (os.path.join(os.path.dirname(folder), "*.zip"), os.path.join(os.path.expanduser("~"), "Downloads", "*.zip")) for p in glob.glob(pat) if "jonah" in os.path.basename(p).lower()})
    ff, fex, unread = scan_folder(folder); ft = folder_texts(folder, ff)
    rep = {"folder": folder, "folder_files_hashed": len(ff), "folder_excluded": {"dirs": fex["dirs"], "files_by_name": fex["files"]}, "unreadable": unread[:20],
           "folder_authoritative_version_declarations": authoritative(ft), "folder_version_mentions": mentions(ft), "folder_manifest_checks": verify_sums(ft, ff), "zips": []}
    for zp in zips:
        zf, zex, zt, strip = scan_zip(zp); side = zp + ".sha256"; sidecar = None
        if os.path.exists(side):
            with open(side, encoding="utf-8", errors="replace") as f: want = (f.read().split() or [""])[0]
            sidecar = {"file": side, "declared": want, "actual_matches": want.lower() == sha_file(zp).lower()}
        c = compare(ff, zf)
        rep["zips"].append({"zip": zp, "zip_sha256": sha_file(zp), "sidecar_sha256_check": sidecar, "zip_files_hashed": len(zf), "stripped_top_dir": strip, "authoritative_version_declarations": authoritative(zt),
                            "version_mentions": mentions(zt), "manifest_checks": verify_sums(zt, zf),
                            "compare_to_folder": {"identical_files": c["identical"], "differing": len(c["differ"]), "only_in_folder": len(c["only_in_folder"]), "only_in_zip": len(c["only_in_zip"]),
                                                  "differing_sample": c["differ"][:40], "only_in_folder_sample": c["only_in_folder"][:40], "only_in_zip_sample": c["only_in_zip"][:40]}})
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out + ".json", "w", encoding="utf-8") as f: json.dump(rep, f, indent=2)
    md = [f"# RC2 version evidence\n\nFolder: `{folder}`  ({rep['folder_files_hashed']} files hashed; excluded by rule: dirs {fex['dirs']}, {fex['files']} secret/DB-type files by NAME only, never opened)\n",
          "## Folder: authoritative version declarations\n" + ("\n".join(f"- `{r}` -> **{v}**" for r, v in rep["folder_authoritative_version_declarations"]) or "- none found"),
          "\n## Folder: version strings mentioned (count of files)\n" + "\n".join(f"- `{k}` in {len(v)}+ files e.g. {v[:2]}" for k, v in rep["folder_version_mentions"].items()),
          "\n## Folder: manifest/checksum files verified against actual file hashes\n" + ("\n".join(f"- {m}" for m in rep["folder_manifest_checks"]) or "- none")]
    for z in rep["zips"]:
        cc = z["compare_to_folder"]
        md += [f"\n---\n## ZIP `{z['zip']}`\n- SHA-256: `{z['zip_sha256']}`\n- sidecar check: {z['sidecar_sha256_check']}\n- files hashed: {z['zip_files_hashed']}",
               "- authoritative version declarations: " + (", ".join(f"`{r}`={v}" for r, v in z["authoritative_version_declarations"]) or "none"),
               f"- version strings: {list(z['version_mentions'])[:8]}", f"- manifest checks: {z['manifest_checks'] or 'none'}",
               f"- **compare to folder:** identical {cc['identical_files']}, differing {cc['differing']}, only in folder {cc['only_in_folder']}, only in ZIP {cc['only_in_zip']}",
               f"  - differing sample: {cc['differing_sample'][:15]}", f"  - only in folder: {cc['only_in_folder_sample'][:15]}", f"  - only in ZIP: {cc['only_in_zip_sample'][:15]}"]
    if not zips: md.append("\n## ZIP\nNo ZIP found automatically: pass --zip <path>.")
    with open(a.out + ".md", "w", encoding="utf-8") as f: f.write("\n".join(md) + "\n")
    print("\n".join(md)); print("\nWritten:", a.out + ".md / .json")

if __name__ == "__main__": main()
