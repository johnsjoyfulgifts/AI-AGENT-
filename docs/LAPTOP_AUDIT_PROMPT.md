# Paste into Claude Code on the laptop (folder: AI-AGENT-), after /resume
Audit JONAH AI OS RC2 at <PATH> READ-ONLY (never modify; never open .env, keys, or database contents; copy nothing out of the folder).
Report to docs/RC2_AUDIT.md: structure, version, modules, tests (run them only on a COPY in JONAH-DEV\rc2-dev-copy), scheduler, Windows agent, DB setup, roles/permissions.
Then on the copy: reproduce the finance-task privacy leak, fix it, add tests for OWNER/MANAGER/STAFF/VIEWER. Do not migrate business data or touch the running trial. Update the 7 memory files and commit on this branch.
