# Limitations and Unfinished Work

- PostgreSQL 16.15 ARM64 DDL and supplied SQL modules execute successfully. Remaining untested areas include broader edge-case data and operational recovery.
- Baseline contracts/transactional workflows do not implement full cancellation, allocation, inventory transfer, invoice adjustment authorization or business calendar rules.
- Ledger tests cover unbalanced rejection, balanced posting, immutable posted entries and a compensating reversal. Multi-currency balancing, rounding boundaries and accounting controls need dedicated tests/review.
- A repeatable core exception run persists missing invoices, shipment shortfalls, delivery/inventory mismatches and duplicate booking events. Settlement matching, tolerances, bank-statement linker and end-to-end matching orchestration remain incomplete.
- A bitemporal as-of contract function and regression proving a later-recorded correction cannot leak into an earlier knowledge cutoff are tested. Full historical report snapshot capture and broader temporal joins remain unimplemented.
- An atomic, ID-watermarked trade fact loader and load-date product Type 2 versioning passed 1,000,002-row source-target controls. It assumes append-only trade sources; replay/change-feed correction, full-domain facts, complete SCD management and broad lineage remain open.
- Only read-only API routes exist. AuthN/Z, RLS, approved remediation API, dry-run preview execution, audit chain integrity and data masking remain unimplemented.
- The incident catalogue names 30 distinct problems. INC-001–016 and INC-020 have PostgreSQL assertions; INC-017–019 and INC-021–030 are design/roadmap entries. Reproducible remediation, before/after proofs and escalation decisions are incomplete.
- Two-session inventory reservation and 50k/100k/1m selective lookup benchmarks ran. A 50k custom-format logical backup/restore drill passed. Other isolation anomaly schedules, SQL Server execution, larger-scale recovery, WAL/PITR and migration rollback were not performed.
- Schema is applied as ordered bootstrap SQL on an empty volume; an Alembic migration history, upgrade path and downgrade strategy are not implemented.
- React UI displays database-backed overview, incident list and trade detail; no investigation timeline, remediation preview or audit browser exists. One Playwright E2E test is passing.
- Synthetic business assumptions are deliberately simplified. No real commercial data, ETRM integrations, regulatory/accounting certification or external stakeholder participation.
