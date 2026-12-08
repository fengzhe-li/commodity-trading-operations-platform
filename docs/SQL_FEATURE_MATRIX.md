# SQL Feature Matrix

Status is evidence-based: **executed** means the SQL module was sent to PostgreSQL 16.15 with stop-on-error; **tested** means a regression assertion exercised its behavior. A successful SQL parse alone does not imply the full operational workflow is complete.

| Capability | Business purpose | Implementation | Test evidence | Execution status | Known limitation |
|---|---|---|---|---|---|
| PK/FK/CHECK/UNIQUE constraints | Prevent invalid quantities, orphan records, duplicate source keys | `sql/schema/001_initial.sql`–`005_temporal_asof_api.sql` | PostgreSQL invalid-quantity and duplicate-event tests | Executed and tested | No exclusion/deferred temporal constraint yet |
| Inner/left/anti joins and pre-aggregation | Trace lifecycle gaps without join fan-out | `sql/diagnostics/001_reconciliation.sql` | incident tests INC-002–005 | Executed and tested | Diagnostics identify exceptions; no general persisted matching batch |
| CTEs, windows, LAG, conditional aggregates | Incident trends and operational analytics | `sql/diagnostics/002_incident_library.sql`, `sql/bi/001_business_intelligence.sql` | incident test; all SQL scripts run | Executed; selected cases tested | Not all reporting queries have independent row-by-row assertions |
| JSONB event inspection | Detect repeated business identifiers and delayed events | `sql/diagnostics/002_incident_library.sql` | INC-001, 008, 013, 015 | Executed and tested | Business duplicates require human classification |
| Views and materialized views | Operational balance and reporting | schema 001–002, BI SQL | API and settlement tests | Executed and tested | Materialized-view refresh recovery is not implemented |
| Ledger balance/post/immutability functions | Reject unbalanced posting and edits to posted entries | `sql/schema/002_ledger_temporal_warehouse.sql`, `003_workflows_security.sql` | ledger integration test covers draft rejection, balanced post, immutability | Executed and tested | Simplified functional currency; no formal accounting compliance or FX rounding boundary tests |
| Bitemporal columns / as-known view | Preserve effective and recording times | schema 002, temporal views, `sql/schema/005_temporal_asof_api.sql` | PostgreSQL test verifies recorded-time cutoff and rejects an overlap | Executed and selected point-in-time behavior tested; report snapshot execution incomplete | No exclusion constraint or parameterized historical report runner |
| EXPLAIN ANALYZE and BUFFERS | Diagnose plan and I/O behavior | `sql/performance/001_plans.sql`, `backend/app/benchmark_query.py` | 7 repeats each at 50k, 100k, 1m | Executed and measured | One selective lookup; cache uncontrolled |
| Row locking / concurrent reservation | Protect inventory balance from oversubscription | schema reservation function, `sql/incidents/002_transaction_safety.sql` | two independent PostgreSQL connections; one 7-unit reservation accepted from 10 units | Executed and tested | Other isolation anomalies not experimentally catalogued |
| T-SQL compatibility | Demonstrate selected dialect mappings | `sqlserver/001_compatibility.sql` | none; no SQL Server engine | Script only, unverified | Must not claim SQL Server runtime parity |
| RLS and role-based support | Restrict operational access | security schema/source notes | role-verification tests pending | Design/source only | API is fixed-query but authentication is not implemented |

All listed PostgreSQL schema, diagnostics, BI, operations, performance, and incident SQL files were executed on PostgreSQL 16.15. Full exact outputs and test counts are in `docs/TEST_REPORT.md` and `docs/EVIDENCE_REGISTER.md`.
