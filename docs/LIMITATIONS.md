# Limitations and Unfinished Work

- PostgreSQL 16.15 ARM64 DDL and supplied SQL modules execute successfully. Remaining untested areas include broader edge-case data and operational recovery.
- Baseline contracts/transactional workflows do not implement full cancellation, allocation, inventory transfer, invoice adjustment authorization or business calendar rules.
- Ledger balances have actual posting/immutability tests for balanced and unbalanced drafts; reversal, multi-currency balancing, rounding edge cases and accounting controls need dedicated tests/review.
- Matching schema exists but there is no complete matching engine, tolerances, bank-statement linker or run orchestrator.
- Bitemporal data shape exists; parameterized historical report procedure and no-future-leak tests do not.
- Warehouse schemas and reporting SQL exist; incremental ETL, SCD loaders, facts for all requested domains and source-target control totals do not.
- Only read-only API routes exist. AuthN/Z, RLS, approved remediation API, dry-run preview execution, audit chain integrity and data masking remain unimplemented.
- The incident catalogue names 30 distinct problems. INC-001–015 each have a PostgreSQL assertion; INC-016–030 are design/roadmap entries. Reproducible remediation, before/after proofs and escalation decisions are incomplete.
- Two-session inventory reservation and 50k/100k/1m selective lookup benchmarks ran. Other isolation anomaly schedules, SQL Server execution, backup/restore drill and PITR were not performed.
- Schema is applied as ordered bootstrap SQL on an empty volume; an Alembic migration history, upgrade path and downgrade strategy are not implemented.
- React UI displays database-backed overview, incident list and trade detail; no investigation timeline, remediation preview or audit browser exists. One Playwright E2E test is passing.
- Synthetic business assumptions are deliberately simplified. No real commercial data, ETRM integrations, regulatory/accounting certification or external stakeholder participation.
