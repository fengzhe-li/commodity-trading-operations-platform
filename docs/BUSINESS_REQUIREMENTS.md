# Business Requirements

## Context and assumptions

Synthetic oil products and counterparties model a simplified physical trader: book purchase/sale contracts, confirm a trade, allocate shipments, record partial deliveries and inventory movements, invoice, receive partial settlement, and reconcile. Quantities are contract unit values; unit conversions are not automated. Invoice amount is `quantity × unit_price + adjustment`. FX is indicative synthetic reference data. This does not claim ETRM/accounting compliance.

## Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Maintain counterparties, products, locations and contracts | schema constraints; `sql/seed/seed.sql` |
| FR-02 | Book trades idempotently by source and source key | unique constraint; duplicate diagnostic |
| FR-03 | Track amendments and status history | tables and transition function; SQL executed; selected behavior tested |
| FR-04 | Track planned shipments and partial accepted deliveries | logistics schema and reconciliation SQL |
| FR-05 | Track inventory movement and lock-based reservation | schema/function; two-connection reservation test passed |
| FR-06 | Reconcile invoices, payments and FX | balance view and diagnostic queries |
| FR-07 | Keep immutable posted journal data and compensating correction path | ledger functions; ledger invariant test passed |
| FR-08 | Preserve incident investigation and remediation approval fields | support tables; approval service not implemented |
| FR-09 | Expose fixed read-only support queries | FastAPI overview/incidents/missing-invoice routes |
| FR-10 | Render live operational metrics and incident table | React fetches API; 2 Vitest tests, build, and 1 Playwright E2E passed |

## Non-functional requirements and acceptance criteria

Money uses exact numeric types; schema integrity uses keys/checks; synthetic generation is seeded and hash-manifested; API exposes no arbitrary SQL; support access defaults read-only; SQL business logic is independently inspectable. Acceptance requires PostgreSQL 16 DDL loading, DB constraint/reconciliation tests, deterministic regeneration and frontend build. PostgreSQL 16.15 acceptance checks, deterministic dataset comparison, and frontend build/E2E have run; see `TEST_REPORT.md`. Broader migration history, security roles, and production controls remain incomplete.
