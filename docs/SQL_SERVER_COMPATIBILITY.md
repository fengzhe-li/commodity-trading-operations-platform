# SQL Server Compatibility Status

## Runtime decision

No SQL Server runtime was started on this Apple Silicon host. Microsoft documents that SQL Server Linux container images are supported only on Linux x86-64 hosts with Intel or AMD CPUs; emulation such as Rosetta, Prism or QEMU is not tested or supported. This host is ARM64. Forcing an emulated database would create unsupported evidence, so this module remains **CODE-VERIFIED only; SQL Server execution is unverified**. See Microsoft's [SQL Server Linux release notes](https://learn.microsoft.com/en-us/sql/linux/sql-server-linux-release-notes?view=sql-server-ver17) and [container deployment guidance](https://learn.microsoft.com/en-us/sql/linux/sql-server-linux-docker-container-deployment?view=sql-server-ver17).

## Selected dialect mappings

| PostgreSQL pattern | SQL Server counterpart | Compatibility note |
|---|---|---|
| `BIGSERIAL` | `BIGINT IDENTITY(1,1)` | Identity behavior and sequence administration differ. |
| `NUMERIC(p,s)` | `DECIMAL(p,s)` / `NUMERIC(p,s)` | Keep explicit precision and rounding rules. |
| `TIMESTAMPTZ` | `datetimeoffset(p)` | Preserve the offset or normalize to UTC; `datetime2` alone has no offset. Microsoft documents both types and their offset behavior in [date/time data types](https://learn.microsoft.com/en-us/sql/t-sql/functions/date-and-time-data-types-and-functions-transact-sql?view=sql-server-ver17). |
| `BOOLEAN` | `BIT` | Predicate and aggregate behavior differs. |
| `UUID` | `UNIQUEIDENTIFIER` | Ordering and binary representation are not interchangeable assumptions. |
| `DISTINCT ON (...) ORDER BY ...` | `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)` filtered to row 1 | This pattern appears in the reviewed status-history query in `sqlserver/001_compatibility.sql`. |
| `date_trunc('month', ts)` | `DATEFROMPARTS(YEAR(ts), MONTH(ts), 1)` | Explicit timezone conversion should precede month bucketing if source values use offsets. |
| `INSERT ... ON CONFLICT` | Explicit `UPDATE` then `INSERT` inside a transaction, with unique constraints and appropriate locking | Do not assume a mechanical syntax substitution is race-safe. |
| `SELECT ... FOR UPDATE` | Locking hints such as `UPDLOCK` / `HOLDLOCK`, or a suitable isolation level | Lock behavior and range-lock semantics differ. See Microsoft's [transaction locking and row-versioning guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide?view=sql-server-ver17). |
| PostgreSQL exclusion constraints/ranges | No direct general equivalent | Use a transaction-safe trigger/procedure or a normalized overlap-prevention design, then test concurrent writes. |
| Parameterized PL/pgSQL | T-SQL stored procedures (`CREATE OR ALTER PROCEDURE`) | Error handling, transaction ownership and batch boundaries require review. |

Microsoft's [transaction isolation documentation](https://learn.microsoft.com/en-us/sql/t-sql/statements/set-transaction-isolation-level-transact-sql?view=sql-server-ver17) describes SQL Server-specific levels and row-versioning configuration. SQL Server supports system-versioned temporal tables, but the project does not depend on that feature; PostgreSQL bitemporal behavior remains independently implemented and verified.

## Compatibility module

`sqlserver/001_compatibility.sql` contains a latest-status window query and transaction/locking syntax references. It is a dialect study, not a complete runnable schema or proven port of the trading workflows. SQL Server-only procedures, exact query parity, data parity, execution plans, permissions and concurrency outcomes remain **NEEDS FURTHER INVESTIGATION** until a supported x86-64 SQL Server runtime is available.

## Next verification on a supported runtime

1. Provision an isolated SQL Server Developer or other properly licensed x86-64 environment.
2. Create a matching subset schema and deterministic fixture set.
3. Execute the latest status, monthly analytics, reconciliation and reservation cases.
4. Compare ordered result sets and `DECIMAL` totals against the independent PostgreSQL/Python references.
5. Capture engine/version, plan output, SQLSTATE/error-number behavior, isolation schedule and permission evidence.

Do not describe the current module as SQL Server tested or as full cross-engine parity.
