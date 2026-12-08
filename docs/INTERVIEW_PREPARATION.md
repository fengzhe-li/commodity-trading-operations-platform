# Interview Guide — Evidence-backed V1.0

Present this as a personal synthetic project, not commercial trading employment. PostgreSQL 16.15 ran on ARM64 Docker; 25 tests passed, 0 failed/skipped. All SQL diagnostics and incident scripts passed. One million generated synthetic trade rows were loaded and independently compared; the 50k clean-volume smoke also passed the full 25-test suite.

## Inventory aggregation fan-out
**Situation:** receipt and issue movements for one location/product multiplied each other in a raw join. **Task:** explain an overstated position. **Actions:** run the incorrect join; preaggregate each movement type; compare totals; preserve the test. **Result:** `test_inc_002_fanout_join_is_wrong_and_preaggregation_is_right` confirms naive totals exceed corrected values. **Evidence:** `sql/diagnostics/002_incident_library.sql`, `backend/tests/test_incident_verification.py`. Explanation: the join forms pairwise combinations before SUM; DISTINCT cannot undo multiplied arithmetic.

## Missing invoice and partial delivery
**Situation:** synthetic T-1002 is confirmed, has a 5,000 BBL shipment with 4,000 delivered, and no invoice. **Task:** find the gap without overstating shipped/delivered totals. **Actions:** use NOT EXISTS for the invoice; aggregate shipment and delivery quantities separately; inspect source records; cross-check fixed API detail. **Result:** INC-003/004/012 tests pass. **Evidence:** `sql/diagnostics/001_reconciliation.sql`, `sql/incidents/001_fault_fixtures.sql`, `backend/app/main.py`. Mention unit conversions and time tolerances must be explicit business rules.

## Partial settlement and historical FX
**Situation:** USD 782,500 invoice has USD 400,000 paid; available FX is dated after issue. **Task:** identify outstanding amount and avoid future-rate leakage. **Actions:** NUMERIC invoice arithmetic; aggregate payments per invoice; select latest rate on/before invoice date; separately inspect duplicate payment references in raw events. **Result:** INC-005/014/015 tests pass. **Evidence:** `finance.v_invoice_balances`, `sql/diagnostics/002_incident_library.sql`. NUMERIC avoids binary floating point; the demo does not assert a formal accounting standard.

## Duplicate booking
Two raw keys carry the T-1001 business reference. Preserve messages, group on the business identifier, enforce uniqueness for exact source/event retries, then investigate whether the repeated business record is a replay or amendment. `test_inc_001` and `test_inc_008` verify detection. Evidence: `raw.integration_events` and `sql/diagnostics/002_incident_library.sql`.

## Failed batch
A synthetic report job times out and leaves no fresh report row. Inspect job status/error and report freshness, preserve last good data, then retry only after source recovery. Test INC-007 confirms failure detection. Automated recovery is not implemented.

## Rollback and concurrency
A check failure occurs after an attempted status update; nested transaction rollback restores original status and leaves no movement. For a 10-unit position, two separate PostgreSQL connections attempt 7-unit reservations; `SELECT FOR UPDATE` serializes the work and only one succeeds. INC-009/010 pass. Evidence: `inventory.reserve_stock`, `backend/tests/test_incident_verification.py`. For cross-row predicates use SERIALIZABLE and retry the whole transaction on 40001.

## API/database agreement
A fixed parameterized detail query joins trade, contract, product and counterparty; an integration assertion compares API values to PostgreSQL. Playwright verifies live metrics and trade lookup. Evidence: `backend/app/main.py`, `backend/tests/test_api.py`, `frontend/e2e/dashboard.spec.ts`, `docs/screenshots/dashboard.png`. No arbitrary SQL route exists.

**Spoken summary:** “I built a synthetic physical-commodity support platform around PostgreSQL. SQL owns the diagnostics and reconciliation. I verified duplicate booking messages, delivery gaps, missing invoices, settlements, batch failure, rollback and a concurrent inventory race against real PostgreSQL. The 1,000,000-row data set and test results are reproducible, and I’m clear about the still-unfinished production controls.”

Key vocabulary: fan-out join (连接扇出), pre-aggregation (预聚合), idempotency key (幂等键), anti-join (反连接), row lock (行级锁), serialization failure (序列化失败), compensating entry (补偿分录), bitemporal (双时态), control total (控制总额).

## Late-recorded contract correction / point-in-time leakage
A contract correction may be effective in the past but only recorded later. The as-of function filters both the effective interval and the system-recorded interval. The report capture function runs under REPEATABLE READ, stores a deterministic payload and hash, enforces idempotent report references, and prevents later mutation. Tests show the older cutoff retains original terms while later knowledge sees the correction. Evidence: `temporal.contract_terms_as_of`, `audit.capture_contract_report`, `backend/tests/test_postgres_integration.py`, `docs/TEMPORAL_DATABASE_DESIGN.md`. Broader temporal report families remain follow-up work.
