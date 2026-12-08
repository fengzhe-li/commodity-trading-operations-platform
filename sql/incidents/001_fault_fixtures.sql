-- Explicitly injected, deterministic faults in synthetic demonstration rows only.
-- Duplicate business booking already exists as two distinct raw event keys for T-1001.
-- Partial delivery mismatch: sale trade T-1002 planned 5,000 BBL, with 4,000 accepted.
INSERT INTO logistics.shipments(shipment_ref,trade_id,location_id,planned_quantity,planned_at)
SELECT 'S-1002',t.id,l.id,5000,'2026-03-03T12:00:00Z' FROM trading.trades t CROSS JOIN reference.storage_locations l WHERE t.trade_ref='T-1002' AND l.code='HUB-01' ON CONFLICT(shipment_ref) DO NOTHING;
INSERT INTO logistics.deliveries(delivery_ref,shipment_id,quantity,delivered_at)
SELECT x.delivery_ref,s.id,x.quantity,x.delivered_at FROM (VALUES ('D-1003',3000::numeric,'2026-03-15T12:00:00Z'::timestamptz),('D-1004',1000::numeric,'2026-03-17T12:00:00Z'::timestamptz)) x(delivery_ref,quantity,delivered_at) CROSS JOIN logistics.shipments s WHERE s.shipment_ref='S-1002' ON CONFLICT(delivery_ref) DO NOTHING;
INSERT INTO inventory.inventory_movements(location_id,product_id,trade_id,delivery_id,movement_type,quantity,occurred_at,reference)
SELECT s.location_id,c.product_id,t.id,d.id,'ISSUE',-d.quantity,d.delivered_at,d.delivery_ref FROM logistics.deliveries d JOIN logistics.shipments s ON s.id=d.shipment_id JOIN trading.trades t ON t.id=s.trade_id JOIN trading.contracts c ON c.id=t.contract_id WHERE s.shipment_ref='S-1002' ON CONFLICT DO NOTHING;
-- Duplicate external payment business reference arrives as distinct raw event IDs.
INSERT INTO raw.integration_events(source,event_key,event_type,occurred_at,payload) VALUES
('BANK-SIM','pay-event-1001-a','payment.received','2026-03-20T12:00:00Z','{"external_reference":"BANK-1001","payment_ref":"PAY-1001"}'),
('BANK-SIM','pay-event-1001-b','payment.received','2026-03-20T12:00:01Z','{"external_reference":"BANK-1001","payment_ref":"PAY-1001"}') ON CONFLICT(source,event_key) DO NOTHING;
