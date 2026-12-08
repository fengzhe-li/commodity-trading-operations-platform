# Database Schema Summary

| Schema | Main objects | Purpose |
|---|---|---|
| reference | counterparties, products, storage_locations | Controlled business reference keys |
| trading | contracts, trades, amendments, status history | Trade lifecycle and lineage |
| logistics | shipments, deliveries | Planned and actual physical movement |
| inventory | movements, balances, reservations | Position evidence and locked reservation workflow |
| finance | invoices, payments, FX, bank lines, invoice balances | Billing/settlement data |
| ledger | accounts, journal entries, postings | Balanced append-oriented accounting demonstration |
| reconciliation | runs, matches | Run manifest and row-level match evidence |
| raw | integration events, outbox | Raw event/idempotency evidence |
| temporal | contract versions, market prices | Effective time and system recorded time |
| risk | position snapshots | Simplified valuation positions |
| warehouse | time/product dimensions, trade fact, watermarks | BI star-schema foundation |
| reporting | trade monthly materialized view, settlement summary | BI consumption |
| support | jobs, incidents, investigations, remediation | Operational workflow evidence |
| audit | audit logs, report snapshots | Accountability and reproducibility metadata |

The ERD in `ARCHITECTURE.md` shows principal relationships. All quantities have explicit units in contract records and use `NUMERIC`; currency is ISO-like `CHAR(3)`. Full constraints and current gaps are mapped in `docs/SQL_FEATURE_MATRIX.md`.

## Core relationship diagram

```mermaid
erDiagram
  COUNTERPARTY ||--o{ CONTRACT : signs
  PRODUCT ||--o{ CONTRACT : defines
  CONTRACT ||--o{ TRADE : books
  TRADE ||--o{ SHIPMENT : allocates
  SHIPMENT ||--o{ DELIVERY : receives
  DELIVERY ||--o{ INVENTORY_MOVEMENT : records
  TRADE ||--o{ INVOICE : bills
  INVOICE ||--o{ PAYMENT : settles
  JOURNAL_ENTRY ||--|{ JOURNAL_POSTING : contains
  ACCOUNT ||--o{ JOURNAL_POSTING : posts_to
  SUPPORT_INCIDENT ||--o{ INCIDENT_INVESTIGATION : records
```
