# F1 review (finance project isolation) — dev copy only
Patch: `patches/rc2_F1_finance_project_isolation.patch` (cut from a work copy; header paths remapped to `backend/...` -> `docs/evidence/f1_dev_path_mapped.patch`, content untouched). `git apply --check` on the dev copy: **clean**, no hunks failed. Original RC2 untouched (117/117 hashes + ZIP re-verified at Phase 2 start).

## What it changes (api/work.py only, +test file)
- `_finance_context(..., need)`: with `need="work"`, a user without work access to the project gets 404 (no-project entries need admin/owner).
- New `_entry_for` / `_project_for`: hidden entries/projects answer 404 "Not found".
- `GET /finance/entries`: non owner/admin only see entries of their visible projects (no-project entries hidden).
- add/void/verify entry, GET/PUT budgets use the helpers. security.py is NOT changed.

## Risks / conflicts
- Behaviour change only for roles below admin that hold finance.\*; today only admin/owner do, so current users see no change (admin/owner paths unchanged: tests prove it). Defence in depth.
- No conflict with the bridge: bridge keeps its own `visible_project_ids` checks and never feeds ledger rows to Claude.
- **Two residual leaks found in the patch itself** (my new tests caught them): (1) hidden entry/project answered `{"detail":"Not found"}` while a missing one answered `LedgerEntry not found` => existence oracle; (2) business-mismatch 422 was checked before access, so a hidden project of another business answered 422 instead of 404. Fixed in a separate commit **F1b** (3 small edits, same file).
- Not covered by F1 (pre-existing, unchanged): `/finance/overview`, parties, and `/api/actions` finance tools aggregate per business for anyone holding finance.view. Flagged for the owner; only matters if finance.view is ever given to non-admin roles.

## Evidence
- Commits in dev copy: tests (red) -> "F1: finance project isolation (dev only)" (patch verbatim) -> "F1b".
- RED: new role matrix tests on the pre-patch work.py: **12 failed / 9 passed** (the 9 are owner/admin/unauthenticated cases). GREEN after F1+F1b: **24 passed** (patch's own 3 tests + 21 matrix tests).
- work.py SHA-256: before `00a47ae958d23d378af71909fd54f14d684ece68316f0175451a58d37015c8e0`; after F1 verbatim `b86da83356d429f3e9a7503600f3cf45a536b757b34fd12a4827574b700ffd26`; after F1b `574586d2a36724e5d9ff09d016d570f26f4c5bea65d49b1cb1cee6b53115994a`.
