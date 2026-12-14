# JONAH Personal AI Employee — எளிய வழிகாட்டி (Tanglish)
**Ippo work aagurathu:** task type pannunga → plan → agents work → tests → report. Approval thevai-na unga permission kekkum.
## Start
1. PowerShell: `cd $HOME\JONAH-DEV\AI-AGENT-`  →  `python -m jonah_core serve`
2. Terminal-la vara link-ai browser-la open pannunga (127.0.0.1 — unga PC-la mattum).
3. "Enna work pannanum?" box-la type: `WINNEX inventory system build pannu`  → **Add task**
4. **Run queued work now** click. Progress refresh pannina theriyum.
5. "Approval requests" la Approve / Deny — delete, deploy, message anuppuradhu pondra risky work-ku neenga than OK sollanum.
## API key illama use pannalam (claude -p mode)
Claude Code CLI install + `claude` oru thadavai sign-in pannirunthaa, API key thevai illai: dashboard-la "Claude: ready (Claude Code login, no API key)" nu varum. Unga Claude Pro limit-ku ulla than velai nadakkum; limit vandha work save aagi, pinnadi thodarum.
Risky command-ai guard thaduthu → Approval request-ah varum.

## API key (optional; unga PC-la mattum, chat-la paste panna koodathu)
Windows key → "Edit environment variables for your account" → New → `ANTHROPIC_API_KEY` = key. PowerShell/Claude Code restart.
Backup encryption-ku: `JONAH_BACKUP_PASSPHRASE` (12+ eluthukal) same maathiri set pannunga; `pip install -r requirements.txt`.
## Schedule (thaanaga run)
`python -m jonah_core schedule add "WINNEX stock report" --every 1440` (1440 = oru naal) → `python -m jonah_core schedule daemon`
## Work stop aanaal
Limit/error vandha: thirumba `Run queued work now`. Mudincha work repeat aagadhu.
## Nambikkai
Memory: `memory\USER_PROFILE.md`, `memory\PROJECT_MEMORY.md` — neenga edit pannalam. Password/key memory-la save aagadhu.
SIMTA, WINNEX data separate; naan data kandupidikka maaten — neenga kudutha files mattum.
