# SQL Diagnostics Library

| Script | Business problem | Core tables / SQL | Expected behavior and interpretation | Edge cases / verification |
|---|---|---|---|---|
| `sql/diagnostics/001_reconciliation.sql` | Find missing invoice, delivery shortfall, inventory balance, event duplicate, outstanding invoice, stale status, failed batch, delayed integration, latest FX | anti-join, CTE, preaggregation, FILTER, windows | exception rows are candidates requiring investigation | no rows is clean only when input data is complete; NULL/no events handled with COALESCE/NOT EXISTS. Executed on PostgreSQL 16.15; selected incident cases asserted |
| `sql/diagnostics/002_incident_library.sql` | Diagnose the 15 original incidents, including fan-out, settlement arithmetic, status and FX | JSONB, aggregate, LAG, LATERAL, NOT EXISTS | compare source records across lifecycle boundaries | amounts, units, timezone cutoffs and absent records need fixtures; executed on PostgreSQL 16.15; INC-001–015 tests cover core detection cases |
| `sql/bi/001_business_intelligence.sql` | Revenue/margin proxy, counterparty concentration, inventory turnover proxy, shipment performance, settlement delay, incident trend, reconciliation gap, grouping totals | CTE, windows, FILTER, GROUPING SETS | produce product/counterparty/time reporting datasets | margin/turnover are proxies with assumptions; empty denominators guarded via NULLIF |
| `sql/performance/001_plans.sql` | Establish plan and buffer evidence | EXPLAIN ANALYZE JSON/BUFFERS | actual rows/timing/node types alongside estimate | EXPLAIN ANALYZE executes the statement; only use safe SELECT or rollback writes |
| `sql/operations/001_monitoring.sql` | Identify long and blocking sessions | `pg_stat_activity`, `pg_blocking_pids`, `pg_locks` | show current waits and lock owners | requires privileges; pg_stat_statements optional |
| `sql/incidents/002_transaction_safety.sql` | Explain rollback/locking pattern | BEGIN, SAVEPOINT, ROLLBACK, FOR UPDATE/SERIALIZABLE | whole operation is atomic; serialization failures require transaction retry | illustrative sketch, not executable business workflow |
| `sql/incidents/003_outbox_and_remediation.sql` | Illustrate outbox claim and read-only investigation | `FOR UPDATE SKIP LOCKED` | workers avoid claiming same pending row | actual publish/update orchestration remains unimplemented |

Scripts target PostgreSQL 16. Run against disposable synthetic DB only until reviewed. Each diagnostic is read-only except explicitly transactional examples.
