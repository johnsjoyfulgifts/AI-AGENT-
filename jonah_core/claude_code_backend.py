"""Backend that drives the local Claude Code CLI (`claude -p`) using the owner's Claude login (subscription) - no API key.
Safety model (WEAKER than API mode, by design of the CLI): Claude Code runs its own tools, so our Sandbox cannot intercept each call. Instead:
  cwd = project workspace; --permission-mode dontAsk (anything not allow-listed is DENIED, never auto-approved);
  allow-list of file tools + a short list of Bash patterns; hard deny-list for destructive/network/secret access;
  ANTHROPIC_API_KEY & secret env stripped (so the subscription login is used); denials become owner approval requests;
  an approved denial is re-allowed for that exact tool call only on the next run."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from .claude_client import ClaudeUnavailable, UsageLimit
from .risk import classify

ALLOW = ["Read(./**)", "Edit(./**)", "Write(./**)", "Glob(./**)", "Grep(./**)",   # scoped to cwd: still confines if the hook ever fails to run
          "Bash(python:*)", "Bash(python3:*)", "Bash(pytest:*)", "Bash(git status:*)", "Bash(git diff:*)",
         "Bash(git log:*)", "Bash(git add:*)", "Bash(git commit:*)", "Bash(ls:*)", "Bash(dir:*)"]
DENY = ["WebFetch", "WebSearch", "Bash(rm:*)", "Bash(del:*)", "Bash(rmdir:*)", "Bash(curl:*)", "Bash(wget:*)", "Bash(powershell:*)", "Bash(pwsh:*)", "Bash(cmd:*)",
        "Bash(git push:*)", "Bash(git reset:*)", "Bash(git clean:*)", "Bash(npm publish:*)", "Bash(pip install:*)", "Bash(sudo:*)", "Bash(ssh:*)", "Bash(scp:*)",
        "Read(**/.env*)", "Read(**/*.pem)", "Read(**/*.key)", "Read(**/id_rsa*)", "Read(**/*password*)", "Read(**/credentials*)", "Read(**/.ssh/**)"]
KEEP_ENV = {"CLAUDE_CODE_OAUTH_TOKEN"}
SECRET_ENV = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|PASSPHRASE", re.I)
LIMIT_RX = re.compile(r"usage limit|limit reached|rate limit|too many requests|resets? (at|in)", re.I)

def find_cli(): return shutil.which("claude")

def clean_env(environ=None):
    return {k: v for k, v in (environ or os.environ).items() if k in KEEP_ENV or not SECRET_ENV.search(k)}

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cc_guard.py")

def hook_settings():
    fwd = lambda p: p.replace("\\", "/")                      # Claude Code may run hooks via Git Bash on Windows: avoid backslashes
    cmd = f'"{fwd(sys.executable)}" "{fwd(GUARD)}"'
    return json.dumps({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": cmd}]}]}})

_SELFCHECK_OK = set()

def guard_selfcheck():
    """Before any run: execute the EXACT hook command through the shell the way the CLI does, with a malicious payload (must deny) and a benign one
    (must not deny). A missing interpreter / broken quoting fails OPEN in Claude Code, so refuse to start unless the guard provably works."""
    cmd = json.loads(hook_settings())["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    if cmd in _SELFCHECK_OK: return
    root = tempfile.mkdtemp(prefix="jonah-selfcheck-"); inside, outside = os.path.join(root, "ws", "a.txt"), os.path.join(root, "outside.txt")
    os.makedirs(os.path.dirname(inside)); env = dict(os.environ, JONAH_GUARD_ROOTS=os.path.dirname(inside), JONAH_GUARD_LOG=os.path.join(root, "log"))
    def call(path):
        p = subprocess.run(cmd, shell=True, input=json.dumps({"tool_name": "Write", "tool_input": {"file_path": path}, "cwd": os.path.dirname(inside)}),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60)
        return "deny" in (p.stdout or "")
    try:
        if not call(outside): raise ClaudeUnavailable("guard self-check FAILED: hook did not deny an outside write; refusing to run Claude Code unguarded")
        if call(inside): raise ClaudeUnavailable("guard self-check FAILED: hook denies everything (check Python path/quoting)")
    finally: shutil.rmtree(root, ignore_errors=True)
    _SELFCHECK_OK.add(cmd)

def build_args(system, extra_allow=(), model=None):
    a = ["-p", "--output-format", "json", "--permission-mode", "dontAsk", "--no-session-persistence", "--disable-slash-commands",
         "--allowedTools", *ALLOW, *extra_allow, "--disallowedTools", *DENY]
    a += ["--settings", hook_settings()]                      # PreToolUse guard enforces our sandbox on EVERY tool call (fail-closed)
    if model: a += ["--model", model]
    if system: a += ["--append-system-prompt", system]
    return a

class ClaudeCodeRunner:
    def __init__(self, usage_path, runner=subprocess.run, timeout=1800):
        self.usage_path, self.runner, self.timeout = usage_path, runner, timeout

    def available(self): return bool(find_cli())

    def _record(self, data):
        try:
            with open(self.usage_path, encoding="utf-8") as f: u = json.load(f)
        except (OSError, ValueError): u = {}
        day = u.setdefault(time.strftime("%Y-%m-%d"), {"input": 0, "output": 0, "calls": 0})
        us = data.get("usage") or {}
        day["input"] += us.get("input_tokens", 0) + us.get("cache_creation_input_tokens", 0); day["output"] += us.get("output_tokens", 0); day["calls"] += 1
        day["cc_cost_usd_list"] = round(day.get("cc_cost_usd_list", 0) + float(data.get("total_cost_usd") or 0), 4)   # list-price estimate; subscription is not billed per token
        os.makedirs(os.path.dirname(os.path.abspath(self.usage_path)), exist_ok=True)
        with open(self.usage_path, "w", encoding="utf-8") as f: json.dump(u, f)

    def run(self, prompt, workspace, system="", extra_allow=(), model=None, roots=None, read_only=()):
        """Returns (text, denials). denials = [{'tool':..., 'input':...}] the CLI refused (caller turns them into approval requests)."""
        exe = find_cli()
        if not exe: raise ClaudeUnavailable("Claude Code CLI not found on PATH (install Claude Code and sign in)")
        guard_selfcheck()
        fd, glog = tempfile.mkstemp(suffix=".jsonl"); os.close(fd)
        env = clean_env(); env["JONAH_GUARD_ROOTS"] = os.pathsep.join(roots or [workspace]); env["JONAH_GUARD_RO"] = os.pathsep.join(read_only)
        env["JONAH_GUARD_LOG"] = glog; env["JONAH_GUARD_APPROVED"] = json.dumps([p[5:-1] for p in extra_allow if p.startswith("Bash(") and p.endswith(")")])
        try:
            r = self.runner([exe, *build_args(system, extra_allow, model)], input=prompt, cwd=workspace, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=self.timeout, env=env)
        except subprocess.TimeoutExpired: raise ClaudeUnavailable("Claude Code run timed out; task will be retried from checkpoint")
        finally: pass
        out = (r.stdout or "").strip()
        try: data = json.loads(out)
        except ValueError:
            msg = (out + " " + (r.stderr or ""))[:300]
            if LIMIT_RX.search(msg): raise UsageLimit(msg)
            raise ClaudeUnavailable(f"Claude Code returned no JSON (exit {r.returncode}); sign in with `claude` once. {msg[:150]}")
        text = str(data.get("result", ""))
        if data.get("is_error") or r.returncode != 0:
            if LIMIT_RX.search(text): raise UsageLimit(text[:300])
            raise ClaudeUnavailable("Claude Code error: " + text[:300])
        self._record(data)
        denials = [{"tool": d.get("tool_name"), "input": d.get("tool_input")} for d in data.get("permission_denials", [])]
        try:
            with open(glog, encoding="utf-8") as f:
                for line in f:
                    g = json.loads(line)
                    if g.get("bash"): denials.append({"tool": "Bash", "input": g["input"], "reason": g["reason"]})
                    else: denials.append({"tool": g["tool"], "input": g["input"], "reason": g["reason"], "final": True})   # path/tool denials are never re-allowable
        except (OSError, ValueError): pass
        finally:
            try: os.remove(glog)
            except OSError: pass
        return text, denials

def denial_pattern(d):
    """Exact allow rule for ONE approved denial (never a wildcard)."""
    t, i = d["tool"], d.get("input") or {}
    if t == "Bash" and i.get("command") and not d.get("final") and not classify(i["command"]): return f"Bash({i['command']})"   # risky classes can never be approved in this mode
    return None   # only exact Bash commands can be re-allowed; file-tool denials stay denied
