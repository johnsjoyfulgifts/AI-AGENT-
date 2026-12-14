# Decisions

- 2026-12-13 23:12 — Python stdlib-only CLI for memory/backup/guard; no external deps. Existing JONAH AI OS untouched.
- 2026-12-14 02:52 — SIMTA task blocked: no SIMTA repo, PDFs or comparison report accessible (repo list empty; user's laptop folders not offered to cloud sessions). No specs invented.
- 2026-12-14 03:08 — RC2/Windows agent/scheduler/Postgres not accessible: built independent integration-ready core; SQLite now, Postgres-portable. Claude via API key env only.
- 2026-12-14 04:13 — Encryption uses 'cryptography' lib (required for encrypted backups only); key only from JONAH_BACKUP_PASSPHRASE env.
- 2026-12-14 17:36 — Integration approved (owner option A): dev copy only; RC2 = system of record for tasks/approvals/audit; bridge additive behind flag; F1 patch stays unapplied but bridge enforces project isolation itself
