-- SQL Server compatibility examples; NOT executed by this project yet.
-- Porting maps NUMERIC to DECIMAL; BIGSERIAL to BIGINT IDENTITY; TIMESTAMPTZ to datetimeoffset.
-- PostgreSQL DISTINCT ON equivalent: ROW_NUMBER() partition/order filter.
WITH ranked AS (SELECT trade_id,status,changed_at,ROW_NUMBER() OVER(PARTITION BY trade_id ORDER BY changed_at DESC) rn FROM dbo.trade_status_history) SELECT trade_id,status,changed_at FROM ranked WHERE rn=1;
-- Monthly contract value equivalent. Assume booked_at is datetimeoffset and
-- normalize to UTC before calendar bucketing; round each trade to cents first.
WITH trade_utc AS (
    SELECT t.trade_id,
           SWITCHOFFSET(t.booked_at,'+00:00') AS booked_at_utc,
           c.product_id,c.quantity,c.unit_price,c.currency
      FROM dbo.trades AS t
      JOIN dbo.contracts AS c ON c.id=t.contract_id
), monthly AS (
    SELECT DATEFROMPARTS(YEAR(booked_at_utc),MONTH(booked_at_utc),1) AS month_start,
           product_id,currency,COUNT_BIG(*) AS trade_count,
           SUM(quantity) AS contracted_quantity,
           SUM(CONVERT(decimal(28,2),quantity*unit_price)) AS gross_contract_value
      FROM trade_utc
     GROUP BY DATEFROMPARTS(YEAR(booked_at_utc),MONTH(booked_at_utc),1),product_id,currency
)
SELECT month_start,product_id,currency,trade_count,contracted_quantity,gross_contract_value
  FROM monthly;
-- Upsert spelling differs: PostgreSQL INSERT ... ON CONFLICT; SQL Server commonly uses UPDATE/INSERT in a transaction.
-- Transaction syntax and locking hint example; SERIALIZABLE range locks differ from PostgreSQL SSI.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
SELECT trade_id FROM dbo.inventory_reservations WITH (UPDLOCK,HOLDLOCK) WHERE trade_id=@trade_id;
-- COMMIT TRANSACTION;
-- SQL Server temporal tables are available in SQL Server but this project does not depend on them.
