# Technical Consolidation Matrix

| Prior project pattern | Verified source | Consolidated design in this repo | Status / limit |
|---|---|---|---|
| KPI aggregations and T-SQL | `retail-sales-analytics-dashboard/SQL/retail_sales_queries.sql` | `sql/bi/001_business_intelligence.sql` | Implemented; PostgreSQL only for now. |
| BI views, ranking and delivery metrics | `cycling-business-analysis-sql-tableau/sql/view/`, `sql/analysis/` | Reporting views and window queries | Executed in PostgreSQL 16.15; selected queries tested. |
| Idempotent events, ordering, rollback, real concurrent test structure | `edge-to-cloud-iot-event-platform/backend/database/`, `tests/integration/test_postgres.py` | `raw.integration_events`, source/event unique key, transactional outbox and concurrency runbook | Basic key/unique constraint implemented; two-session inventory reservation tested; event publishing workflow remains incomplete. |
| Versioned DB migrations | FKIP `alembic/versions/0001_initial_production_schema.py` | Schema SQL is currently bootstrap DDL; Alembic conversion is pending. | Confirmed not implemented as Alembic migration yet. |
| Bitemporal provenance and point-in-time admissibility | Indy `pipeline/provenance.py`, `pipeline/validation.py` | `temporal.contract_versions`, market price recording time, parameterized as-of function and immutable contract report snapshot | Late-correction cutoff, report hash/replay and mutation rejection tested against PostgreSQL 16.15; broader temporal report families remain open. |
| Incremental sync state | Job Intelligence `src/jobintel/storage/repository_store.py` | `warehouse.etl_watermarks`, `warehouse.load_trade_batch` | ID-watermarked transactional trade loader passed 1,000,002-row source-target controls and replay/late-insert regressions; append-only updates and other warehouse facts remain open. |
| API/domain repository boundary | FKIP, AFRA and recommendation API/database paths | Read-only FastAPI routes backed by PostgreSQL SQL | Fixed read-only routes tested against PostgreSQL; authentication and live least-privilege account verification remain incomplete. |
| Recovery validation | Cross-machine migration recovery workflows | DB backup/restore runbook and manifests | 50k logical backup/restore drill passed with row/control/hash parity; PITR remains open. |

The new project's current work is synthetic and independent. No prior system was integrated or copied.
