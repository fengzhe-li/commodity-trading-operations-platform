# Reconciliation Engine

## Implemented scope

`reconciliation.run_core_checks(run_ref, through_trade_id)` captures a repeatable-read snapshot and persists unresolved row-level exceptions for:

- Confirmed/in-transit/delivered trades without an invoice.
- Shipments whose accepted delivery quantity is below plan.
- Accepted deliveries whose quantity differs from linked inventory receipt movements.
- Duplicate booking events sharing a trade business reference.

Run it inside `BEGIN ISOLATION LEVEL REPEATABLE READ`. The function records source row counts and a max-ID watermark in the input manifest, writes an exception-row count to `control_total`, and completes the run atomically. A completed `run_ref` is idempotent for the same scope; reusing it with a different scope raises an error. Exceptions remain `UNRESOLVED` and carry source evidence; the engine never auto-resolves ambiguous records. The PostgreSQL integration test verifies the missing-invoice exception for T-1002, the run control total, snapshot metadata and duplicate-call idempotence. A full run against 1,000,002 trades completed in 8.505 seconds and persisted 725,624 exception rows: 58,824 missing invoices, 666,797 short shipments, 2 delivery/inventory mismatches, and 1 duplicate booking event. Exact source counts and resource samples are in `docs/reconciliation/postgres16_arm64_1m.json`. During execution PostgreSQL sampled at 184.9 MiB of a 4 GiB limit and 101% CPU; readings are point samples, not continuous telemetry.

## Limits and next work

The full matching engine remains incomplete. Invoice-payment and bank-statement matching, one-to-many/split settlement, currency/quantity tolerances, candidate scoring, timing-difference policies, approval workflow, rerun/version semantics, and comprehensive source-to-target control totals are not implemented. `control_total` currently means count of persisted exception rows, not a financial balance. No financial discrepancies are summed across currencies, which avoids mixing unlike units.

## Exact-reference payment/bank extension

`reconciliation.run_payment_bank_checks(run_ref)` is a separate repeatable-read run added after v1.1.0. It records input counts for invoices, payments and bank-statement lines, then writes:

- Confirmed payment/bank matches when the unique external reference, amount and currency agree.
- Candidate rows when the reference links records but amount or currency differs.
- Candidate payment/invoice rows for currency conflicts; conflicting currencies are excluded from invoice overpayment arithmetic.
- Unresolved same-currency invoice overpayments, payments without a bank line and bank lines without a payment.

The run's `control_total` is the number of evidence rows, including confirmed/candidate/unresolved categories; it is not a money total. It is idempotent by `run_ref` and rejects execution outside REPEATABLE READ. A PostgreSQL integration test covers one exact match, an amount discrepancy, a cross-currency payment, an overpayment, unmatched records, repeat execution and the isolation requirement.

This extension matches one payment to one bank line only through a unique exact reference. It does not implement fuzzy candidates, ambiguous amount/time matching, one-to-many or many-to-one settlement allocation, tolerances, partial-payment approval or source-to-ledger completeness. The existing four-category operational run remains separate; a unified cross-process run is open.
