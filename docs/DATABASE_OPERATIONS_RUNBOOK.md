# Database Operations Runbook

1. Start isolated demo using `docker compose up --build -d`; wait for the DB healthcheck.
2. Schema files in `sql/schema/` bootstrap only when the named volume is empty. To reset synthetic state, `docker compose down -v` is destructive to that demo volume.
3. Load `sql/seed/seed.sql` and `sql/incidents/001_fault_fixtures.sql` using `docker compose exec -T db psql -v ON_ERROR_STOP=1 -U ops -d commodities < <file>`; the clean-volume smoke verified both scripts.
4. Check health with `pg_isready` and `SELECT now(), version()`; inspect long queries and blocked sessions with `sql/operations/001_monitoring.sql`.
5. Before upgrade, take `pg_dump -Fc`; restore into a fresh isolated DB with `pg_restore`, then compare row counts, sums and fixture hashes. No backup/restore drill has been run.
6. The four ordered schema files are a tested empty-volume bootstrap baseline; a versioned upgrade/downgrade migration history is not implemented. Never execute an unreviewed production remediation from this demo.
7. Failed report refresh should keep previous successful report and mark job failed; no refresh procedure/recovery task is currently implemented.

PITR/WAL archiving, `pg_stat_statements`, pooling, connection exhaustion and migration rollback have not been configured or verified.
