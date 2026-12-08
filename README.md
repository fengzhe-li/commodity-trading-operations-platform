# Commodity Trading Operations & SQL Support Platform

A SQL-first, synthetic engineering platform for physical commodity lifecycle support. PostgreSQL 16 is the transactional source of truth. The project includes normalized operational schemas, integrity controls, reconciliation and incident diagnostics, deterministic data generation, a read-only FastAPI service, and a React operations console. It is a learning/demo system, not an ETRM, accounting product, or validated risk model.

## Verified results — v1.1.0

- **15 domain schemas** (plus PostgreSQL's `public` compatibility schema) support trading, logistics, inventory, finance, ledger, temporal, reconciliation and reporting.
- **15 core operational incidents** have PostgreSQL-backed regression checks.
- **1,000,002 synthetic trades** were loaded and reconciled.
- The incremental warehouse ETL completed **20 atomic batches**. Recorded database transaction durations sum to **16.269868 seconds** (**16.270 seconds rounded to milliseconds**). This corrects an earlier 16.292-second estimate after re-summing the persisted batch manifests.
- Independent source and fact controls matched exactly: **1,000,002 rows**, quantity **5,050,818,414.153**, and per-trade cent-rounded value **429,053,785,170.05**.
- **28 backend tests passed** against PostgreSQL 16.15. CI also passed frontend unit tests, production build and Playwright E2E.

Evidence and limitations: [test report](docs/TEST_REPORT.md), [warehouse run record](docs/warehouse/postgres16_arm64_incremental_trade_etl.json), [evidence register](docs/EVIDENCE_REGISTER.md). SQL Server execution remains unverified on this ARM64 host.

## Post-release main branch

After v1.1.0, `main` adds invoice/payment/bank reconciliation under REPEATABLE READ. It confirms exact single-payment matches, links partial payments individually, and keeps combined transfer groups as candidates for allocation review. Schemas 010–011 add immutable contract report snapshots and market price known-at selection. Two-session tests reproduce write skew and deadlock, verify SERIALIZABLE rejects one transaction with 40001, and capture a 40P01 deadlock victim. The local PostgreSQL suite passes **34 tests**; CI run `47975725044` on `1048152` clean-bootstrapped schemas 001–011 and passed all 33 tests, frontend unit/build and Playwright E2E checks. The deadlock test is in the next CI run. See [reconciliation design](docs/RECONCILIATION_ENGINE.md), [temporal reporting design](docs/TEMPORAL_DATABASE_DESIGN.md) and [concurrency results](docs/CONCURRENCY_EXPERIMENTS.md).

![Live PostgreSQL-backed operations dashboard](docs/screenshots/dashboard.png)

## Architecture

```mermaid
flowchart LR
  CSV[Seeded synthetic fixtures] --> STG[PostgreSQL staging]
  STG --> OPS[Trading · Logistics · Inventory · Finance]
  OPS --> LED[Ledger · Reconciliation · Temporal · Warehouse]
  OPS --> SQL[Diagnostics · BI · Monitoring]
  OPS --> API[FastAPI read-only API]
  SQL --> API
  API --> UI[React operations console]
```

Database schemas, relations, and integrity boundaries are described in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) and [ARCHITECTURE.md](ARCHITECTURE.md). SQL modules live under `sql/`; migrations are ordered bootstrap scripts, not Alembic revisions.

## Quick start

Prerequisites: Docker Desktop, Python 3.12+, Node 22+.

```sh
cp .env.example .env
# Edit .env and choose a URL-safe local password for POSTGRES_PASSWORD and DATABASE_URL.
docker compose up --build -d
# Schema scripts initialize an empty volume. Load deterministic base fixtures:
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U ops -d commodities < sql/seed/seed.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U ops -d commodities < sql/incidents/001_fault_fixtures.sql
```

The API is at `http://localhost:8000`; the dashboard is at `http://localhost:5173` after `cd frontend && npm ci && npm run dev`. The health endpoint checks the live database. The UI reads database-backed overview counts, incident records, and trade details.

SQL schema scripts run automatically only on a new empty `pgdata` volume. Avoid `docker compose down -v` unless you intentionally want to erase this project's local database.

### Generate and load data

```sh
python backend/app/generate_data.py --size large --seed 20261207 --out data
# The Compose API container has the repository mounted read-only; use a one-off process with a writable mount or run the loader locally.
docker compose exec -T api python /workspace/backend/app/load_generated_data.py /workspace/data/large-trades.csv
```

Generator tiers are 20, 2,000, 10,000, 50,000, 100,000, and 1,000,000 rows. Large CSVs are reproducible and ignored by Git; manifests and expected-result files record hashes and deterministic outputs. The loader creates linked synthetic contracts, trades, shipments, deliveries, inventory movements, and invoices.

## SQL examples

- Missing invoice exceptions use a `NOT EXISTS` anti-join: `sql/diagnostics/001_reconciliation.sql`.
- Duplicate source events and operational control totals are in `sql/diagnostics/002_incident_library.sql`.
- BI queries include CTEs, joins, conditional aggregates, and window calculations: `sql/bi/001_business_intelligence.sql`.
- Transaction safety and ledger checks: `sql/incidents/002_transaction_safety.sql`.
- Bitemporal contract lookup: `SELECT * FROM temporal.contract_terms_as_of(contract_id, business_time, known_at_time)` in `sql/schema/005_temporal_asof_api.sql`.
- Repeatable operational reconciliation run: `BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT reconciliation.run_core_checks('run-ref', NULL); COMMIT;` in `sql/schema/006_operational_reconciliation_run.sql`.
- Invoice/payment/bank controls: `BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT reconciliation.run_payment_bank_checks('run-ref'); COMMIT;` in schemas 008–009. Exact single-payment pairs can be confirmed; combined transfer groups remain candidates for review.
- Incremental trade warehouse load: `docker compose exec api python /workspace/backend/app/load_warehouse.py --batch-size 10000 --max-rows 100000` using `warehouse.load_trade_batch` in `sql/schema/007_incremental_trade_warehouse.sql`.
- Query plan and buffer inspection: `sql/performance/001_plans.sql`.

For incident symptoms, investigation, recommendations, and verification status, see [docs/INCIDENT_RUNBOOK.md](docs/INCIDENT_RUNBOOK.md). For exact executed evidence and current limitations, see [docs/EVIDENCE_REGISTER.md](docs/EVIDENCE_REGISTER.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

The SQL Server dialect and Apple Silicon runtime assessment are in [docs/SQL_SERVER_COMPATIBILITY.md](docs/SQL_SERVER_COMPATIBILITY.md). SQL Server execution remains unverified.

## Tests

Backend integration tests require a real PostgreSQL database and `TEST_DATABASE_URL`; they do not use SQLite or database mocks. With Compose running, use `docker compose exec -T api sh -lc 'cd /workspace/backend && TEST_DATABASE_URL="$DATABASE_URL" pytest -q -p no:cacheprovider'`. UI checks: `cd frontend && npm test && npm run build`. Browser E2E: install Playwright Chromium with `npx playwright install chromium`, set `DATABASE_URL` for the local PostgreSQL instance, then run `npm run test:e2e`.

See [docs/TEST_REPORT.md](docs/TEST_REPORT.md), [docs/benchmarks/](docs/benchmarks/), [the restore drill evidence](docs/backup_recovery/postgres16_arm64_50k_drill.json), and [docs/CV_EVIDENCE.md](docs/CV_EVIDENCE.md). All sample data is synthetic. Performance observations are workload-specific and do not establish general speedups.
