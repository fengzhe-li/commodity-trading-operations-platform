-- Missing invoices: confirmed/delivered trades with no billing record.
SELECT t.trade_ref,c.contract_no,t.status FROM trades t JOIN contracts c ON c.id=t.contract_id WHERE t.status IN ('CONFIRMED','IN_TRANSIT','DELIVERED') AND NOT EXISTS(SELECT 1 FROM invoices i WHERE i.trade_id=t.id);
-- Shipment and delivery reconciliation, including partial deliveries.
WITH shipped AS (SELECT trade_id,sum(planned_quantity) qty FROM logistics.shipments GROUP BY trade_id), delivered AS (SELECT s.trade_id,sum(d.quantity) FILTER(WHERE d.accepted) qty FROM logistics.shipments s LEFT JOIN logistics.deliveries d ON d.shipment_id=s.id GROUP BY s.trade_id) SELECT t.trade_ref,c.quantity contracted,COALESCE(s.qty,0) shipped,COALESCE(d.qty,0) delivered,c.quantity-COALESCE(d.qty,0) open_qty FROM trading.trades t JOIN trading.contracts c ON c.id=t.contract_id LEFT JOIN shipped s ON s.trade_id=t.id LEFT JOIN delivered d ON d.trade_id=t.id;
-- Correct inventory: preaggregate receipts/issues independently to avoid fan-out multiplication.
WITH receipts AS (SELECT location_id,product_id,sum(quantity) qty FROM inventory_movements WHERE movement_type='RECEIPT' GROUP BY location_id,product_id), issues AS (SELECT location_id,product_id,sum(abs(quantity)) qty FROM inventory_movements WHERE movement_type='ISSUE' GROUP BY location_id,product_id) SELECT l.code location,p.code product,COALESCE(r.qty,0)-COALESCE(i.qty,0) on_hand FROM storage_locations l CROSS JOIN products p LEFT JOIN receipts r ON r.location_id=l.id AND r.product_id=p.id LEFT JOIN issues i ON i.location_id=l.id AND i.product_id=p.id;
-- Duplicate candidates from raw payloads (authoritative event uniqueness separately enforced).
SELECT source,payload->>'trade_ref' trade_ref,count(*) event_count,array_agg(event_key ORDER BY received_at) FROM integration_events WHERE event_type='trade.booking' GROUP BY source,payload->>'trade_ref' HAVING count(*)>1;
-- Settlement discrepancies and partial/over payments.
SELECT invoice_no,currency,invoice_amount,paid_amount,outstanding,CASE WHEN paid_amount=0 THEN 'UNPAID' WHEN paid_amount<invoice_amount THEN 'UNDERPAID' WHEN paid_amount>invoice_amount THEN 'OVERPAID' ELSE 'PAID' END settlement_status FROM v_invoice_balances WHERE outstanding<>0;
-- Latest and previous status transition times.
SELECT trade_id,status,changed_at,lag(status) OVER(PARTITION BY trade_id ORDER BY changed_at) prior_status,lag(changed_at) OVER(PARTITION BY trade_id ORDER BY changed_at) prior_at FROM trade_status_history;
-- Processing failures that may leave reporting stale.
SELECT job_name,started_at,finished_at,status,error FROM processing_jobs WHERE status='FAILED' ORDER BY started_at DESC;
-- Expected integration events not yet observed; distinguish by arrival SLA.
SELECT source,event_type,occurred_at,now()-occurred_at delay,CASE WHEN occurred_at < now()-interval '2 hours' THEN 'OVERDUE' ELSE 'WITHIN_SLA' END urgency FROM integration_events WHERE processed_at IS NULL;
-- Recent valid FX selection; callers must reject stale and missing rates.
SELECT DISTINCT ON(base_currency,quote_currency) base_currency,quote_currency,rate_date,rate,now()::date-rate_date age_days FROM exchange_rates WHERE rate_date<=now()::date ORDER BY base_currency,quote_currency,rate_date DESC;
