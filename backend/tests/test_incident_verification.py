"""Fifteen incident checks run against the Compose PostgreSQL database and deterministic fixtures."""
import os,uuid
from concurrent.futures import ThreadPoolExecutor
import psycopg
import pytest
from fastapi.testclient import TestClient
from app.main import app
pytestmark=pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'),reason='requires real PostgreSQL and loaded synthetic fixtures')
URL=os.getenv('TEST_DATABASE_URL','').replace('postgresql+psycopg://','postgresql://',1)
@pytest.fixture
def db():
    c=psycopg.connect(URL)
    try: yield c
    finally: c.rollback();c.close()
def test_inc_001_duplicate_trade_booking(db):
    assert db.execute("select count(*) from raw.integration_events where payload->>'trade_ref'='T-1001'").fetchone()[0]>=2
def test_inc_002_fanout_join_is_wrong_and_preaggregation_is_right(db):
    row=db.execute("""WITH r AS (SELECT location_id,product_id,sum(quantity) q FROM inventory.inventory_movements WHERE movement_type='RECEIPT' GROUP BY 1,2), i AS (SELECT location_id,product_id,sum(abs(quantity)) q FROM inventory.inventory_movements WHERE movement_type='ISSUE' GROUP BY 1,2), bad AS (SELECT sum(x.quantity) r,sum(abs(y.quantity)) i FROM inventory.inventory_movements x JOIN inventory.inventory_movements y USING(location_id,product_id) WHERE x.movement_type='RECEIPT' AND y.movement_type='ISSUE'), good AS (SELECT sum(r.q) r,sum(i.q) i FROM r FULL JOIN i USING(location_id,product_id)) SELECT bad.r,bad.i,good.r,good.i FROM bad,good""").fetchone()
    assert row[0]>row[2] and row[1]>row[3]
def test_inc_003_confirmed_trade_missing_invoice(db):
    assert db.execute("select count(*) from trading.trades t where t.trade_ref='T-1002' and t.status='CONFIRMED' and not exists(select 1 from finance.invoices i where i.trade_id=t.id)").fetchone()[0]==1
def test_inc_004_partial_delivery_shortfall(db):
    assert db.execute("select s.planned_quantity,sum(d.quantity) from logistics.shipments s join logistics.deliveries d on d.shipment_id=s.id where s.shipment_ref='S-1002' group by s.id").fetchone()==(5000,4000)
def test_inc_005_incorrect_settlement_amount(db):
    assert db.execute("select invoice_amount,paid_amount,outstanding from finance.v_invoice_balances where invoice_no='INV-1001'").fetchone()==(782500,400000,382500)
def test_inc_006_stale_trade_status_history(db):
    assert db.execute("select count(*) from trading.trades t join lateral (select status,changed_at from trading.trade_status_history where trade_id=t.id order by changed_at desc limit 1) h on true where t.trade_ref='T-1002' and t.status=h.status and now()-h.changed_at>interval '1 day'").fetchone()[0]==1
def test_inc_007_failed_batch_and_stale_derived_report(db):
    row=db.execute("select status,error from support.processing_jobs where job_name='daily_trade_report'").fetchone();assert row[0]=='FAILED' and 'timeout' in row[1]
def test_inc_008_duplicate_integration_event_business_key(db):
    assert db.execute("select count(*) from (select payload->>'trade_ref' from raw.integration_events where event_type='trade.booking' group by 1 having count(*)>1) q").fetchone()[0]>=1
def test_inc_009_concurrent_inventory_reservation_is_serialized():
    suffix=uuid.uuid4().hex[:10]
    with psycopg.connect(URL) as c:
        loc=c.execute("insert into reference.storage_locations(code,name,country) values (%s,'Concurrency fixture','GB') returning id",('TEST-L-'+suffix,)).fetchone()[0]
        prod=c.execute("insert into reference.products(code,name,base_unit) values (%s,'Concurrency fixture','BBL') returning id",('TEST-P-'+suffix,)).fetchone()[0]
        trade=c.execute("select id from trading.trades where trade_ref='T-1001'").fetchone()[0]
        c.execute('insert into inventory.position_balances(location_id,product_id,on_hand,reserved) values (%s,%s,10,0)',(loc,prod))
    def reserve(n):
        try:
            with psycopg.connect(URL) as c:c.execute('select inventory.reserve_stock(%s,%s,%s,%s,7)',('race-'+suffix+'-'+str(n),trade,loc,prod))
            return 'ok'
        except psycopg.errors.CheckViolation:return 'insufficient'
    with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(reserve,[1,2]))
    assert sorted(outcomes)==['insufficient','ok']
    with psycopg.connect(URL) as c:
        assert c.execute('select reserved from inventory.position_balances where location_id=%s and product_id=%s',(loc,prod)).fetchone()[0]==7
        c.execute('delete from inventory.reservations where location_id=%s and product_id=%s',(loc,prod));c.execute('delete from inventory.position_balances where location_id=%s and product_id=%s',(loc,prod));c.execute('delete from reference.storage_locations where id=%s',(loc,));c.execute('delete from reference.products where id=%s',(prod,))
def test_inc_010_multistep_transaction_failure_rolls_back(db):
    trade_id=db.execute("select id from trading.trades where trade_ref='T-1002'").fetchone()[0];before=db.execute('select status from trading.trades where id=%s',(trade_id,)).fetchone()[0]
    with pytest.raises(psycopg.errors.CheckViolation):
        with db.transaction():
            db.execute("update trading.trades set status='DELIVERED' where id=%s",(trade_id,));db.execute("insert into inventory.inventory_movements(location_id,product_id,movement_type,quantity,occurred_at,reference) values (1,1,'ISSUE',0,now(),'rollback-test')")
    assert db.execute('select status from trading.trades where id=%s',(trade_id,)).fetchone()[0]==before
    assert db.execute("select count(*) from inventory.inventory_movements where reference='rollback-test'").fetchone()[0]==0
def test_inc_011_slow_query_plan_can_be_measured(db):
    plan=db.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) SELECT trade_ref FROM trading.trades WHERE contract_id=1 ORDER BY booked_at').fetchone()[0]
    assert 'Plan' in plan[0] and plan[0]['Plan']['Actual Rows']>=1
def test_inc_012_api_and_database_trade_record_agree(db):
    source=db.execute("select trade_ref,status from trading.trades where trade_ref='T-1001'").fetchone();api=TestClient(app).get('/api/trades/T-1001')
    assert api.status_code==200 and (api.json()['trade_ref'],api.json()['status'])==source
def test_inc_013_missing_or_delayed_integration_event(db):
    assert db.execute("select count(*) from raw.integration_events where processed_at is null and received_at>occurred_at+interval '15 minutes'").fetchone()[0]>=1
def test_inc_014_missing_historical_fx_rate(db):
    assert db.execute("select count(*) from finance.invoices i left join lateral (select rate from finance.exchange_rates e where e.base_currency=i.currency and e.quote_currency='GBP' and e.rate_date<=i.issued_at::date order by rate_date desc limit 1) x on true where i.invoice_no='INV-1001' and x.rate is null").fetchone()[0]==1
def test_inc_015_partial_settlement_and_duplicate_payment_message(db):
    assert db.execute("select outstanding>0 from finance.v_invoice_balances where invoice_no='INV-1001'").fetchone()[0]
    assert db.execute("select count(*) from (select payload->>'external_reference' from raw.integration_events where event_type='payment.received' group by 1 having count(*)>1) d").fetchone()[0]==1

def test_generated_database_matches_independent_expected_results(db):
    import json
    from decimal import Decimal
    from pathlib import Path
    count,delivered=db.execute('select count(*),sum(delivered_quantity) from staging.generated_trade_fixture').fetchone()
    labels={20:'small',2000:'medium',50000:'large',10000:'10000',100000:'100000',1000000:'1000000'}
    expected=json.loads((Path(__file__).resolve().parents[2]/'data'/f"{labels[count]}-expected.json").read_text())
    assert count==expected['trade_count']
    assert delivered==Decimal(str(expected['delivered_quantity']))
    actual=[r[0] for r in db.execute("select s.trade_ref from staging.generated_trade_fixture s left join trading.trades t using(trade_ref) where not s.invoice_present and not exists(select 1 from finance.invoices i where i.trade_id=t.id) order by s.trade_ref").fetchall()]
    assert actual==expected['missing_invoice_refs']
    assert db.execute("select count(*) from inventory.inventory_movements where reference like 'SYN-D-%'").fetchone()[0]==expected['trade_count']
