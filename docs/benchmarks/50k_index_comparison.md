# 50,002-row index experiment

- **Environment:** PostgreSQL 16.15, `linux/arm64` (aarch64 Alpine), Docker Engine 29.5.2; PostgreSQL container limit 4 GiB/4 CPUs. Synthetic data only.
- **Query:** `SELECT trade_ref FROM trading.trades WHERE contract_id = 4`, where contract 4 identifies one generated trade.
- **Method:** `ANALYZE trading.trades`, seven repeated `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` runs with the index; drop the index inside an uncommitted transaction for seven runs and roll back. Compare results and confirm Index Scan restored.
- **Indexed:** Index Scan, 1 row; median executor time **0.003 ms** (runs 0.002–0.003 ms), 3 shared-hit blocks, 0 reads.
- **Without index:** Seq Scan, 1 row; median executor time **0.886 ms** (runs 0.871–0.908 ms), 667 shared-hit blocks, 0 reads.
- **Equivalence:** same one-row result in both conditions. One selective lookup is not a robust general speedup claim; these very short values are sensitive to planner/runtime overhead and cache state.
- **Observed container usage:** about 194.6 MiB PostgreSQL memory; CPU ~0.06% immediately before and ~0.02% immediately after. These are point-in-time `docker stats` readings, not experiment-wide utilization.

Raw JSON: `docs/benchmarks/postgres16_arm64_50k.json`. The 100k and 1m runs are documented in `100k_and_1m_comparison.md`; expand to representative workload shapes before drawing broader conclusions.
