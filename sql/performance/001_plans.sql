-- Baseline and indexed-plan comparison. Run ANALYZE after loading data.
EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT trade_ref,booked_at FROM trading.trades WHERE contract_id=42 ORDER BY booked_at DESC;
-- The schema defines trades_contract_idx. Compare against a disposable DB with that index dropped,
-- then restore it; record PostgreSQL version, rows, warm/cold cache policy, repetitions and result equivalence.
-- JSONB GIN candidate when payload containment queries become frequent:
-- CREATE INDEX integration_events_payload_gin ON raw.integration_events USING gin(payload jsonb_path_ops);
-- BRIN candidate only for very large physically time-correlated movement/event tables:
-- CREATE INDEX movements_occurred_brin ON inventory.inventory_movements USING brin(occurred_at);
