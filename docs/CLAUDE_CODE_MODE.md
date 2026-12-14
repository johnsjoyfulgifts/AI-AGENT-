# Claude Code mode (`claude -p`) — no API key
`config/claude.json` -> `"backend": "auto"` (API key if set, else local Claude Code CLI) | `"api"` | `"claude_code"`.
Requires: Claude Code installed and signed in once (`claude`). Uses your Claude plan's usage limits (not per-token billing). ANTHROPIC_API_KEY and other secret env vars are stripped from the child process so your plan login is used.
## How it is contained (verified live against CLI 2.1.346 on Linux)
1. `--permission-mode dontAsk` (never auto-approves) + deny-list (rm/del/curl/wget/powershell/git push/pip install/web tools/secret file reads).
2. **PreToolUse guard hook** (`jonah_core/cc_guard.py`) runs before EVERY tool call and applies the same Sandbox as API mode: approved folders only, originals read-only, credential files blocked, Windows stream/device names blocked. Bash is checked against the allow-list and risk rules; chaining/redirection blocked. **Fail-closed.**
3. Blocked Bash commands become owner approval requests; approving allows that **exact command only**. File/path denials are final.
4. Live test `JONAH_LIVE_CC=1 python -m unittest tests.test_core.TestLiveConfinement` proves: outside write blocked, `.env` unreadable, `rm` denied, in-workspace write works.
## Honest limits
- Weaker than API mode: an allowed `python script.py` can do anything Python can with your user rights. Keep project folders separate and review scripts the agent writes.
- If the hook fails to load, tools would not be guarded: run the live confinement test after every Claude Code update. **Unverified on Windows until you run it there.**
- Plan terms/limits apply; for heavy unattended use check Anthropic's current terms. Do not share your login with others.
