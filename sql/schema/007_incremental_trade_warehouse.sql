-- Atomic, ID-watermarked incremental trade fact load.
-- The source contract is append-only for trades; late inserts with old booked_at
-- timestamps are still captured because the cursor is the monotonic trade ID.
ALTER TABLE warehouse.etl_watermarks
    ADD COLUMN IF NOT EXISTS last_trade_id BIGINT NOT NULL DEFAULT 0;

CREATE TABLE warehouse.etl_batch_runs (
    run_id BIGSERIAL PRIMARY KEY,
    pipeline_name TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT transaction_timestamp(),
    completed_at TIMESTAMPTZ,
    first_trade_id BIGINT,
    last_trade_id BIGINT,
    rows_read BIGINT NOT NULL DEFAULT 0,
    rows_inserted BIGINT NOT NULL DEFAULT 0,
    source_quantity NUMERIC(24,3) NOT NULL DEFAULT 0,
    target_quantity NUMERIC(24,3) NOT NULL DEFAULT 0,
    source_value NUMERIC(28,2) NOT NULL DEFAULT 0,
    target_value NUMERIC(28,2) NOT NULL DEFAULT 0,
    status TEXT NOT NULL CHECK (status IN ('RUNNING','COMPLETE')),
    manifest JSONB NOT NULL DEFAULT '{}'::jsonb,
    CHECK (status <> 'COMPLETE' OR completed_at IS NOT NULL),
    CHECK (source_quantity = target_quantity),
    CHECK (source_value = target_value)
);

CREATE INDEX etl_batch_runs_pipeline_started_idx
    ON warehouse.etl_batch_runs(pipeline_name, started_at DESC);

CREATE OR REPLACE FUNCTION warehouse.load_trade_batch(p_batch_size INTEGER DEFAULT 10000)
RETURNS TABLE(run_id BIGINT, loaded_rows BIGINT, last_trade_id BIGINT,
              control_quantity NUMERIC, control_value NUMERIC)
LANGUAGE plpgsql
AS $function$
DECLARE
    v_run_id BIGINT;
    v_after_id BIGINT;
    v_first_id BIGINT;
    v_last_id BIGINT;
    v_rows BIGINT;
    v_source_quantity NUMERIC(24,3);
    v_target_quantity NUMERIC(24,3);
    v_source_value NUMERIC(28,2);
    v_target_value NUMERIC(28,2);
BEGIN
    IF p_batch_size < 1 OR p_batch_size > 100000 THEN
        RAISE EXCEPTION 'batch size must be between 1 and 100000'
            USING ERRCODE = '22023';
    END IF;

    -- Serialize cursor advancement. Data, manifest, and watermark commit together.
    PERFORM pg_advisory_xact_lock(hashtext('warehouse.load_trade_batch'));
    INSERT INTO warehouse.etl_watermarks(pipeline_name, watermark, last_trade_id)
    VALUES ('trade_fact', '-infinity', 0)
    ON CONFLICT (pipeline_name) DO NOTHING;
    SELECT w.last_trade_id INTO v_after_id
      FROM warehouse.etl_watermarks w
     WHERE w.pipeline_name = 'trade_fact'
     FOR UPDATE;

    DROP TABLE IF EXISTS pg_temp._trade_etl_batch;
    CREATE TEMP TABLE _trade_etl_batch ON COMMIT DROP AS
    SELECT t.id AS trade_id, t.trade_ref, t.booked_at,
           c.product_id, p.code AS product_code, p.name AS product_name,
           c.quantity, round(c.quantity * c.unit_price, 2) AS trade_value, c.currency
      FROM trading.trades t
      JOIN trading.contracts c ON c.id = t.contract_id
      JOIN reference.products p ON p.id = c.product_id
     WHERE t.id > v_after_id
     ORDER BY t.id
     LIMIT p_batch_size;

    SELECT count(*), min(trade_id), max(trade_id),
           coalesce(sum(quantity),0), coalesce(sum(trade_value),0)
      INTO v_rows, v_first_id, v_last_id, v_source_quantity, v_source_value
      FROM _trade_etl_batch;

    INSERT INTO warehouse.etl_batch_runs
        (pipeline_name, first_trade_id, last_trade_id, rows_read, status,
         manifest)
    VALUES ('trade_fact', v_first_id, v_last_id, v_rows, 'RUNNING',
            jsonb_build_object('cursor_before',v_after_id,
                               'batch_size',p_batch_size,
                               'source','trading.trades + trading.contracts + reference.products',
                               'snapshot_at',transaction_timestamp()))
    RETURNING warehouse.etl_batch_runs.run_id INTO v_run_id;

    -- Product name changes are captured as Type 2 dimension versions at load time.
    UPDATE warehouse.dim_product d
       SET effective_to = current_date - 1, is_current = FALSE
      FROM (SELECT DISTINCT product_id, product_code, product_name FROM _trade_etl_batch) b
     WHERE d.product_id = b.product_id AND d.is_current
       AND d.name <> b.product_name;

    INSERT INTO warehouse.dim_product(product_id,business_key,name,effective_from,effective_to,is_current)
    SELECT DISTINCT b.product_id,b.product_code,b.product_name,current_date,NULL::DATE,TRUE
      FROM _trade_etl_batch b
     WHERE NOT EXISTS (SELECT 1 FROM warehouse.dim_product d
                        WHERE d.product_id=b.product_id AND d.is_current)
     ON CONFLICT DO NOTHING;

    INSERT INTO warehouse.dim_time(time_key,calendar_date,year,quarter,month,day)
    SELECT DISTINCT to_char(booked_at AT TIME ZONE 'UTC','YYYYMMDD')::INTEGER,
           (booked_at AT TIME ZONE 'UTC')::DATE,
           extract(year FROM booked_at AT TIME ZONE 'UTC')::INTEGER,
           extract(quarter FROM booked_at AT TIME ZONE 'UTC')::INTEGER,
           extract(month FROM booked_at AT TIME ZONE 'UTC')::INTEGER,
           extract(day FROM booked_at AT TIME ZONE 'UTC')::INTEGER
      FROM _trade_etl_batch
    ON CONFLICT (calendar_date) DO NOTHING;

    INSERT INTO warehouse.fact_trade
        (trade_id,trade_ref,time_key,product_key,quantity,trade_value,currency)
    SELECT b.trade_id,b.trade_ref,
           to_char(b.booked_at AT TIME ZONE 'UTC','YYYYMMDD')::INTEGER,
           d.product_key,b.quantity,b.trade_value,b.currency
      FROM _trade_etl_batch b
      JOIN warehouse.dim_product d ON d.product_id=b.product_id AND d.is_current
    ON CONFLICT (trade_id) DO UPDATE SET
        trade_ref=EXCLUDED.trade_ref,time_key=EXCLUDED.time_key,
        product_key=EXCLUDED.product_key,quantity=EXCLUDED.quantity,
        trade_value=EXCLUDED.trade_value,currency=EXCLUDED.currency,
        loaded_at=transaction_timestamp();

    SELECT count(*),coalesce(sum(f.quantity),0),coalesce(sum(f.trade_value),0)
      INTO loaded_rows,v_target_quantity,v_target_value
      FROM warehouse.fact_trade f JOIN _trade_etl_batch b ON b.trade_id=f.trade_id;
    IF loaded_rows <> v_rows OR v_target_quantity <> v_source_quantity
       OR v_target_value <> v_source_value THEN
        RAISE EXCEPTION 'warehouse source-target control failed for run %', v_run_id
            USING ERRCODE = '23514';
    END IF;

    UPDATE warehouse.etl_batch_runs r
       SET rows_inserted=loaded_rows,source_quantity=v_source_quantity,
           target_quantity=v_target_quantity,source_value=v_source_value,
           target_value=v_target_value,status='COMPLETE',completed_at=clock_timestamp(),
           manifest=r.manifest || jsonb_build_object('source_rows',v_rows,
               'source_quantity',v_source_quantity,'source_value',v_source_value,
               'target_rows',loaded_rows,'target_quantity',v_target_quantity,
               'target_value',v_target_value)
     WHERE r.run_id=v_run_id;

    IF v_last_id IS NOT NULL THEN
        UPDATE warehouse.etl_watermarks
           SET last_trade_id=v_last_id,watermark=transaction_timestamp(),
               updated_at=clock_timestamp()
         WHERE pipeline_name='trade_fact';
    END IF;

    RETURN QUERY SELECT v_run_id,loaded_rows,
                        coalesce(v_last_id,v_after_id),v_target_quantity,v_target_value;
END;
$function$;

COMMENT ON FUNCTION warehouse.load_trade_batch(INTEGER)
IS 'Atomically loads append-only trade IDs into the star-schema fact, records source-target controls, and advances a transactional watermark.';
