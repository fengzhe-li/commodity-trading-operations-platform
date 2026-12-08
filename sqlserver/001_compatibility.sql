-- SQL Server compatibility examples; NOT executed by this project yet.
-- Porting maps NUMERIC to DECIMAL; BIGSERIAL to BIGINT IDENTITY; TIMESTAMPTZ to datetimeoffset.
-- PostgreSQL DISTINCT ON equivalent: ROW_NUMBER() partition/order filter.
WITH ranked AS (SELECT trade_id,status,changed_at,ROW_NUMBER() OVER(PARTITION BY trade_id ORDER BY changed_at DESC) rn FROM dbo.trade_status_history) SELECT trade_id,status,changed_at FROM ranked WHERE rn=1;
-- Upsert spelling differs: PostgreSQL INSERT ... ON CONFLICT; SQL Server commonly uses UPDATE/INSERT in a transaction.
-- Transaction syntax and locking hint example; SERIALIZABLE range locks differ from PostgreSQL SSI.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
SELECT trade_id FROM dbo.inventory_reservations WITH (UPDLOCK,HOLDLOCK) WHERE trade_id=@trade_id;
-- COMMIT TRANSACTION;
-- SQL Server temporal tables are available in SQL Server but this project does not depend on them.
