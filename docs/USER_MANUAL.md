# User manual (simple)
1. Set your API key once in your own terminal/Windows environment variables as `ANTHROPIC_API_KEY` (never paste it in chat or files).
2. Start: `python -m jonah_core serve` -> open the printed link. Type in the box **"Enna work pannanum?"**, e.g. `WINNEX inventory system build pannu`.
3. Run queued work: `python -m jonah_core run` (a button for this is a pending UI item). Approvals appear on the page; press Approve/Deny.
4. If work stops (limit/blocked), just run again — it continues; completed tasks are not repeated.
5. See/correct memory: open `memory/USER_PROFILE.md` and `memory/PROJECT_MEMORY.md` and edit freely.
6. Add a business: edit `config/projects.json`.
Folders the agent may touch: only those passed to `build(roots=...)` (default `workspaces/`). Originals can be set read-only.
