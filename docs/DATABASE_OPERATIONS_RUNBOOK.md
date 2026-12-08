# Database Operations Runbook

1. Start isolated demo using `docker compose up --build -d`; wait for the DB healthcheck.
2. Schema files in `sql/schema/` bootstrap only when the named volume is empty. To reset synthetic state, `docker compose down -v` is destructive to that demo volume.
3. Load `sql/seed/seed.sql` and `sql/incidents/001_fault_fixtures.sql` using `docker compose exec -T db psql -v ON_ERROR_STOP=1 -U ops -d commodities < <file>`; the clean-volume smoke verified both scripts.
4. Check health with `pg_isready` and `SELECT now(), version()`; inspect long queries and blocked sessions with `sql/operations/001_monitoring.sql`.
5. Before upgrade, take a custom-format backup and restore it into a separate database, then compare row counts, control totals and a stable row hash. The 50k drill used:
   ```sh
   pg_dump -U ops -d commodities -Fc -f /tmp/commodity_restore_drill.dump
   createdb -U ops commodity_restore_drill
   pg_restore -U ops -d commodity_restore_drill /tmp/commodity_restore_drill.dump
   sha256sum /tmp/commodity_restore_drill.dump
   ```
   The source/restored trade, delivery and invoice counts, contract quantity total and ordered trade reference/status hash matched. Evidence: `docs/backup_recovery/postgres16_arm64_50k_drill.json`.
6. The eleven ordered schema files are the current bootstrap sequence. CI run `47967891916` verified a clean bootstrap of 001–011, 32 backend tests, frontend tests/build and Playwright E2E. The local suite now adds a write-skew/40001 isolation experiment and passes 33 tests; that regression is in the next CI run. A versioned upgrade/downgrade migration history is not implemented. Never execute an unreviewed production remediation from this demo.
7. Failed report refresh should keep previous successful report and mark job failed; no refresh procedure/recovery task is currently implemented.

PITR/WAL archiving, `pg_stat_statements`, pooling, connection exhaustion and migration rollback have not been configured or verified. Repeat the dump/restore procedure with a durable backup destination before any non-demo use.
