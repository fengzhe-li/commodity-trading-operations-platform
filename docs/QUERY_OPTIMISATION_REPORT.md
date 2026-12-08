# Query Optimisation Report

A repeatable script compares one selective trade lookup with and without `trading.trades_contract_idx` on real PostgreSQL. It records plan nodes, repeated timings, shared buffer activity, result equivalence and rollback restoration. Actual datasets of 50,002 / 100,002 / 1,000,002 trades were tested. At 1m, indexed lookup used Index Scan (median 0.003 ms); the no-index plan used Gather (12.347 ms median) and recorded 12,341 shared reads.

Cache state was not controlled. Timing differences are specific to the query and environment and are not a general speedup claim. Method and raw evidence: `backend/app/benchmark_query.py`, `docs/benchmarks/100k_and_1m_comparison.md`, and `docs/benchmarks/postgres16_arm64_{50k,100k,1m}.json`. Partitioning, broader join classes, cold-cache control and larger-scale benchmarks remain future work.
