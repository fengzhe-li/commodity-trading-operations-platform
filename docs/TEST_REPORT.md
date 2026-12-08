# Test Report

## PostgreSQL 16.15 on linux/arm64

The immutable V1.0.0 release passed **25 backend tests (0 failed, 0 skipped)** at both the 1,000,000-row main dataset and the fresh 50,000-row Compose smoke. Stable v1.1.0 CI passed **28 tests**. Post-release main adds invoice/payment/bank reconciliation, temporal capabilities, write skew and deadlock schedules; the current local suite passes **34 tests** on PostgreSQL 16.15. CI run `47975725044` on commit `104815272598579e3011b07f68652de25aa119b4` clean-bootstrapped schemas 001–011 and passed 33 backend tests, frontend unit tests/build and Playwright E2E. The deadlock regression has passed locally three consecutive times and is included in the next CI run. Tests cover the 15 release incident scenarios, schema/constraint and ledger posting/reversal/idempotency checks, generator checks, API/database parity, reservation/write-skew/deadlock concurrency, independent dataset comparisons, as-of correctness for contracts and market prices, immutable temporal report replay/hash, operational reconciliation idempotence, atomic warehouse cursor advancement/replay, grouped settlement candidates and permission denial.

Frontend: Vitest **2 passed**; TypeScript/Vite production build succeeded. Playwright dashboard E2E **1 passed** against the PostgreSQL-backed API; the screenshot is `docs/screenshots/dashboard.png`. npm audit reported **0 vulnerabilities** after dependency remediation. One Starlette TestClient deprecation warning was emitted; no test failed.

Commands (run with real database URLs):

```sh
DATABASE_URL="$DATABASE_URL" TEST_DATABASE_URL="$TEST_DATABASE_URL" pytest backend/tests -q
cd frontend && npm test && npm run build
cd frontend && DATABASE_URL="$DATABASE_URL" npm run test:e2e
```

The first GitHub Actions attempt failed during service-container initialization because the runner parsed option dashes in the health-check command as Docker flags; the health check now uses plain `pg_isready`. The host system Python 3.14 did not have backend packages installed during one attempt; the authoritative suite was run successfully inside the project’s Python 3.12 container. The clean-volume smoke initially exposed a URL-scheme mismatch in the direct Psycopg loader; the loader now normalizes the SQLAlchemy URL and the fresh-volume run passed. The CI workflow runs PostgreSQL integration checks, frontend unit/build checks, and Playwright E2E using a PostgreSQL service.

## Post-release Phase 2 temporal extension (main branch)

After the immutable V1.0.0 tag, `sql/schema/005_temporal_asof_api.sql` added a parameterized bitemporal contract lookup. Applied to the live 1m PostgreSQL database; the regression inserts original and late-recorded corrected terms for one effective interval, proves an earlier knowledge cutoff cannot see the correction, proves a later cutoff can, and confirms overlapping bitemporal ranges are rejected. The expanded suite passed **27 tests, 0 failed, 0 skipped** on two consecutive runs, confirming the temporal fixture is safely repeatable. A repeat initially exposed that a static contract fixture collided with committed rows; the regression now creates a unique contract each run. The tagged V1.0.0 baseline remains unchanged at 25 tests.

The post-release suite also verifies `reconciliation.run_core_checks` under REPEATABLE READ: T-1002 is captured as an unresolved missing-invoice row, the manifest records the bounded scope, exception count matches `control_total`, and a repeated run reference returns the same completed run without duplicating matches. This integration check uses a seed-only trade-ID bound to keep the 1m main database test lightweight.

The support-role regression runs under the live `support_readonly` PostgreSQL role. It verifies a SELECT succeeds, an UPDATE is rejected with insufficient privilege, and catalog checks confirm the role has no finance write privileges or ledger schema usage. It does not verify login provisioning, API identity separation, authentication or row-level security.

Schema 010 adds immutable contract report capture under REPEATABLE READ. Its live regression records a report before and after a late-recorded correction, verifies the earlier known-at cutoff retains original terms, checks later knowledge returns corrected terms, confirms an idempotent replay returns the same run and hash, rejects changed parameters for a reused reference, and denies deletion. This is contract-report coverage only; additional temporal sources and reports remain open.

A separate full operational reconciliation run on the main PostgreSQL database processed 1,000,002 trades under REPEATABLE READ and completed in 8.505 seconds with 725,624 unresolved exception rows and a matching control count. The result breakdown, input counts, and sampled container resources are recorded in `docs/reconciliation/postgres16_arm64_1m.json`.

## Post-release backup / restore drill

An isolated 50,002-trade PostgreSQL 16.15 database was backed up with custom-format `pg_dump`, restored into a separate database, and checked using trade, delivery and invoice counts, total contract quantity, and an ordered trade-reference/status MD5. Every control matched. The 5,979,424-byte dump SHA-256 is recorded with source/restored sizes and a post-restore resource sample in `docs/backup_recovery/postgres16_arm64_50k_drill.json`. The dump and restored drill database remain in the dedicated smoke Compose project. This does not verify WAL-based PITR or durable off-host backup retention.

## Post-release incremental warehouse ETL

`warehouse.load_trade_batch` and its Python batch orchestrator were applied to the live PostgreSQL database. The loader progressed from 10k to 100k and then 1m-scale batches and loaded all 1,000,002 trades. Source and target counts, quantities and values rounded per trade to cents matched exactly. Twenty committed batches have a persisted duration sum of **16.269868 seconds** (16.270 seconds rounded to milliseconds); a review corrected the earlier 16.292-second estimate, which double-counted a stage estimate. The first live control caught a sub-cent aggregation mismatch; value rounding was moved to the per-trade source projection and the 1m run then reconciled. The regression verifies transactional cursor advancement, a replay without duplicate fact keys, a late historical `booked_at` arriving with a higher ID, and fact selection of the new Type 2 current product row. The full backend suite passed **28 tests** after these assertions. Point-in-time CPU/memory samples and exact controls are in `docs/warehouse/postgres16_arm64_incremental_trade_etl.json`; they are not continuous peak metrics.

## Post-v1.1.0 invoice/payment/bank reconciliation extension

Schemas 008–009 add `reconciliation.run_payment_bank_checks`, a separate REPEATABLE READ snapshot. The live PostgreSQL integration test verifies exact single-payment reference+amount+currency confirmation, individual partial payments to one invoice, combined payments sharing a bank reference held as a candidate for allocation review, mixed-currency groups excluded from sum arithmetic, reference-linked amount discrepancy, payment/invoice currency mismatch, currency-safe overpayment detection, missing payment/bank rows, rejection under weaker isolation and idempotent completed run reuse. The fixture rolls back after the test. `control_total` counts evidence rows, including confirmed/candidate/unresolved records; it is not a monetary total. The full backend suite passes **29 tests**. Fuzzy amount/date matching, tolerances, approved allocation and unified operational/financial runs remain open.
