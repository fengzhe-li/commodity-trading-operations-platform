-- Small, deterministic demonstration dataset. All identifiers are synthetic.
INSERT INTO counterparties(code,name,country) VALUES ('CP-ALPHA','Synthetic Alpha Energy','GB'),('CP-BETA','Synthetic Beta Refining','NL');
INSERT INTO products(code,name,base_unit) VALUES ('BRENT','Synthetic Crude Blend','BBL'),('DIESEL','Synthetic ULSD','MT');
INSERT INTO storage_locations(code,name,country) VALUES ('HUB-01','Synthetic North Sea Terminal','GB'),('HUB-02','Synthetic Rotterdam Tank Farm','NL');
INSERT INTO contracts(contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to)
SELECT 'C-1001',id,1,'PURCHASE',10000,'BBL',78.250000,'USD','2026-01-01','2026-12-31' FROM counterparties WHERE code='CP-ALPHA';
INSERT INTO contracts(contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to)
SELECT 'C-1002',id,1,'SALE',5000,'BBL',81.000000,'USD','2026-01-01','2026-12-31' FROM counterparties WHERE code='CP-BETA';
INSERT INTO trades(trade_ref,contract_id,booked_at,status,source_system,source_key) SELECT 'T-1001',id,'2026-03-01T09:00:00Z','DELIVERED','SIMULATOR','evt-1001' FROM contracts WHERE contract_no='C-1001';
INSERT INTO trades(trade_ref,contract_id,booked_at,status,source_system,source_key) SELECT 'T-1002',id,'2026-03-02T09:00:00Z','CONFIRMED','SIMULATOR','evt-1002' FROM contracts WHERE contract_no='C-1002';
INSERT INTO trade_status_history(trade_id,status,changed_at,actor) SELECT id,'BOOKED',booked_at,'seed' FROM trades;
INSERT INTO trade_status_history(trade_id,status,changed_at,actor) SELECT id,status,booked_at+interval '1 hour','seed' FROM trades WHERE status<>'BOOKED';
INSERT INTO shipments(shipment_ref,trade_id,location_id,planned_quantity,planned_at) SELECT 'S-1001',t.id,l.id,10000,t.booked_at+interval '2 days' FROM trades t CROSS JOIN storage_locations l WHERE t.trade_ref='T-1001' AND l.code='HUB-01';
INSERT INTO deliveries(delivery_ref,shipment_id,quantity,delivered_at) SELECT 'D-1001',id,6000,'2026-03-10T12:00:00Z' FROM shipments WHERE shipment_ref='S-1001';
INSERT INTO deliveries(delivery_ref,shipment_id,quantity,delivered_at) SELECT 'D-1002',id,4000,'2026-03-12T12:00:00Z' FROM shipments WHERE shipment_ref='S-1001';
INSERT INTO inventory_movements(location_id,product_id,trade_id,delivery_id,movement_type,quantity,occurred_at,reference) SELECT s.location_id,1,t.id,d.id,'RECEIPT',d.quantity,d.delivered_at,d.delivery_ref FROM deliveries d JOIN shipments s ON s.id=d.shipment_id JOIN trades t ON t.id=s.trade_id;
INSERT INTO shipments(shipment_ref,trade_id,location_id,planned_quantity,planned_at) SELECT 'S-1002',t.id,l.id,5000,'2026-03-03T12:00:00Z' FROM trades t CROSS JOIN storage_locations l WHERE t.trade_ref='T-1002' AND l.code='HUB-01';
INSERT INTO deliveries(delivery_ref,shipment_id,quantity,delivered_at) SELECT 'D-1003',id,3000,'2026-03-15T12:00:00Z' FROM shipments WHERE shipment_ref='S-1002';
INSERT INTO deliveries(delivery_ref,shipment_id,quantity,delivered_at) SELECT 'D-1004',id,1000,'2026-03-17T12:00:00Z' FROM shipments WHERE shipment_ref='S-1002';
INSERT INTO inventory_movements(location_id,product_id,trade_id,delivery_id,movement_type,quantity,occurred_at,reference) SELECT s.location_id,1,t.id,d.id,'ISSUE',-d.quantity,d.delivered_at,d.delivery_ref FROM deliveries d JOIN shipments s ON s.id=d.shipment_id JOIN trades t ON t.id=s.trade_id WHERE t.trade_ref='T-1002';
INSERT INTO invoices(invoice_no,trade_id,issued_at,quantity,unit_price,adjustment,currency) SELECT 'INV-1001',id,'2026-03-15T12:00:00Z',10000,78.25,0,'USD' FROM trades WHERE trade_ref='T-1001';
INSERT INTO payments(payment_ref,invoice_id,paid_at,amount,currency,external_reference) SELECT 'PAY-1001',id,'2026-03-20T12:00:00Z',400000,'USD','BANK-1001' FROM invoices WHERE invoice_no='INV-1001';
INSERT INTO exchange_rates(base_currency,quote_currency,rate_date,rate,source) VALUES ('USD','GBP','2026-03-20',0.79,'SYNTHETIC');
INSERT INTO support_incidents(incident_ref,title,severity,priority,status,owner,process,impact,root_cause) VALUES ('INC-003','Missing invoice for confirmed trade','SEV3','P2','INVESTIGATING','ops-demo','Billing','T-1002 is confirmed but has no invoice','Synthetic fixture: invoice creation omitted');
INSERT INTO incident_investigations(incident_id,actor,action,evidence,escalation_decision) SELECT id,'ops-demo','Ran missing invoice diagnostic','{"trade_ref":"T-1002"}','No escalation: bounded synthetic incident' FROM support_incidents WHERE incident_ref='INC-003';
INSERT INTO processing_jobs(job_name,started_at,finished_at,status,rows_processed,error) VALUES ('daily_trade_report','2026-03-21T02:00:00Z','2026-03-21T02:00:03Z','FAILED',0,'Synthetic injected failure: upstream timeout');
INSERT INTO integration_events(source,event_key,event_type,occurred_at,payload) VALUES ('FIXTURE','evt-dup-1','trade.booking','2026-03-01T09:00:00Z','{"trade_ref":"T-1001"}'),('FIXTURE','evt-dup-2','trade.booking','2026-03-01T09:00:01Z','{"trade_ref":"T-1001"}');
