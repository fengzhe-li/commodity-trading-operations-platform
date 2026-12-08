# Architecture

```mermaid
flowchart LR
  Ext[External integrations] --> Raw[raw.integration_events]
  Raw --> SQL[PostgreSQL SQL workflows]
  Ref[reference data] --> Trading[trading contracts and trades]
  Trading --> Logistics[logistics shipments and deliveries]
  Logistics --> Inventory[inventory movements and reservations]
  Trading --> Finance[finance invoices, payments, FX]
  Finance --> Ledger[ledger postings]
  SQL --> Recon[reconciliation evidence]
  SQL --> Warehouse[warehouse facts and dimensions]
  SQL --> Reporting[reporting views]
  Support[support incidents and jobs] --> SQL
  Reporting --> API[FastAPI fixed read-only endpoints]
  Support --> API
  API --> UI[React / TypeScript console]
  Audit[audit log and report snapshots] --- SQL
```

PostgreSQL owns constraints, aggregation, reconciliation and accounting checks. Python generates deterministic synthetic data, applies/coordinates scripts, serves parameterless fixed read queries and independently computes expectations. React is a thin view over live APIs. Raw event evidence is separated from authoritative reference/trading/logistics/finance records; reporting tables are derived; incident evidence is separate from transactional records.

Version target is PostgreSQL 16. Source bootstrap DDL is in `sql/schema/`. An Alembic migration history and downgrade strategy are not yet implemented. `public` compatibility views expose operational tables for initial API/diagnostic compatibility.
