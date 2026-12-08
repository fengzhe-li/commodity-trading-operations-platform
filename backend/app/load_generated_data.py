"""Load deterministic generator output into PostgreSQL staging and relational tables."""
import argparse, csv, os
from pathlib import Path
import psycopg
ROOT=Path(__file__).resolve().parents[2]
def load(path:Path,url:str):
  url=url.replace('postgresql+psycopg://','postgresql://',1)
  with psycopg.connect(url) as conn:
    conn.execute('TRUNCATE staging.generated_trade_fixture')
    with conn.cursor().copy('COPY staging.generated_trade_fixture(trade_ref,quantity,unit_price,invoice_present,delivered_quantity) FROM STDIN') as copy:
      with path.open(newline='') as f:
        reader=csv.DictReader(f)
        for row in reader:
          copy.write_row((row['trade_ref'],row['qty'],row['price'],row['invoice_present'],row['delivered']))
    conn.execute('''INSERT INTO trading.contracts(contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to)
       SELECT 'SYN-C-'||g.trade_ref,CASE WHEN row_number() OVER(ORDER BY g.trade_ref)%2=0 THEN 1 ELSE 2 END,1,'PURCHASE',g.quantity,'BBL',g.unit_price,'USD','2026-01-01','2026-12-31'
       FROM staging.generated_trade_fixture g ON CONFLICT(contract_no) DO NOTHING''')
    conn.execute('''INSERT INTO trading.trades(trade_ref,contract_id,booked_at,status,source_system,source_key)
       SELECT g.trade_ref,c.id,'2026-01-01T00:00:00Z'::timestamptz + row_number() OVER(ORDER BY g.trade_ref)*interval '1 second','CONFIRMED','SYNTHETIC_GENERATOR',g.trade_ref
       FROM staging.generated_trade_fixture g JOIN trading.contracts c ON c.contract_no='SYN-C-'||g.trade_ref ON CONFLICT(trade_ref) DO NOTHING''')
    conn.execute('''INSERT INTO logistics.shipments(shipment_ref,trade_id,location_id,planned_quantity,planned_at)
       SELECT 'SYN-S-'||g.trade_ref,t.id,l.id,g.quantity,t.booked_at+interval '1 day' FROM staging.generated_trade_fixture g JOIN trading.trades t USING(trade_ref) CROSS JOIN reference.storage_locations l WHERE l.code='HUB-01' ON CONFLICT(shipment_ref) DO NOTHING''')
    conn.execute('''INSERT INTO logistics.deliveries(delivery_ref,shipment_id,quantity,delivered_at)
       SELECT 'SYN-D-'||g.trade_ref,s.id,g.delivered_quantity,t.booked_at+interval '2 days' FROM staging.generated_trade_fixture g JOIN logistics.shipments s ON s.shipment_ref='SYN-S-'||g.trade_ref JOIN trading.trades t USING(trade_ref) ON CONFLICT(delivery_ref) DO NOTHING''')
    conn.execute('''INSERT INTO inventory.inventory_movements(location_id,product_id,trade_id,delivery_id,movement_type,quantity,occurred_at,reference)
       SELECT s.location_id,1,t.id,d.id,'RECEIPT',d.quantity,d.delivered_at,d.delivery_ref FROM logistics.deliveries d JOIN logistics.shipments s ON s.id=d.shipment_id JOIN trading.trades t ON t.id=s.trade_id WHERE s.shipment_ref LIKE 'SYN-S-%' ON CONFLICT DO NOTHING''')
    conn.execute('''INSERT INTO finance.invoices(invoice_no,trade_id,issued_at,quantity,unit_price,adjustment,currency)
       SELECT 'SYN-INV-'||g.trade_ref,t.id,t.booked_at+interval '3 days',g.quantity,g.unit_price,0,'USD' FROM staging.generated_trade_fixture g JOIN trading.trades t USING(trade_ref) WHERE g.invoice_present ON CONFLICT(invoice_no) DO NOTHING''')
    count=conn.execute('SELECT count(*) FROM staging.generated_trade_fixture').fetchone()[0]
    return count
if __name__=='__main__':
  p=argparse.ArgumentParser();p.add_argument('csv',type=Path);p.add_argument('--database-url',default=os.environ['DATABASE_URL']);a=p.parse_args();print(f'loaded staging rows={load(a.csv,a.database_url)}')
