# Open this project in Claude Code on your Windows laptop (one-time)

## A. Install prerequisites (skip any you already have)
1. Git for Windows: https://git-scm.com/download/win (default options).
2. Python 3.11+ : https://www.python.org/downloads/ (tick **Add python.exe to PATH**).
3. Claude Code for Windows (desktop app, or CLI: https://claude.com/claude-code). Sign in with your Claude account.

## B. Get the project (does not touch JONAH AI OS)
Open **PowerShell** and run each line:
```powershell
cd $HOME
mkdir JONAH-DEV
cd JONAH-DEV
git clone https://github.com/johnsjoyfulgifts/AI-AGENT-.git
cd AI-AGENT-
git checkout claude/magical-meitner-1l97a3
git status
git log --oneline -3
```
Expected: branch `claude/magical-meitner-1l97a3`, latest commit "JONAH Personal AI Employee v1.0.0-dev core, docs, release ZIP", clean status.
If the clone asks you to sign in to GitHub, use the browser sign-in window (Git Credential Manager). Never type tokens into chat.

## C. Verify
```powershell
python -m unittest discover -s tests
```
Expected: `OK` (53+ tests). Any failure on Windows is a real Windows defect: tell Claude Code, it will fix it.
Release ZIP check:
```powershell
cd dist
(Get-FileHash .\jonah-personal-ai-employee-1.0.0-dev.zip -Algorithm SHA256).Hash.ToLower()
type .\jonah-personal-ai-employee-1.0.0-dev.zip.sha256
```
The two hashes must match.

## D. Open in Claude Code
Start Claude Code **inside** `AI-AGENT-` (desktop app: Open folder -> `JONAH-DEV\AI-AGENT-`; CLI: `claude` in that folder). Then type:
> /resume

Then give the audit instruction (read-only, safe):
> JONAH AI OS RC2 folder is at <your folder path>. Audit it read-only (do not modify, do not read .env/keys/databases content). Then continue the roadmap in CONTINUATION_CHECKPOINT.md.

Claude Code on the laptop can read that folder directly. If it asks permission to read a folder, approve **that folder only**.

## E. Claude API key (do this yourself, never in chat)
The agent reads environment variable `ANTHROPIC_API_KEY`. Get a key at console.anthropic.com (API access is billed separately from a Claude.ai subscription).
1. Press Windows key, type **Edit environment variables for your account**, open it.
2. Under *User variables* click **New** -> Name `ANTHROPIC_API_KEY`, Value = your key -> OK -> OK.
3. Close and reopen PowerShell/Claude Code. Check without printing the key:
```powershell
if ($env:ANTHROPIC_API_KEY) { "key is set" } else { "key missing" }
```
Do not put the key in any file, `.env` in the repo, screenshot, or chat. If it ever leaks, revoke it in the console and create a new one.
