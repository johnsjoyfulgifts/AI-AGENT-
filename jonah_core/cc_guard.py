"""PreToolUse hook for Claude Code runs. Enforces OUR sandbox on every tool call; FAILS CLOSED (any error => deny).
Env: JONAH_GUARD_ROOTS, JONAH_GUARD_RO (os.pathsep lists), JONAH_GUARD_APPROVED (JSON list of exact approved Bash commands), JONAH_GUARD_LOG."""
import json, os, re, shlex, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from jonah_core.sandbox import Sandbox, AccessDenied, is_drive_relative
from jonah_core.risk import classify
from jonah_core.executor import vet_command, exe_problem

FILE_TOOLS = {"Read": ("file_path", False), "Edit": ("file_path", True), "Write": ("file_path", True), "NotebookEdit": ("notebook_path", True),
              "Glob": ("path", False), "Grep": ("path", False), "MultiEdit": ("file_path", True)}
HARMLESS = {"TodoWrite"}
META = re.compile(r"[;&|<>`\n]|\$\(|\$\{")

def decide(tool, inp, cwd, sb, approved):
    """-> (allow: bool, reason, is_bash_candidate)"""
    if tool in HARMLESS: return True, "", False
    if tool in FILE_TOOLS:
        key, write = FILE_TOOLS[tool]; p = inp.get(key) or cwd
        if ".." in str(inp.get("pattern", "")).replace("\\", "/").split("/"): return False, "pattern traversal", False
        if os.name == "nt" and is_drive_relative(p): return False, f"drive-relative path not allowed: {p}", False
        sb.resolve(p if os.path.isabs(p) else os.path.join(cwd, p), write=write); return True, "", False
    if tool == "Bash":
        cmd = (inp.get("command") or "").strip()
        if cmd in approved: return True, "", False
        risks = classify(cmd)
        if risks: return False, f"risky: {risks}", True
        try: raw = shlex.split(cmd, posix=(os.name != "nt"))
        except ValueError: return False, "unparseable command", True
        if raw:
            prob = exe_problem(raw)
            if prob: return False, prob, True                 # report the real reason first (e.g. curl is not allow-listed)
        argv = vet_command(cmd, sb, cwd)                    # raises AccessDenied (meta chars, any path argument outside sandbox / credential file)
        prob = exe_problem(argv)
        if prob: return False, prob, True
        return True, "", False
    return False, f"tool not permitted: {tool}", False

def main():
    def deny(reason, tool="?", inp=None, bash=False):
        lg = os.environ.get("JONAH_GUARD_LOG")
        if lg:
            try:
                with open(lg, "a", encoding="utf-8") as f: f.write(json.dumps({"tool": tool, "input": inp or {}, "reason": reason, "bash": bash}) + "\n")
            except OSError: pass
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": f"JONAH guard: {reason}"}}))
        sys.exit(0)
    tool = inp = None
    try:
        ev = json.load(sys.stdin); tool, inp, cwd = ev.get("tool_name"), ev.get("tool_input") or {}, ev.get("cwd") or os.getcwd()
        roots = [r for r in os.environ.get("JONAH_GUARD_ROOTS", "").split(os.pathsep) if r]
        if not roots: return deny("no approved roots configured", tool, inp)
        sb = Sandbox(roots, [r for r in os.environ.get("JONAH_GUARD_RO", "").split(os.pathsep) if r])
        ok, reason, bash = decide(tool, inp, cwd, sb, set(json.loads(os.environ.get("JONAH_GUARD_APPROVED", "[]"))))
        if not ok: return deny(reason, tool, inp, bash)
    except AccessDenied as e: return deny(str(e), tool, inp)
    except BaseException as e: return deny(f"guard error (fail-closed): {type(e).__name__}", tool, inp)

if __name__ == "__main__": main()
