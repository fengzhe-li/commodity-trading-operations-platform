# Evidence Register

| Claim | Classification | Evidence | Verification status |
|---|---|---|---|
| Project is an isolated Git checkout; unrelated repositories were not modified | CODE-VERIFIED | repository boundary and prior audit report | no project commit yet; source files reviewed before publication |
| Four ordered PostgreSQL schema bootstrap scripts execute | TEST-VERIFIED | `sql/schema/001`–`004`; fresh-volume Compose smoke | PostgreSQL 16.15 ARM64 initialization passed for schema 001–004; 005 temporal API also applied and tested on main |
| Seed and linked operational data load | TEST-VERIFIED | `sql/seed/seed.sql`, generator and loader | fresh 50k smoke and main 1m load; main has 1,000,002 trades total |
| V1.0 release baseline covers 15 core incident scenarios; Phase 2 adds as-of leakage detection | TEST-VERIFIED | backend incident/integration tests; SQL diagnostics and runbook | V1.0 tag: 25 passing tests; main after temporal extension: 26 passing tests |
| API serves database-derived operations and trade data | TEST-VERIFIED | `backend/app/main.py`, API tests | live PostgreSQL suite passed |
| Dashboard reads live API data | TEST-VERIFIED | frontend source/E2E and `docs/screenshots/dashboard.png` | 1 Playwright pass against real PostgreSQL-backed API |
| All supplied SQL modules execute | TEST-VERIFIED | `sql/diagnostics`, `bi`, `operations`, `performance`, `incidents` | executed with psql stop-on-error on PostgreSQL 16.15 at 1m |
| PostgreSQL integration suite | TEST-VERIFIED | backend tests and test report | 25 passed, 0 failed, 0 skipped at 50k clean smoke and 1m main dataset |
| Bitemporal as-of contract selection | TEST-VERIFIED | `sql/schema/005_temporal_asof_api.sql`, temporal integration test | historical cutoff excludes later-recorded correction; overlap rejected on live PostgreSQL 16.15 |
| Progressive selective index benchmark | TEST-VERIFIED | benchmark script, docs, raw JSON | 50k, 100k, 1m; 7 repetitions per condition; equivalent rows; index restored; cache uncontrolled |
| CI includes real PostgreSQL plus UI E2E | CODE-VERIFIED | `.github/workflows/ci.yml` | local steps separately verified; remote CI awaits publication |
| Prior project source audit | CODE-VERIFIED | `docs/PRIOR_PROJECT_SQL_AUDIT.md` with repository SHAs and paths | shallow main-source inspection; historical commits/tests not comprehensively audited |
| Production deployment, formal accounting compliance, validated institutional risk | CONFIRMED NOT IMPLEMENTED | synthetic learning project | must not be claimed |
