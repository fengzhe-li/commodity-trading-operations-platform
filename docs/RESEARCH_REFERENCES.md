# External Engineering References

Consulted 2026-12-08. These are design references; no external implementation code was copied. License notes refer to the inspected public branch and must be rechecked before any future code reuse.

- [PostgreSQL 16 MVCC](https://www.postgresql.org/docs/16/mvcc-intro.html) and [transaction isolation](https://www.postgresql.org/docs/16/transaction-iso.html): MVCC snapshots and serializable transactions inform the separate-session race test and retry guidance.
- [PostgreSQL 16 EXPLAIN](https://www.postgresql.org/docs/16/sql-explain.html): EXPLAIN ANALYZE executes the statement; use SELECT or rollback for mutating experiments.
- [PostgreSQL 16 range types](https://www.postgresql.org/docs/16/rangetypes.html) and [constraints](https://www.postgresql.org/docs/16/ddl-constraints.html): ranges and exclusion constraints inform the bitemporal overlap control. This project uses PostgreSQL 16-compatible ranges rather than assuming native temporal tables.
- [SQL Server locking and row versioning](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide?view=sql-server-ver17): engine-specific locking informs the unverified T-SQL compatibility notes.
- [Power BI star-schema guidance](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema): fact/dimension roles informed the warehouse skeleton; no Power BI artifact is claimed.
- PostgreSQL [materialized views](https://www.postgresql.org/docs/16/rules-materializedviews.html), [statistics](https://www.postgresql.org/docs/16/monitoring-stats.html), [PITR/WAL archiving](https://www.postgresql.org/docs/16/continuous-archiving.html): informs reporting refresh and recovery runbooks; no PITR is claimed.
- [ICE public oil product disclosure](https://www.ice.com/publicdocs/IFAD_KID.pdf): a physically deliverable oil futures example links seller delivery with buyer taking delivery/payment under its specification. It is not an ETRM reference; project lifecycle rules remain simplified assumptions.
- [RegLedger](https://github.com/TEHILLA-O/regledger) and [its LICENSE](https://github.com/TEHILLA-O/regledger/blob/main/LICENSE): public synthetic invoice/payment/bank reconciliation project; current LICENSE identifies MIT. Used as a comparison only.
- [ledger-core](https://github.com/nickbitzis/ledger-core) and [its LICENSE](https://github.com/nickbitzis/ledger-core/blob/main/LICENSE): public double-entry/reversal/concurrency example; current LICENSE identifies MIT. Used as a comparison only.
- [QuestDB post-trade overview](https://questdb.com/docs/cookbook/sql/finance/post-trade-overview): illustrates time-aligned post-trade analytics. QuestDB-specific ASOF/HORIZON SQL is not used; PostgreSQL LATERAL/window patterns are used instead.

Physical settlement, contract units, tolerances and valuation are engineering assumptions, not inferred proprietary ETRM rules. Risk outputs are not institutional models.
