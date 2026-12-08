-- Persist a repeatable, idempotent run of core operational exception checks.
CREATE INDEX IF NOT EXISTS reconciliation_matches_run_type_idx
    ON reconciliation.matches(run_id, source_type);
CREATE OR REPLACE FUNCTION reconciliation.run_core_checks(
    p_run_ref TEXT,
    p_through_trade_id BIGINT DEFAULT NULL
)
RETURNS BIGINT
LANGUAGE plpgsql
AS $function$
DECLARE
    v_run_id BIGINT;
    v_status TEXT;
    v_scope BIGINT;
BEGIN
    IF current_setting('transaction_isolation') <> 'repeatable read' THEN
        RAISE EXCEPTION 'run_core_checks requires REPEATABLE READ isolation'
            USING ERRCODE = '25001';
    END IF;

    INSERT INTO reconciliation.runs(run_ref, input_manifest, status)
    VALUES (
        p_run_ref,
        jsonb_build_object(
            'snapshot_started_at', transaction_timestamp(),
            'isolation', current_setting('transaction_isolation'),
            'through_trade_id', p_through_trade_id,
            'source_counts', jsonb_build_object(
                'trades', (SELECT count(*) FROM trading.trades WHERE p_through_trade_id IS NULL OR id <= p_through_trade_id),
                'shipments', (SELECT count(*) FROM logistics.shipments s WHERE p_through_trade_id IS NULL OR s.trade_id <= p_through_trade_id),
                'deliveries', (SELECT count(*) FROM logistics.deliveries d JOIN logistics.shipments s ON s.id=d.shipment_id WHERE p_through_trade_id IS NULL OR s.trade_id <= p_through_trade_id),
                'invoices', (SELECT count(*) FROM finance.invoices i WHERE p_through_trade_id IS NULL OR EXISTS (SELECT 1 FROM trading.trades t WHERE t.id=i.trade_id AND t.id <= p_through_trade_id)),
                'inventory_movements', (SELECT count(*) FROM inventory.inventory_movements m WHERE p_through_trade_id IS NULL OR EXISTS (SELECT 1 FROM trading.trades t WHERE t.id=m.trade_id AND t.id <= p_through_trade_id))
            ),
            'max_trade_id', (SELECT max(id) FROM trading.trades WHERE p_through_trade_id IS NULL OR id <= p_through_trade_id)
        ),
        'RUNNING'
    )
    ON CONFLICT (run_ref) DO NOTHING
    RETURNING run_id INTO v_run_id;

    IF v_run_id IS NULL THEN
        SELECT r.run_id, r.status, (r.input_manifest->>'through_trade_id')::BIGINT
          INTO v_run_id, v_status, v_scope
          FROM reconciliation.runs r WHERE r.run_ref = p_run_ref;
        IF v_status = 'COMPLETE' AND v_scope IS NOT DISTINCT FROM p_through_trade_id THEN
            RETURN v_run_id;
        END IF;
        RAISE EXCEPTION 'run reference already exists with a different scope or incomplete status'
            USING ERRCODE = '23505';
    END IF;

    INSERT INTO reconciliation.matches
        (run_id, source_type, source_id, target_type, target_id, match_type, evidence)
    SELECT v_run_id, 'TRADE_MISSING_INVOICE', t.id::TEXT, NULL, NULL, 'UNRESOLVED',
           jsonb_build_object('trade_ref', t.trade_ref, 'contract_no', c.contract_no,
                              'status', t.status, 'contract_quantity', c.quantity,
                              'unit', c.unit, 'currency', c.currency)
      FROM trading.trades t
      JOIN trading.contracts c ON c.id = t.contract_id
     WHERE t.status IN ('CONFIRMED','IN_TRANSIT','DELIVERED')
       AND (p_through_trade_id IS NULL OR t.id <= p_through_trade_id)
       AND NOT EXISTS (SELECT 1 FROM finance.invoices i WHERE i.trade_id = t.id);

    INSERT INTO reconciliation.matches
        (run_id, source_type, source_id, target_type, target_id, match_type, evidence)
    SELECT v_run_id, 'SHIPMENT_SHORT_DELIVERY', s.id::TEXT, NULL, NULL, 'UNRESOLVED',
           jsonb_build_object('shipment_ref', s.shipment_ref,
                              'planned_quantity', s.planned_quantity,
                              'accepted_delivered_quantity', COALESCE(sum(d.quantity) FILTER (WHERE d.accepted),0),
                              'short_quantity', s.planned_quantity - COALESCE(sum(d.quantity) FILTER (WHERE d.accepted),0))
      FROM logistics.shipments s
      LEFT JOIN logistics.deliveries d ON d.shipment_id = s.id
     WHERE p_through_trade_id IS NULL OR s.trade_id <= p_through_trade_id
     GROUP BY s.id
    HAVING s.planned_quantity > COALESCE(sum(d.quantity) FILTER (WHERE d.accepted),0);

    INSERT INTO reconciliation.matches
        (run_id, source_type, source_id, target_type, target_id, match_type, evidence)
    SELECT v_run_id, 'DELIVERY_INVENTORY_MISMATCH', d.id::TEXT, NULL, NULL, 'UNRESOLVED',
           jsonb_build_object('delivery_ref', d.delivery_ref, 'delivery_quantity', d.quantity,
                              'inventory_receipt_quantity', COALESCE(sum(m.quantity) FILTER (WHERE m.movement_type='RECEIPT'),0))
      FROM logistics.deliveries d
      JOIN logistics.shipments s ON s.id = d.shipment_id
      LEFT JOIN inventory.inventory_movements m ON m.delivery_id = d.id
     WHERE d.accepted AND (p_through_trade_id IS NULL OR s.trade_id <= p_through_trade_id)
     GROUP BY d.id
    HAVING d.quantity <> COALESCE(sum(m.quantity) FILTER (WHERE m.movement_type='RECEIPT'),0);

    INSERT INTO reconciliation.matches
        (run_id, source_type, source_id, target_type, target_id, match_type, evidence)
    SELECT v_run_id, 'DUPLICATE_BOOKING_EVENT', e.source || ':' || (e.payload->>'trade_ref'), NULL, NULL, 'UNRESOLVED',
           jsonb_build_object('trade_ref', e.payload->>'trade_ref', 'event_count', count(*),
                              'event_keys', jsonb_agg(e.event_key ORDER BY e.received_at))
      FROM raw.integration_events e
      LEFT JOIN trading.trades t ON t.trade_ref = e.payload->>'trade_ref'
     WHERE e.event_type = 'trade.booking'
       AND (p_through_trade_id IS NULL OR t.id <= p_through_trade_id)
     GROUP BY e.source, e.payload->>'trade_ref'
    HAVING count(*) > 1;

    SELECT count(*) INTO v_scope FROM reconciliation.matches WHERE run_id = v_run_id;
    UPDATE reconciliation.runs
       SET control_total = v_scope, status = 'COMPLETE'
     WHERE run_id = v_run_id;

    RETURN v_run_id;
END;
$function$;

COMMENT ON FUNCTION reconciliation.run_core_checks(TEXT, BIGINT)
IS 'Captures repeatable-read operational exceptions; unresolved rows remain for human review and completed run references are idempotent.';
