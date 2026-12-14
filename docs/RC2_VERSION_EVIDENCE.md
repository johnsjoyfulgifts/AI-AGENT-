# RC2 version evidence

Folder: `C:\Users\JONAH\JONAH AI OS`  (114 files hashed; excluded by rule: dirs ['backend/.venv', 'backend/jonah/__pycache__', 'backend/jonah/api/__pycache__', 'backend/jonah/backup/__pycache__', 'backend/jonah/documents/__pycache__', 'backend/jonah/engine/__pycache__', 'backend/jonah/storage', 'backend/jonah/tools/__pycache__', 'backend/migrations/__pycache__', 'backend/migrations/versions/__pycache__', 'data', 'dev', 'frontend/node_modules'], 2 secret/DB-type files by NAME only, never opened)

## Folder: authoritative version declarations
- `VERSION` -> **0.9.0 (release candidate - not production accepted)**
- `backend/jonah/__init__.py` -> **0.9.0**
- `frontend/package.json` -> **0.9.0**

## Folder: version strings mentioned (count of files)
- `0.9.0` in 6+ files e.g. ['README.md', 'VERSION']
- `0.0.1` in 1+ files e.g. ['docs/07_CONFIGURATION_AND_AGENTS.md']

## Folder: manifest/checksum files verified against actual file hashes
- {'manifest': 'release/JONAH_AI_OS_FINAL.zip.sha256', 'match': 1, 'MISMATCH': 0, 'not_found': 0}

---
## ZIP `C:\Users\JONAH\JONAH AI OS\release\JONAH_AI_OS_FINAL.zip`
- SHA-256: `b13a47c3b2776e03105b9dc62d3d9a99c007c60e051c7f0c37c239654900ad62`
- sidecar check: {'file': 'C:\\Users\\JONAH\\JONAH AI OS\\release\\JONAH_AI_OS_FINAL.zip.sha256', 'declared': 'b13a47c3b2776e03105b9dc62d3d9a99c007c60e051c7f0c37c239654900ad62', 'actual_matches': True}
- files hashed: 109
- authoritative version declarations: `VERSION`=0.9.0 (release candidate - not production accepted), `frontend/package.json`=0.9.0, `backend/jonah/__init__.py`=0.9.0
- version strings: ['0.9.0', '0.0.1']
- manifest checks: [{'manifest': 'MANIFEST.sha256', 'match': 106, 'MISMATCH': 0, 'not_found': 6}]
- **compare to folder:** identical 108, differing 0, only in folder 6, only in ZIP 1
  - differing sample: []
  - only in folder: ['.claude/launch.json', 'config/local_notes.json', 'docs/local/DISCOVERY_REPORT.md', 'release/JONAH_AI_OS_FINAL.zip', 'release/JONAH_AI_OS_FINAL.zip.sha256', 'scripts/ui_check_env.py']
  - only in ZIP: ['MANIFEST.sha256']

---
## CONCLUSION (laptop session, 2026-12-14)
- **Version: 0.9.0 (release candidate - not production accepted).** `VERSION`, `backend/jonah/__init__.py` and `frontend/package.json` all say 0.9.0, in the folder and in the ZIP. No "0.9.2 DEV RC2" string exists in either; that label is not supported by this evidence.
- **Folder == ZIP.** `C:\Users\JONAH\JONAH AI OS\release\JONAH_AI_OS_FINAL.zip` (SHA-256 `b13a47c3b2776e03105b9dc62d3d9a99c007c60e051c7f0c37c239654900ad62`, matches its `.sha256` sidecar): 108 shared files identical, 0 differing. Only in folder: local files (.claude/launch.json, config/local_notes.json, docs/local/DISCOVERY_REPORT.md, scripts/ui_check_env.py, the ZIP + sidecar themselves). Only in ZIP: MANIFEST.sha256. Both timestamps: ZIP 2026-12-05 23:34.
- **Unrelated ZIPs ignored.** The tool's auto-find also matched ~40 `JONAH_ENTERPRISES_*`/`JONAH_ERP_*` ZIPs (a different ERP product, r2_2_rc*, no 0.9.0 declarations). They are not RC2 of JONAH AI OS and were not used.
- **Tool caveat found:** the `storage` skip rule also hides source package `backend/jonah/storage/` (3 .py files). Verified separately: the 3 files in the folder are byte-identical to the ZIP's.
- Pre-work manifest: `C:\Users\JONAH\JONAH-DEV\rc2_original_manifest_before.json` (117 files, SHA-256 each).
