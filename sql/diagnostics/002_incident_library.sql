-- INC-001 duplicate bookings: repeated trade business identifier across staged events
SELECT payload->>'trade_ref' business_ref,count(*) FROM integration_events WHERE event_type='trade.booking' GROUP BY 1 HAVING count(*)>1;
-- INC-002 fan-out trap (bad): do not join raw receipts and issues before aggregation
-- Incorrect fan-out total vs corrected independent pre-aggregation. A mismatch proves duplicate multiplication.
WITH receipts AS (SELECT location_id,product_id,sum(quantity) qty FROM inventory.inventory_movements WHERE movement_type='RECEIPT' GROUP BY 1,2), issues AS (SELECT location_id,product_id,sum(abs(quantity)) qty FROM inventory.inventory_movements WHERE movement_type='ISSUE' GROUP BY 1,2), naive AS (SELECT sum(r.quantity) receipt_qty,sum(abs(i.quantity)) issue_qty FROM inventory.inventory_movements r JOIN inventory.inventory_movements i USING(location_id,product_id) WHERE r.movement_type='RECEIPT' AND i.movement_type='ISSUE'), corrected AS (SELECT coalesce(sum(r.qty),0) receipt_qty,coalesce(sum(i.qty),0) issue_qty FROM receipts r FULL JOIN issues i USING(location_id,product_id)) SELECT naive.receipt_qty naive_receipts,corrected.receipt_qty corrected_receipts,naive.issue_qty naive_issues,corrected.issue_qty corrected_issues FROM naive CROSS JOIN corrected;
-- INC-003 missing invoice: see NOT EXISTS diagnostic in 001_reconciliation.sql.
-- INC-004 shipment vs delivery: compare plan, accepted quantities, and contract remainder in 001.
-- INC-005 invoice arithmetic: amount = quantity * unit_price + adjustment; payments in invoice balance view.
SELECT i.invoice_no,i.quantity,i.unit_price,i.adjustment,(i.quantity*i.unit_price+i.adjustment)::numeric(20,2) expected,COALESCE(sum(p.amount),0)::numeric(20,2) paid FROM finance.invoices i LEFT JOIN finance.payments p ON p.invoice_id=i.id GROUP BY i.id,i.invoice_no,i.quantity,i.unit_price,i.adjustment;
-- INC-006 stale status: latest history differs from current trade status or has an aged transition.
WITH latest AS (SELECT DISTINCT ON(trade_id) trade_id,status,changed_at FROM trade_status_history ORDER BY trade_id,changed_at DESC) SELECT t.trade_ref,t.status current_status,h.status history_status,h.changed_at FROM trades t JOIN latest h ON h.trade_id=t.id WHERE t.status<>h.status OR h.changed_at<now()-interval '1 day';
-- INC-007 failed batch: failed/latest job and report freshness are independent signals.
SELECT j.job_name,j.status,j.error,max(r.refreshed_at) report_refreshed FROM support.processing_jobs j LEFT JOIN reporting.report_trade_daily r ON true GROUP BY j.id,j.job_name,j.status,j.error,j.started_at ORDER BY j.started_at DESC;
-- INC-008 duplicate message receipt: enforced unique source,event_key; business key still needs dedupe.
SELECT source,event_type,payload->>'trade_ref',count(*) FROM integration_events GROUP BY 1,2,3 HAVING count(*)>1;
-- INC-009 inventory anomalies: negative cumulative position by location/product.
SELECT location_id,product_id,sum(CASE WHEN movement_type='ISSUE' THEN -abs(quantity) ELSE quantity END) position FROM inventory_movements GROUP BY 1,2 HAVING sum(CASE WHEN movement_type='ISSUE' THEN -abs(quantity) ELSE quantity END)<0;
-- INC-010 rollback verification target: mutation transaction with injected exception must leave no audit/movement rows.
-- INC-011 plan inspection command: EXPLAIN (ANALYZE,BUFFERS) SELECT ... FROM trades WHERE contract_id=1;
-- INC-012 API result vs source: compare API's filtering with authoritative record status in DB.
SELECT trade_ref,status,booked_at AT TIME ZONE 'UTC' booked_utc FROM trades WHERE trade_ref='T-1001';
-- INC-013 delayed integration: compare event occurred_at with receive time and processing SLA.
SELECT source,event_key,occurred_at,received_at,received_at-occurred_at arrival_lag FROM integration_events WHERE received_at>occurred_at+interval '15 minutes';
-- INC-014 missing or stale FX rate for invoice currency on invoice date.
SELECT i.invoice_no,i.currency,i.issued_at::date,fx.rate_date,fx.rate FROM invoices i LEFT JOIN LATERAL (SELECT rate_date,rate FROM exchange_rates e WHERE e.base_currency=i.currency AND e.quote_currency='GBP' AND e.rate_date<=i.issued_at::date ORDER BY rate_date DESC LIMIT 1) fx ON true WHERE fx.rate IS NULL OR fx.rate_date<i.issued_at::date-7;
-- INC-015 duplicate external payments are prevented; reconcile invoice-level paid amount.
SELECT payload->>'external_reference' external_reference,count(*) duplicate_messages FROM raw.integration_events WHERE event_type='payment.received' GROUP BY 1 HAVING count(*)>1;
SELECT invoice_no,invoice_amount,paid_amount,outstanding FROM finance.v_invoice_balances WHERE outstanding<>0;
