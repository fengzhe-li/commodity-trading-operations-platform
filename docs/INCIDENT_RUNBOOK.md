# Incident Runbook and Catalogue

Workflow: report → triage severity/priority and impacted processes → preserve evidence → run read-only SQL → classify root cause → choose bounded remediation or escalation → verify before/after → close with review. Each investigative action belongs in `support.incident_investigations`; data-changing action requires separately approved remediation and audit evidence. API currently has no write path, so all remediation remains operator-controlled SQL in a disposable environment.

| ID | Scenario and impact | Detection / likely cause | Safe response and verification | Current evidence |
|---|---|---|---|---|
| INC-001 | Duplicate trade booking | Diagnostic 001 duplicate business ref; repeated source event / missing idempotency | hold duplicate candidate, compare payload/source keys; unique source key enforced | PostgreSQL test INC-001 passes |
| INC-002 | Inventory overstatement | Use preaggregation query vs fan-out join; multiple receipts/issues | Recompute independently and reconcile movement rows | PostgreSQL test INC-002 passes |
| INC-003 | Missing invoice | NOT EXISTS for confirmed/delivered trades | invoice candidate investigation; never auto-create | PostgreSQL test INC-003 passes |
| INC-004 | Shipment quantity mismatch | Contract, shipment, accepted delivery totals | inspect partials, unit and tolerance; issue amendment only if approved | PostgreSQL test INC-004 passes |
| INC-005 | Settlement amount mismatch | invoice formula and payments view | recalc quantity×price+adjustment and verify FX/payment refs | PostgreSQL test INC-005 passes |
| INC-006 | Stale trade status | latest status history vs current state | inspect actor/timestamps; controlled transition only | PostgreSQL test INC-006 passes |
| INC-007 | Failed batch leaves stale report | failed job and report freshness | retain last successful report; rerun idempotently after source health | PostgreSQL test INC-007 passes; automated retry not implemented |
| INC-008 | Duplicate integration events | raw JSON business-key grouping and unique source/event key | replay idempotently; compare payload hashes | PostgreSQL test INC-008 passes |
| INC-009 | Concurrent inventory update | negative position and reservation totals | serialize by locked position row; run competing-session test | PostgreSQL test INC-009 uses two concurrent connections; passes |
| INC-010 | Partial transaction failure | injected exception in multi-step transaction | rollback whole transaction and verify zero partial rows | PostgreSQL test INC-010 injects constraint failure and verifies rollback |
| INC-011 | Slow operational query | EXPLAIN ANALYZE protocol | compare plan, buffers, repeated timings and result parity | PostgreSQL test INC-011 measures plan; broader workload benchmark remains limited |
| INC-012 | API vs DB inconsistency | compare fixed API predicates and authoritative row | check timezone/filters and bound query | PostgreSQL test INC-012 compares API and source row |
| INC-013 | Missing/delayed integration data | event SLA query | within-SLA vs overdue; escalate only after SLA | PostgreSQL test INC-013 passes |
| INC-014 | Incorrect FX selection | lateral latest-not-after rate and staleness | freeze rate date/source and recalc affected invoice | PostgreSQL test INC-014 passes |
| INC-015 | Duplicate/partial settlement | invoice balance view and unique external reference | bank ref match; avoid double-counting payment candidates | PostgreSQL test INC-015 passes |
| INC-016 | Historical data leaks into as-of report | `temporal.contract_terms_as_of` at historical knowledge cutoff | verify corrected late-arriving terms appear only after their recorded time; exclusion rejects overlapping rectangles | PostgreSQL point-in-time regression test passes |
| INC-017 | Wrong SCD version selected | current flag/effective range checks | resolve exact business date and preserve prior version | PostgreSQL warehouse regression versions a changed product, preserves its prior row, and verifies newly loaded facts reference the one current Type 2 row; source-time semantics remain load-date only |
| INC-018 | Late-arriving warehouse record | ID cursor compared with older business timestamp | load by monotonic source ID, reconcile batch controls and preserve source time | PostgreSQL warehouse regression inserts historical booked_at after the cursor and verifies it loads; already-watermarked corrections remain unsupported |
| INC-019 | Duplicate incremental ETL | replayed ID watermark would duplicate fact rows | transactional watermark, fact unique key/upsert and batch source-target controls | PostgreSQL regression forces a batch replay and confirms four source IDs remain four fact rows; verified for trade fact only |
| INC-020 | Unbalanced ledger entry | `ledger.assert_balanced` | reject posting; correct with compensating reversal | PostgreSQL test verifies rejection, balanced reversal and duplicate-reversal constraint |
| INC-021 | Ambiguous settlement match | multiple candidate bank/payment rows | mark UNRESOLVED, request owner review | exact-reference match/check function is implemented and tested; ambiguous amount/time candidate generation is still unimplemented, so this incident itself remains unverified |
| INC-022 | Write skew | two independent rows satisfy stale aggregate | SERIALIZABLE and retry 40001 or lock invariant row | two-session PostgreSQL regression reproduces both rows deactivating under REPEATABLE READ; SERIALIZABLE aborts one transaction with 40001 and preserves one active row |
| INC-023 | Deadlock | `pg_locks` / blocked query report | preserve SQLSTATE 40P01; retry only idempotent unit; normalize lock order | monitoring SQL only |
| INC-024 | Serialization failure | SQLSTATE 40001 | bounded retry whole transaction with idempotency key | recommendation only |
| INC-025 | Incorrect historical FX | missing/stale/bad recording time | select business-effective and known-at cutoff rate | temporal FX extension pending |
| INC-026 | Materialized view refresh failure | refresh error/stale timestamp | keep last good view, mark failed job, retry refresh | view exists; recovery absent |
| INC-027 | Connection exhaustion | `pg_stat_activity` counts and pool waits | identify caller, bound pool, drain safely | monitoring query incomplete for pool |
| INC-028 | Blocking transaction | `pg_blocking_pids` | capture blocker and transaction age; escalate before cancel | SQL source |
| INC-029 | Failed schema migration | migration error state and catalog diff | stop writes, restore backup/forward fix; rollback unverified | migration process not implemented |
| INC-030 | Backup/restore verification failure | counts/control totals/hash mismatch | quarantine restore and repeat from known backup | successful 50k restore control drill passed; injected restore-failure incident not reproduced |

The v1.1.0 baseline covers INC-001–020 with executable checks for the V1 incidents, temporal cutoff, SCD selection, late arrival, duplicate ETL replay and ledger posting. The post-release payment/bank regression verifies exact reference matching and preserves discrepancy evidence, but does not reproduce ambiguous matching (INC-021). Write skew under REPEATABLE READ and prevention through SERIALIZABLE were reproduced in independent PostgreSQL sessions (INC-022). INC-023–030 remain roadmap entries. Some tests verify diagnostic evidence rather than a remediation action; all data-changing remediation remains operator-controlled and the API has no write route.
