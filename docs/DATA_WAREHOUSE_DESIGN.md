# Data Warehouse Design

## Implemented trade fact pipeline

`sql/schema/007_incremental_trade_warehouse.sql` adds `warehouse.load_trade_batch(batch_size)`. It is SQL-first: PostgreSQL selects source rows, resolves dimensions, upserts the fact, records batch-level manifests and source-target controls, and advances an ID watermark in the same transaction. A transaction-scoped advisory lock serializes cursor advancement. Batch size is bounded from 1 through 100,000. `backend/app/load_warehouse.py` only orchestrates bounded calls and emits their results.

The loader uses `trading.trades.id`, rather than `booked_at`, as its cursor. This captures late inserts whose business booking timestamp is old. It assumes source trade rows are append-only; corrections to already-watermarked records require a change feed or explicit replay that is not implemented. Trade value is rounded to cents per trade before aggregation, with no FX translation. Product name changes are tracked as Type 2 dimension versions effective at load date because source-effective dates are not present.

## Verified run

On PostgreSQL 16.15 ARM64, the pipeline progressed through 10k, 100k and 1m tiers and loaded all 1,000,002 source trades across 20 committed batches. Independent source queries matched fact row count, total quantity and per-trade cent-rounded value exactly. Re-summing the persisted `started_at`/`completed_at` durations gives 16.269868 seconds (16.270 seconds rounded to milliseconds); this replaces an earlier 16.292-second estimate that double-counted a stage estimate. During the 900k stage, a Docker stats sample at 700k visible fact rows reported PostgreSQL at 101.82% CPU and 173.4 MiB of its 4 GiB limit; after completion the sample was 1.64% and 157.8 MiB. These are point-in-time samples, not measured peaks. Full controls and limitations are in `docs/warehouse/postgres16_arm64_incremental_trade_etl.json`.

The warehouse still does not include complete fact tables for shipments, inventory, invoices, payments, postings, reconciliation and incidents; a persistent source change feed; late corrections to already-loaded facts; a complete SCD framework; broader data lineage; or independent reconciliation for every domain. The monthly materialized view remains separate from this loader.
