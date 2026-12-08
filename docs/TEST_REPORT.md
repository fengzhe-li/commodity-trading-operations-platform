# Test Report

## PostgreSQL 16.15 on linux/arm64

The main Compose database ran the project suite against PostgreSQL with the 1,000,000-row generated tier loaded (1,000,002 total trades including two base trades): **25 passed, 0 failed, 0 skipped**. The suite includes 15 live PostgreSQL incident verification scenarios, schema/constraint, ledger posting/reversal/idempotency checks, generator checks, API/database checks, concurrency and independent dataset checks. A separate fresh-volume Compose smoke project was initialized from an empty database using the documented environment variables, loaded the 50,000-row linked dataset and fixtures, and passed the same **25 tests (25 passed, 0 failed, 0 skipped)**. All schema scripts and diagnostic, BI, operations, performance, incident and transaction SQL scripts were executed with stop-on-error enabled.

Frontend: Vitest **2 passed**; TypeScript/Vite production build succeeded. Playwright dashboard E2E **1 passed** against the PostgreSQL-backed API; the screenshot is `docs/screenshots/dashboard.png`. npm audit reported **0 vulnerabilities** after dependency remediation. One Starlette TestClient deprecation warning was emitted; no test failed.

Commands (run with real database URLs):

```sh
DATABASE_URL="$DATABASE_URL" TEST_DATABASE_URL="$TEST_DATABASE_URL" pytest backend/tests -q
cd frontend && npm test && npm run build
cd frontend && DATABASE_URL="$DATABASE_URL" npm run test:e2e
```

The first GitHub Actions attempt failed during service-container initialization because the runner parsed option dashes in the health-check command as Docker flags; the health check now uses plain `pg_isready`. The host system Python 3.14 did not have backend packages installed during one attempt; the authoritative suite was run successfully inside the project’s Python 3.12 container. The clean-volume smoke initially exposed a URL-scheme mismatch in the direct Psycopg loader; the loader now normalizes the SQLAlchemy URL and the fresh-volume run passed. The CI workflow runs PostgreSQL integration checks, frontend unit/build checks, and Playwright E2E using a PostgreSQL service.

## Post-release Phase 2 temporal extension (main branch)

After the immutable V1.0.0 tag, `sql/schema/005_temporal_asof_api.sql` added a parameterized bitemporal contract lookup. Applied to the live 1m PostgreSQL database; the regression inserts original and late-recorded corrected terms for one effective interval, proves an earlier knowledge cutoff cannot see the correction, proves a later cutoff can, and confirms overlapping bitemporal ranges are rejected. The expanded suite passed **26 tests, 0 failed, 0 skipped** on two consecutive runs, confirming the temporal fixture is safely repeatable. A repeat initially exposed that a static contract fixture collided with committed rows; the regression now creates a unique contract each run. The tagged V1.0.0 baseline remains unchanged at 25 tests.
