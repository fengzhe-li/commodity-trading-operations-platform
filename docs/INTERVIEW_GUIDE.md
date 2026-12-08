# Interview Guide — Evidence-backed V1.1.0

Present this as a personal synthetic project, not commercial trading employment. PostgreSQL 16.15 ran on ARM64 Docker. Stable v1.1.0 passed 28 backend tests and CI's frontend unit/build/Playwright checks; post-release `main` passes 29 backend tests with the new payment/bank reconciliation test. Fifteen core operational incidents have PostgreSQL-backed checks. The database contains 1,000,002 synthetic trades. The incremental warehouse loaded them in 20 atomic batches; stored transaction durations sum to 16.269868 seconds, and independent source/fact row, quantity and cent-rounded value controls match exactly. See `docs/warehouse/postgres16_arm64_incremental_trade_etl.json` for assumptions and resource samples.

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

**Spoken summary:** “I built a synthetic physical-commodity support platform around PostgreSQL. SQL owns the diagnostics, reconciliation and incremental warehouse transformation. I verified 15 core operational incidents, temporal cutoffs and immutable historical report capture, ledger posting/reversal, transaction rollback and a concurrent inventory race against real PostgreSQL. I loaded 1,000,002 trades through a 20-batch incremental pipeline and independently reconciled its row, quantity and value controls. I’m also clear about the append-only source assumption and the production controls that remain unfinished.”

For transaction isolation, I reproduced write skew with two independent connections: each saw two active rows and updated a different row, so both committed under REPEATABLE READ and violated the aggregate invariant. Repeating the same synchronized schedule under SERIALIZABLE caused one transaction to abort with SQLSTATE 40001, leaving one active row. This is evidence for that specific schedule; application retry/backoff still needs implementation.

For deadlocks, I synchronized two sessions that locked the same pair of rows in opposite order. PostgreSQL consistently selected a victim with SQLSTATE 40P01 while the other transaction completed. The application does not yet implement safe bounded retries; the whole transaction should only be retried when its operations are idempotent.

Key vocabulary: fan-out join (连接扇出), pre-aggregation (预聚合), idempotency key (幂等键), anti-join (反连接), row lock (行级锁), serialization failure (序列化失败), compensating entry (补偿分录), bitemporal (双时态), control total (控制总额).

## Late-recorded contract correction / point-in-time leakage
A contract correction may be effective in the past but only recorded later. The as-of function filters both the effective interval and the system-recorded interval. The report capture function runs under REPEATABLE READ, stores a deterministic payload and hash, enforces idempotent report references, and prevents later mutation. A separate market-price selector uses quote time plus recorded time so a late vendor quote does not leak into an earlier cutoff. Tests show old cutoffs retain the original value while later knowledge sees the correction. Evidence: `temporal.contract_terms_as_of`, `temporal.market_price_as_of`, `audit.capture_contract_report`, `backend/tests/test_postgres_integration.py`, `docs/TEMPORAL_DATABASE_DESIGN.md`. Broader temporal report families remain follow-up work.

## Interview explanations

### SQL troubleshooting

“I establish the exact scope and database snapshot first. I compare source keys and row counts, then check joins for fan-out, NULL handling, filters, timezone boundaries and numeric precision. I use anti-joins for missing records and aggregate one-to-many inputs before joining. I preserve the failing query and fixture, inspect `EXPLAIN (ANALYZE, BUFFERS)` only on a safe read or rollback, and verify the corrected output against an independent source calculation. For production support I would capture the query, bind values, duration, SQLSTATE and affected business references before making a change.”

### Financial rounding discrepancy

“The warehouse control initially disagreed because the source summed full-precision `quantity × unit_price`, while the fact stored trade values to two decimal places. Those calculations differ when individual trade values have fractions of a cent. I made the rounding policy explicit: round each trade to cents first, then sum the rounded trade values. The independent source and target totals then matched at 429,053,785,170.05. I would confirm whether the business rounds per line, invoice or settlement before fixing that rule; this demo performs no FX translation and does not claim accounting-standard compliance.”

### Incremental ETL

“The loader advances on the monotonic trade ID, not the business booking timestamp, so a late-arriving trade with an old `booked_at` is still picked up. PostgreSQL selects a bounded batch, records its manifest, upserts facts, checks source-to-target counts and totals, and advances the cursor in one transaction. An advisory transaction lock serializes cursor advancement. We replayed a batch and verified fact keys were not duplicated. The source contract is append-only; updates to already-watermarked records need a change feed or explicit replay, which is still open.”

### Transaction safety

“For inventory, two independent connections attempted to reserve seven units from a ten-unit position; the row lock let only one reservation succeed. The other transaction re-read the position after waiting and could not oversubscribe it. The ledger similarly rejects an unbalanced draft before posting and corrects a posted entry with a compensating reversal. For any multi-step workflow I keep the decision and writes in one transaction, validate the invariant after locking, and verify rollback leaves no partial state.”

### Invoice, payment and bank reconciliation

“The post-release reconciliation is intentionally conservative. An exact single-payment reference, amount and currency can be confirmed. Separate partial payments against one invoice can each match a bank line. If several payments share one transfer reference, I show the grouped amount as a candidate for allocation review, even when totals tie, rather than auto-confirming an ambiguous group. Currency conflicts are never added together. The control total counts evidence rows rather than money. The regression proves the run requires REPEATABLE READ and repeated run references do not add duplicate evidence. Fuzzy timing/amount rules and approved group allocation remain open.”

### Business stakeholder communication

“I explain the business impact and evidence separately: which trades or invoices are affected, the quantity/currency/time window, what is confirmed, what remains ambiguous, and whether settlement or reporting should pause. I do not silently choose between competing matches or rounding policies. I propose a reversible next step, ask the business owner to confirm the rule or tolerance, then report the before/after control totals and regression result in plain language. I keep technical detail available for the data owner without making the business stakeholder infer the operational decision.”
