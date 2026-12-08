# Progressive PostgreSQL index experiment

Actual tests ran on PostgreSQL 16.15 (ARM64/aarch64) in Docker with 7 repetitions in each condition. For each dataset, an indexed selective lookup and the same lookup after dropping its index inside a rolled-back transaction returned the same row. The index was confirmed restored. Cache state was not controlled; the runs report PostgreSQL shared buffer hits and reads and make no warm- or cold-cache claim.

| Trades | Indexed plan / median | No-index plan / median | Buffers, indexed vs no-index (hits / reads) |
|---:|---|---|---|
| 50,002 | Index Scan / 0.003 ms | Seq Scan / 0.886 ms | 3/0 vs 667/0 |
| 100,002 | Index Scan / 0.003 ms | Seq Scan / 1.790 ms | 3/0 vs 1,334/0 |
| 1,000,002 | Index Scan / 0.003 ms | Gather / 12.347 ms | 4/0 vs 993/12,341 |

The 1m experiment sampled PostgreSQL container memory near 382 MiB during loading, within its 4 GiB limit; CPU was approximately one core during the import. This is a narrow single-key lookup experiment, not a broad workload benchmark or general speedup claim. Exact plans and repeated timings are in the accompanying JSON files.
