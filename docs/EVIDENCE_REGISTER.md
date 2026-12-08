# Evidence Register

| Claim | Classification | Evidence | Verification status |
|---|---|---|---|
| Project is an isolated Git checkout; unrelated repositories were not modified | CODE-VERIFIED | public repository and local checkout | V1 tag and Phase 2 work remain scoped to this project |
| Seven ordered PostgreSQL schema bootstrap scripts execute | TEST-VERIFIED | `sql/schema/001`–`007`; fresh-volume CI and Compose smoke | PostgreSQL 16.15 ARM64 initialization passed for 001–004 in V1 smoke; 005–007 applied/tested on main and current CI |
| Seed and linked operational data load | TEST-VERIFIED | `sql/seed/seed.sql`, generator and loader | fresh 50k smoke and main 1m load; main has 1,000,002 trades total |
| V1.0 release baseline covers 15 core incident scenarios; Phase 2 adds temporal, reconciliation and warehouse regressions | TEST-VERIFIED | backend incident/integration tests; SQL diagnostics and runbook | V1.0 tag: 25 passing tests; current main: 28 tests plus 1m reconciliation, 1m warehouse parity and 50k restore drills |
| API serves database-derived operations and trade data | TEST-VERIFIED | `backend/app/main.py`, API tests | live PostgreSQL suite passed |
| Dashboard reads live API data | TEST-VERIFIED | frontend source/E2E and `docs/screenshots/dashboard.png` | 1 Playwright pass against real PostgreSQL-backed API |
| All supplied SQL modules execute | TEST-VERIFIED | `sql/diagnostics`, `bi`, `operations`, `performance`, `incidents` | executed with psql stop-on-error on PostgreSQL 16.15 at 1m |
| PostgreSQL integration suite | TEST-VERIFIED | backend tests and test report | V1 tag: 25 passed at 50k clean smoke and 1m; current main: 28 passed, 0 failed, 0 skipped against PostgreSQL 16.15 |
| Incremental trade warehouse ETL | TEST-VERIFIED | `sql/schema/007_incremental_trade_warehouse.sql`, `backend/app/load_warehouse.py`, `docs/warehouse/postgres16_arm64_incremental_trade_etl.json` | Progressively loaded 1,000,002 trades in 20 committed batches; exact persisted transaction-duration sum 16.269868s; independent source/fact row counts, quantities and rounded values all match; rollback-only integration test covers replay, late insert and Type 2 version selection |
| Persisted operational reconciliation run | TEST-VERIFIED | `sql/schema/006_operational_reconciliation_run.sql`, PostgreSQL integration test | REPEATABLE READ snapshot, T-1002 missing-invoice evidence, matching exception control count, same-scope idempotence; 1m full run captured 725,624 exceptions in 8.505s |
| 50k logical backup and restore drill | TEST-VERIFIED | `docs/backup_recovery/postgres16_arm64_50k_drill.json` | Source/restore counts, quantity control total and ordered row hash matched; PITR not tested |
| Bitemporal as-of contract selection | TEST-VERIFIED | `sql/schema/005_temporal_asof_api.sql`, temporal integration test | historical cutoff excludes later-recorded correction; overlap rejected on live PostgreSQL 16.15 |
| Progressive selective index benchmark | TEST-VERIFIED | benchmark script, docs, raw JSON | 50k, 100k, 1m; 7 repetitions per condition; equivalent rows; index restored; cache uncontrolled |
| CI includes real PostgreSQL plus UI E2E | TEST-VERIFIED | `.github/workflows/ci.yml` | V1 and Phase 2 main commits pass full GitHub Actions workflow |
| Schema 007 fresh-volume bootstrap and full CI | TEST-VERIFIED | GitHub Actions run `47961292435`, commit `dc658bec5629a9128a14be32c12a9630afe3a1e1` | PostgreSQL service initialized all seven schema files, loaded fixtures and 50k tier; backend and UI unit/build/E2E checks passed |
| SQL Server ARM64 runtime compatibility assessment | CODE-VERIFIED | `docs/SQL_SERVER_COMPATIBILITY.md`, Microsoft SQL Server Linux support references | No local SQL Server was started; Microsoft supports Linux container images only on x86-64 Intel/AMD and does not support emulation; T-SQL remains unexecuted |
| Prior project source audit | CODE-VERIFIED | `docs/PRIOR_PROJECT_SQL_AUDIT.md` with repository SHAs and paths | focused main plus selected historical paths/branches/tag inspected; prior tests not executed and full all-commit/all-branch audit remains incomplete |
| Production deployment, formal accounting compliance, validated institutional risk | CONFIRMED NOT IMPLEMENTED | synthetic learning project | must not be claimed |
