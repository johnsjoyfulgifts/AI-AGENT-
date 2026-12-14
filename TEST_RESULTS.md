# Test Results

## 2026-12-13 23:12 — agent tooling unit tests — PASS
```
Ran 10 tests in 0.842s

OK
```

## 2026-12-13 23:12 — sample inventory tests — PASS
```
Ran 8 tests in 0.006s

OK
```

## 2026-12-14 03:06 — v1.0 core: 53 tests (unit, integration, security, web, recovery) — FAIL
```
Ran 53 tests in 5.194s

FAILED (errors=1)
```

## 2026-12-14 03:08 — v1.0.0-dev 53 tests x8 stable; fresh-install from release ZIP: 53 OK — PASS
```

OK
```

## 2026-12-14 03:24 — after Windows fixes (Linux run; Windows rerun by owner pending) — PASS
```

OK (skipped=1)
```

## 2026-12-14 03:28 — WINDOWS (owner laptop, Python 3.12): 56 tests OK, 1 skipped (symlink privilege) — PASS
```
OK (skipped=1)
```

## 2026-12-14 04:14 — v1.0.0-rc1-core: 71 tests OK (Linux); fresh install from ZIP OK; Windows rerun pending — PASS
```

OK (skipped=1)
```

## 2026-12-14 04:58 — rc2-core: claude -p backend + guard; 88 tests OK; live CLI confinement OK (Linux); Windows pending — PASS
```

OK (skipped=3)
```


## 2026-12-14 RC2 F1 fix (work/rc2 copy)
- New tests/test_finance_isolation.py: 3 FAILED on original RC2 (leak confirmed), 3 passed on fix.
- Full RC2 suite on fixed copy: 163 passed, 1 skipped (was 160/1). This repo: 56 tests OK (1 skipped).

## 2026-12-14 09:55 — WINDOWS (owner laptop) after rebase onto rc1-core: 71 tests OK, 1 skipped — PASS
## 2026-12-14 16:31 — rc3-core: 92 unit OK, 0 ResourceWarnings; verify_cc_guard live Linux 90 PASS/0 FAIL/6 NOT TESTED (Windows-only) — PASS
```

OK (skipped=3)
```

## 2026-12-14 17:33 — rc4 Linux 93 unit OK. WINDOWS (owner laptop): guard 89 PASS/0 FAIL, live 96 PASS/0 FAIL/0 NOT TESTED — PASS
```

OK (skipped=3)
```


## 2026-12-14 laptop baseline (before any integration change)
- RC2 0.9.0 dev copy (`C:\Users\JONAH\JONAH-DEV\rc2-integration`, own venv): **160 passed, 1 skipped** in 89s = matches audit, no difference.
- This repo (`tests/`, run with RC2 venv pytest): **97 passed, 3 skipped**.
- `tools/verify_cc_guard.py`: **89 PASS, 0 FAIL, 1 NOT TESTED** (live item, needs --live).

## 2026-12-15 Integration (RC2 0.9.0 dev copy + employee_bridge)
- RC2 suite + 41 bridge tests: 201 passed / 1 skipped (baseline 160/1). Flag ON full run: 200 passed / 2 skipped / 1 deselected.
- Live smoke (real claude -p 2.1.332, disposable workspace): PASS. This repo: 98 passed / 3 skipped. verify_cc_guard: 89 PASS / 0 FAIL / 1 NOT TESTED.
- Originals re-hashed: 117/117 + ZIP SHA-256 identical. Dev ZIP SHA-256 ee7d4992e7adb1990a594f692a830c3c4ebdefff0b1ffa6453d38aeb1995ee0d. Details: docs/INTEGRATION_REPORT.md

## 2026-12-15 Phase 2 (dev copy)
- RC2 suite flag OFF 269p/3s; flag ON 268p/3s/1 deselected; from extracted DEV2 ZIP 269p/3s. F1 matrix red 12 failed -> green 24 passed. This repo 98p/3s; guard 89 PASS, live 96 PASS. Live bridge smoke (staff profile + blocked-command round trip) PASS. UI per role: docs/evidence/ui. Details: docs/FINAL_ACCEPTANCE_REPORT.md
