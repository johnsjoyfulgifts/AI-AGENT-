#!/usr/bin/env python3
"""JONAH agent helper: memory files, backups, checkpoints, approval guard, test runner. Stdlib only."""
import argparse, datetime, os, re, shlex, shutil, subprocess, sys, tarfile

ROOT = os.environ.get("JONAH_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {
    "PROJECT_STATUS.md": "# Project Status\n\n- Architecture: (not yet recorded)\n- Completed: -\n- Pending: -\n",
    "TASK_TRACKER.md": "# Task Tracker\n\n| ID | Task | Status | Notes |\n|----|------|--------|-------|\n",
    "DECISIONS.md": "# Decisions\n\n",
    "CHANGELOG.md": "# Changelog\n\n",
    "TEST_RESULTS.md": "# Test Results\n\n",
    "SECURITY_REPORT.md": "# Security Report\n\n| Date | Severity | Finding | Status |\n|------|----------|---------|--------|\n",
    "CONTINUATION_CHECKPOINT.md": "# Continuation Checkpoint\n\n_No checkpoint yet._\n",
}
# Actions that need explicit user approval (regex, label)
GUARD = [
    (r"\bvercel\b.*\b(deploy|--prod)\b|\bnpm\s+publish\b|\btwine\s+upload\b|\bgit\s+push\b.*\b(main|master|prod)", "production/external publishing"),
    (r"\b(aws|gcloud|az|terraform|kubectl|firebase|netlify|fly)\b\s+\S*\s*(deploy|apply|create|delete|publish)", "cloud deployment"),
    (r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+(/|~|\$HOME|\.\s*$)|\bmkfs\b|\bdd\s+if=", "destructive delete"),
    (r"\bdrop\s+(table|database)\b|\btruncate\s+table\b|\bdelete\s+from\b", "database destructive"),
    (r"\b(sendmail|mail\s+-s|mailx)\b|smtp|api\.(twilio|sendgrid)|slack\.com/api|chat\.postMessage", "sending messages"),
    (r"\b(stripe|paypal|razorpay)\b.*\b(charge|payout|transfer|payment)", "financial transaction"),
    (r"\bgit\s+push\b.*(--force|-f\b)", "history rewrite"),
]

def p(n): return os.path.join(ROOT, n)
def now(): return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
def read(n):
    with open(p(n), encoding="utf-8") as f: return f.read()
def append(n, text):
    init(quiet=True)
    with open(p(n), "a", encoding="utf-8") as f: f.write(text)

def init(quiet=False):
    made = []
    for n, c in FILES.items():
        if not os.path.exists(p(n)):
            with open(p(n), "w", encoding="utf-8") as f: f.write(c)
            made.append(n)
    os.makedirs(p("backups"), exist_ok=True)
    if not quiet: print("created: " + (", ".join(made) or "nothing (all exist)"))
    return made

def cmd_resume(a):
    init(quiet=True)
    print(read("CONTINUATION_CHECKPOINT.md"))
    open_rows = [l for l in read("TASK_TRACKER.md").splitlines() if l.startswith("|") and re.search(r"\|\s*(todo|doing|blocked)\s*\|", l)]
    print("## Open tasks\n" + ("\n".join(open_rows) or "none"))

def cmd_checkpoint(a):
    init(quiet=True)
    body = f"# Continuation Checkpoint\n\n- Saved: {now()}\n- Task: {a.task or '-'}\n- Done: {a.done or '-'}\n- Next (exact stopping point): {a.next or '-'}\n- Blockers/approvals: {a.blockers or 'none'}\n"
    with open(p("CONTINUATION_CHECKPOINT.md"), "w", encoding="utf-8") as f: f.write(body)
    print("checkpoint saved")

def cmd_task(a):
    init(quiet=True)
    text = read("TASK_TRACKER.md")
    if a.action == "add":
        ids = [int(m) for m in re.findall(r"^\|\s*T(\d+)\s*\|", text, re.M)]
        tid = f"T{(max(ids) + 1) if ids else 1:03d}"
        append("TASK_TRACKER.md", f"| {tid} | {a.text} | todo | |\n"); print(tid)
    else:
        tid, status = a.text.split(None, 1) if a.action == "set" else (a.text, "done")
        pat = re.compile(rf"^(\|\s*{re.escape(tid)}\s*\|[^|]*\|)\s*\w+\s*\|", re.M)
        if not pat.search(text): sys.exit(f"task {tid} not found")
        with open(p("TASK_TRACKER.md"), "w", encoding="utf-8") as f: f.write(pat.sub(rf"\1 {status} |", text, count=1))
        print(f"{tid} -> {status}")

def cmd_log(a):
    fn = {"change": "CHANGELOG.md", "decision": "DECISIONS.md"}[a.kind]
    append(fn, f"- {now()} — {a.text}\n"); print("logged")

def cmd_security(a):
    append("SECURITY_REPORT.md", f"| {now()[:10]} | {a.severity} | {a.text} | {a.status} |\n"); print("logged")

def cmd_backup(a):
    init(quiet=True)
    name = os.path.join(p("backups"), f"backup-{datetime.datetime.now():%Y%m%d-%H%M%S}.tar.gz")
    n = 0
    with tarfile.open(name, "w:gz") as t:
        for item in a.paths:
            ap = os.path.abspath(item)
            if not os.path.exists(ap): sys.exit(f"missing: {item}")
            t.add(ap, arcname=os.path.relpath(ap, ROOT) if ap.startswith(ROOT) else os.path.basename(ap),
                  filter=lambda ti: None if "/backups" in ti.name or ".git/" in ti.name or ti.name.startswith("backups") else ti)
            n += 1
    print(name)

def guard_check(command):
    return [label for rx, label in GUARD if re.search(rx, command, re.I)]

def cmd_guard(a):
    hits = guard_check(a.command)
    if hits:
        print("APPROVAL REQUIRED: " + ", ".join(hits)); sys.exit(2)
    print("ok: no approval gate triggered")

def cmd_verify(a):
    init(quiet=True)
    r = subprocess.run(a.command, shell=True, cwd=ROOT, capture_output=True, text=True)
    tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-a.lines:])
    status = "PASS" if r.returncode == 0 else "FAIL"
    append("TEST_RESULTS.md", f"## {now()} — {a.label or a.command} — {status}\n```\n{tail}\n```\n\n")
    print(f"{status}\n{tail}"); sys.exit(r.returncode)

def cmd_version(a):
    print(read("VERSION").strip() if os.path.exists(p("VERSION")) else "0.0.0")

def main(argv=None):
    ap = argparse.ArgumentParser(prog="jonah"); sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("init").set_defaults(f=lambda a: init())
    sp.add_parser("resume").set_defaults(f=cmd_resume)
    sp.add_parser("version").set_defaults(f=cmd_version)
    c = sp.add_parser("checkpoint"); [c.add_argument("--" + k) for k in ("task", "done", "next", "blockers")]; c.set_defaults(f=cmd_checkpoint)
    t = sp.add_parser("task"); t.add_argument("action", choices=["add", "done", "set"]); t.add_argument("text"); t.set_defaults(f=cmd_task)
    l = sp.add_parser("log"); l.add_argument("kind", choices=["change", "decision"]); l.add_argument("text"); l.set_defaults(f=cmd_log)
    s = sp.add_parser("security"); s.add_argument("severity", choices=["critical", "high", "medium", "low", "info"]); s.add_argument("text"); s.add_argument("--status", default="open"); s.set_defaults(f=cmd_security)
    b = sp.add_parser("backup"); b.add_argument("paths", nargs="+"); b.set_defaults(f=cmd_backup)
    g = sp.add_parser("guard"); g.add_argument("command"); g.set_defaults(f=cmd_guard)
    v = sp.add_parser("verify"); v.add_argument("command"); v.add_argument("--label"); v.add_argument("--lines", type=int, default=15); v.set_defaults(f=cmd_verify)
    a = ap.parse_args(argv); a.f(a)

if __name__ == "__main__":
    main()
