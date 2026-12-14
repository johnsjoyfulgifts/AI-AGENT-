# Backup & recovery
Auto-backup (tar.gz in `data/backups/`) before every overwrite/delete. Restore: `Executor.rollback(archive)`; tested. Deliveries: `make_zip` writes `<zip>.sha256`; `verify_zip` checks it.
Task recovery: restart -> `run` requeues interrupted tasks (max 3 retries). Audit chain check: `AuditLog.verify()`.
Not done: backup *encryption* (pending decision on key management — see SECURITY_REPORT).
