# Decisions

- 2026-12-13 23:12 — Python stdlib-only CLI for memory/backup/guard; no external deps. Existing JONAH AI OS untouched.
- 2026-12-14 02:52 — SIMTA task blocked: no SIMTA repo, PDFs or comparison report accessible (repo list empty; user's laptop folders not offered to cloud sessions). No specs invented.
- 2026-12-14 03:08 — RC2/Windows agent/scheduler/Postgres not accessible: built independent integration-ready core; SQLite now, Postgres-portable. Claude via API key env only.
- 2026-12-14 04:13 — Encryption uses 'cryptography' lib (required for encrypted backups only); key only from JONAH_BACKUP_PASSPHRASE env.
- 2026-12-14 17:36 — Integration approved (owner option A): dev copy only; RC2 = system of record for tasks/approvals/audit; bridge additive behind flag; F1 patch stays unapplied but bridge enforces project isolation itself
- 2026-12-14 18:10 — Owner confirmed RC2 target = JONAH AI OS 0.9.0 RC (folder==ZIP, evidence docs/RC2_VERSION_EVIDENCE.md). Integration continues on dev copy; F1 unapplied.
- 2026-12-15 00:01 — MANAGER maps to RC2 admin (no manager role); owner-only approval via runtime wrapper of approvals.decide when flag on; task created_by reassigned to runner on Run, requester kept in plan+audit
- 2026-12-14 18:36 — Owner approved (2026-12-14): F1 review+apply to DEV COPY ONLY; Employee dashboard panel; Claude-command approvals via RC2 approvals; fix Manager/Staff creator authority (no silent ownership change/no broader authority). Stop after dev phase for acceptance.
- 2026-12-15 00:42 — Phase 2: created_by never changes; profile=narrower(requester,runner); tool permission employee.submit; command approvals consumed at run start
