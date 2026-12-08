"""Real PostgreSQL invariants; set TEST_DATABASE_URL to a disposable loaded database."""
import os,uuid,threading
from concurrent.futures import ThreadPoolExecutor
import psycopg
import pytest
pytestmark=pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'),reason='requires real disposable PostgreSQL')

@pytest.fixture
def conn():
    c=psycopg.connect(os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1))
    try:
        yield c
    finally:
        # Tests share a seeded disposable database; always discard mutations.
        c.rollback()
        c.close()

def test_schema_objects_and_engine_version(conn):
    version=conn.execute('select current_setting(\'server_version_num\')::int').fetchone()[0]
    assert version>=160000 and version<170000
    assert conn.execute("select count(*) from information_schema.schemata where schema_name in ('trading','inventory','finance','ledger','temporal','warehouse','support')").fetchone()[0]==7

def test_support_readonly_role_can_read_but_cannot_write(conn):
    """Verify the actual PostgreSQL role boundary, including ledger isolation."""
    assert conn.execute("select rolcanlogin from pg_roles where rolname='support_readonly'").fetchone()[0] is False
    assert conn.execute("select has_table_privilege('support_readonly','trading.trades','SELECT')").fetchone()[0]
    assert not conn.execute("select has_table_privilege('support_readonly','trading.trades','INSERT')").fetchone()[0]
    assert not conn.execute("select has_table_privilege('support_readonly','finance.invoices','UPDATE')").fetchone()[0]
    assert not conn.execute("select has_schema_privilege('support_readonly','ledger','USAGE')").fetchone()[0]
    with conn.transaction():
        conn.execute('set local role support_readonly')
        assert conn.execute('select count(*) >= 0 from trading.trades').fetchone()[0]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute('update trading.trades set status=status where false')

def test_temporal_contract_report_snapshot_preserves_known_at_cutoff(conn):
    token=uuid.uuid4().hex[:12]
    conn.execute('begin isolation level repeatable read')
    product=conn.execute('select id from reference.products order by id limit 1').fetchone()[0]
    counterparty=conn.execute('select id from reference.counterparties order by id limit 1').fetchone()[0]
    contract=conn.execute(
        "insert into trading.contracts(contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to) values (%s,%s,%s,'PURCHASE',100,'BBL',10,'USD','2020-01-01','2030-12-31') returning id",
        ('snapshot-'+token,counterparty,product)
    ).fetchone()[0]
    conn.execute("insert into temporal.contract_versions(contract_id,effective_from,recorded_from,recorded_to,quantity,unit_price,currency,source_event) values (%s,'2020-01-01','2020-01-01','2026-01-01',100,10,'USD','original')",(contract,))
    conn.execute("insert into temporal.contract_versions(contract_id,effective_from,recorded_from,quantity,unit_price,currency,source_event) values (%s,'2020-01-01','2026-01-01',120,11,'USD','late-correction')",(contract,))
    first=conn.execute("select * from audit.capture_contract_report(%s,'2026-06-01','2025-06-01')",('before-'+token,)).fetchone()
    later=conn.execute("select * from audit.capture_contract_report(%s,'2026-06-01','2026-06-02')",('after-'+token,)).fetchone()
    replay=conn.execute("select * from audit.capture_contract_report(%s,'2026-06-01','2025-06-01')",('before-'+token,)).fetchone()
    first_row=next(row for row in first[3] if row['contract_id']==contract)
    later_row=next(row for row in later[3] if row['contract_id']==contract)
    assert float(first_row['unit_price'])==10 and first_row['source_event']=='original'
    assert float(later_row['unit_price'])==11 and later_row['source_event']=='late-correction'
    assert first[0]==replay[0] and first[2]==replay[2] and first[3]==replay[3]
    assert first[1]>=1 and first[2] != later[2]
    with pytest.raises(psycopg.errors.InvalidParameterValue):
        with conn.transaction():
            conn.execute("select * from audit.capture_contract_report(%s,'2026-06-01','2025-06-02')",('before-'+token,))
    with pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState):
        with conn.transaction():
            conn.execute('delete from audit.temporal_report_runs where report_ref=%s',('before-'+token,))

def test_market_price_asof_excludes_late_recorded_quote(conn):
    product=conn.execute('select id from reference.products order by id limit 1').fetchone()[0]
    token=uuid.uuid4().hex[:10]
    conn.execute("insert into temporal.market_prices(product_id,price_at,recorded_at,price,currency,source) values (%s,'2026-06-01','2026-06-01',50,'USD',%s)",(product,'vendor-a-'+token))
    conn.execute("insert into temporal.market_prices(product_id,price_at,recorded_at,price,currency,source) values (%s,'2026-06-01','2026-07-01',52,'USD',%s)",(product,'vendor-b-'+token))
    old=conn.execute("select * from temporal.market_price_as_of(%s,'USD','2026-06-15','2026-06-15')",(product,)).fetchone()
    later=conn.execute("select * from temporal.market_price_as_of(%s,'USD','2026-06-15','2026-07-02')",(product,)).fetchone()
    assert old[4]==50 and old[6]=='vendor-a-'+token
    assert later[4]==52 and later[6]=='vendor-b-'+token

def test_write_skew_reproduced_at_repeatable_read_and_prevented_at_serializable(conn):
    token=uuid.uuid4().hex[:12]
    table=f'support.write_skew_probe_{token}'
    conn.execute(f'create table {table}(id int primary key, active boolean not null)')
    conn.execute(f'insert into {table} values (1,true),(2,true)')
    conn.commit()
    url=os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1)

    def schedule(isolation):
        barrier=threading.Barrier(2)
        def worker(row_id):
            with psycopg.connect(url) as c:
                try:
                    c.execute(f'begin isolation level {isolation}')
                    assert c.execute(f'select count(*) from {table} where active').fetchone()[0]==2
                    barrier.wait(timeout=10)
                    c.execute(f'update {table} set active=false where id=%s',(row_id,))
                    c.commit()
                    return 'committed'
                except psycopg.errors.SerializationFailure:
                    c.rollback()
                    return '40001'
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(worker,(1,2)))

    try:
        assert schedule('repeatable read')==['committed','committed']
        assert conn.execute(f'select count(*) from {table} where active').fetchone()[0]==0
        conn.execute(f'update {table} set active=true')
        conn.commit()
        results=schedule('serializable')
        assert results.count('committed')==1 and results.count('40001')==1
        assert conn.execute(f'select count(*) from {table} where active').fetchone()[0]==1
    finally:
        conn.execute(f'drop table if exists {table}')
        conn.commit()

def test_deadlock_detected_across_opposite_row_lock_order(conn):
    token=uuid.uuid4().hex[:12]
    table=f'support.deadlock_probe_{token}'
    conn.execute(f'create table {table}(id int primary key, value int not null)')
    conn.execute(f'insert into {table} values (1,0),(2,0)')
    conn.commit()
    url=os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1)
    barrier=threading.Barrier(2)

    def worker(first,second):
        with psycopg.connect(url) as c:
            try:
                c.execute('begin')
                c.execute(f'select id from {table} where id=%s for update',(first,))
                barrier.wait(timeout=10)
                c.execute(f'select id from {table} where id=%s for update',(second,))
                c.commit()
                return 'committed'
            except psycopg.errors.DeadlockDetected:
                c.rollback()
                return '40P01'

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda pair: worker(*pair),((1,2),(2,1))))
        assert results.count('committed')==1 and results.count('40P01')==1
    finally:
        conn.execute(f'drop table if exists {table}')
        conn.commit()

def test_rejects_invalid_trade_quantity(conn):
    contract=conn.execute("select id from trading.contracts order by id limit 1").fetchone()
    assert contract
    with conn.transaction():
        with pytest.raises(psycopg.errors.CheckViolation):
            with conn.transaction():
                conn.execute("insert into trading.contracts(contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to) values (%s,1,1,'PURCHASE',0,'BBL',2,'USD','2026-01-01','2026-12-31')",('bad-'+uuid.uuid4().hex,))

def test_ledger_rejects_unbalanced_draft_and_posts_balanced(conn):
    token=uuid.uuid4().hex[:12]
    with conn.transaction():
        a=conn.execute("insert into ledger.accounts(account_code,name,account_type,currency) values (%s,'test cash','ASSET','USD') returning account_id",('cash-'+token,)).fetchone()[0]
        b=conn.execute("insert into ledger.accounts(account_code,name,account_type,currency) values (%s,'test revenue','REVENUE','USD') returning account_id",('rev-'+token,)).fetchone()[0]
        bad=conn.execute("insert into ledger.journal_entries(entry_ref,posted_at,effective_date,source_type,source_id,status) values (%s,now(),current_date,'TEST',%s,'DRAFT') returning entry_id",('unbalanced-'+token,token)).fetchone()[0]
        conn.execute("insert into ledger.journal_postings(entry_id,account_id,currency,debit,functional_debit) values (%s,%s,'USD',10,10)",(bad,a))
        with pytest.raises(psycopg.errors.CheckViolation):
            with conn.transaction(): conn.execute('select ledger.post_entry(%s)',(bad,))
        assert conn.execute('select status from ledger.journal_entries where entry_id=%s',(bad,)).fetchone()[0]=='DRAFT'
        good=conn.execute("insert into ledger.journal_entries(entry_ref,posted_at,effective_date,source_type,source_id,status) values (%s,now(),current_date,'TEST',%s,'DRAFT') returning entry_id",('balanced-'+token,token)).fetchone()[0]
        conn.execute("insert into ledger.journal_postings(entry_id,account_id,currency,debit,functional_debit) values (%s,%s,'USD',10,10)",(good,a))
        conn.execute("insert into ledger.journal_postings(entry_id,account_id,currency,credit,functional_credit) values (%s,%s,'USD',10,10)",(good,b))
        conn.execute('select ledger.post_entry(%s)',(good,))
        assert conn.execute('select status from ledger.journal_entries where entry_id=%s',(good,)).fetchone()[0]=='POSTED'
        reversal=conn.execute('select ledger.reverse_entry(%s,%s,current_date)',(good,'reversal-'+token)).fetchone()[0]
        assert conn.execute('select status,reversal_of from ledger.journal_entries where entry_id=%s',(reversal,)).fetchone()==('POSTED',good)
        reversed_postings=conn.execute('select account_id,debit,credit,functional_debit,functional_credit from ledger.journal_postings where entry_id=%s order by account_id',(reversal,)).fetchall()
        assert reversed_postings==[(a,0,10,0,10),(b,10,0,10,0)]
        with pytest.raises(psycopg.errors.UniqueViolation):
            with conn.transaction(): conn.execute('select ledger.reverse_entry(%s,%s,current_date)',(good,'duplicate-reversal-'+token))
        with pytest.raises(psycopg.errors.RaiseException):
            with conn.transaction(): conn.execute("update ledger.journal_entries set source_id='tampered' where entry_id=%s",(good,))

def test_duplicate_integration_key_is_rejected(conn):
    key='test-'+uuid.uuid4().hex
    with conn.transaction():
        conn.execute("insert into raw.integration_events(source,event_key,event_type,occurred_at,payload) values ('test',%s,'test',now(),'{}')",(key,))
        with pytest.raises(psycopg.errors.UniqueViolation):
            with conn.transaction(): conn.execute("insert into raw.integration_events(source,event_key,event_type,occurred_at,payload) values ('test',%s,'test',now(),'{}')",(key,))

def test_temporal_as_of_excludes_late_known_contract_correction(conn):
    contract_id=conn.execute("""insert into trading.contracts
        (contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to)
        values (%s,1,1,'PURCHASE',1000,'BBL',100,'USD','2026-01-01','2026-12-31') returning id""",
        ('TEMPORAL-'+uuid.uuid4().hex,)).fetchone()[0]
    with conn.transaction():
        conn.execute("""insert into temporal.contract_versions
            (contract_id,effective_from,effective_to,recorded_from,recorded_to,quantity,unit_price,currency,source_event)
            values (%s,'2026-01-01T00:00:00Z','2026-02-01T00:00:00Z','2026-01-02T00:00:00Z','2026-01-20T00:00:00Z',1000,100,'USD','temporal-v1')""",(contract_id,))
        conn.execute("""insert into temporal.contract_versions
            (contract_id,effective_from,effective_to,recorded_from,quantity,unit_price,currency,source_event)
            values (%s,'2026-01-01T00:00:00Z','2026-02-01T00:00:00Z','2026-01-20T00:00:00Z',900,110,'USD','late-correction-v2')""",(contract_id,))
        historical=conn.execute("select quantity,unit_price,source_event from temporal.contract_terms_as_of(%s,'2026-01-10T00:00:00Z','2026-01-10T00:00:00Z')",(contract_id,)).fetchone()
        corrected=conn.execute("select quantity,unit_price,source_event from temporal.contract_terms_as_of(%s,'2026-01-10T00:00:00Z','2026-01-25T00:00:00Z')",(contract_id,)).fetchone()
        assert historical==(1000,100,'temporal-v1')
        assert corrected==(900,110,'late-correction-v2')
        with pytest.raises(psycopg.errors.ExclusionViolation):
            with conn.transaction():
                conn.execute("""insert into temporal.contract_versions
                    (contract_id,effective_from,effective_to,recorded_from,quantity,unit_price,currency,source_event)
                    values (%s,'2026-01-01T00:00:00Z','2026-02-01T00:00:00Z','2026-01-19T00:00:00Z',800,120,'USD','overlapping-version')""",(contract_id,))

def test_reconciliation_run_captures_repeatable_exceptions_and_is_idempotent():
    c=psycopg.connect(os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1))
    try:
        c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        through_trade_id=c.execute("select id from trading.trades where trade_ref='T-1002'").fetchone()[0]
        run_ref='TEST-RECON-'+uuid.uuid4().hex
        run_id=c.execute('select reconciliation.run_core_checks(%s,%s)',(run_ref,through_trade_id)).fetchone()[0]
        status,control_total,manifest=c.execute('select status,control_total,input_manifest from reconciliation.runs where run_id=%s',(run_id,)).fetchone()
        exceptions=c.execute('select count(*) from reconciliation.matches where run_id=%s',(run_id,)).fetchone()[0]
        assert status=='COMPLETE' and control_total==exceptions and exceptions>0
        assert manifest['isolation']=='repeatable read' and manifest['through_trade_id']==through_trade_id
        assert c.execute("select count(*) from reconciliation.matches where run_id=%s and source_type='TRADE_MISSING_INVOICE' and evidence->>'trade_ref'='T-1002'",(run_id,)).fetchone()[0]==1
        assert c.execute('select reconciliation.run_core_checks(%s,%s)',(run_ref,through_trade_id)).fetchone()[0]==run_id
        assert c.execute('select count(*) from reconciliation.matches where run_id=%s',(run_id,)).fetchone()[0]==exceptions
    finally:
        c.rollback()
        c.close()

def test_incremental_trade_warehouse_batch_is_atomic_and_watermarked(conn):
    token=uuid.uuid4().hex
    product_id=conn.execute('select id from reference.products order by id limit 1').fetchone()[0]
    counterparty_id=conn.execute('select id from reference.counterparties order by id limit 1').fetchone()[0]
    original_name=conn.execute('select name from reference.products where id=%s',(product_id,)).fetchone()[0]
    prior_dimension_count=conn.execute('select count(*) from warehouse.dim_product where product_id=%s',(product_id,)).fetchone()[0]
    conn.execute("""insert into warehouse.etl_watermarks(pipeline_name,watermark,last_trade_id)
        select 'trade_fact',now(),coalesce(max(id),0) from trading.trades
        on conflict(pipeline_name) do update set
          last_trade_id=greatest(warehouse.etl_watermarks.last_trade_id,excluded.last_trade_id)""")
    cursor_before=conn.execute("select last_trade_id from warehouse.etl_watermarks where pipeline_name='trade_fact'").fetchone()[0]
    contract_id=conn.execute("""insert into trading.contracts
        (contract_no,counterparty_id,product_id,side,quantity,unit,unit_price,currency,valid_from,valid_to)
        values (%s,%s,%s,'PURCHASE',100,'BBL',12.345,'USD','2026-01-01','2027-01-01') returning id""",
        ('ETL-'+token,counterparty_id,product_id)).fetchone()[0]
    trade_ids=[]
    for index in range(4):
        trade_ids.append(conn.execute("""insert into trading.trades
            (trade_ref,contract_id,booked_at,source_system,source_key)
            values (%s,%s,'2026-01-15T12:00:00Z','etl-test',%s) returning id""",
            (f'ETL-{token}-{index}',contract_id,f'{token}-{index}')).fetchone()[0])
    conn.execute('update reference.products set name=%s where id=%s',(original_name+' revised '+token[:8],product_id))

    result=conn.execute('select * from warehouse.load_trade_batch(%s)',(2,)).fetchone()
    run_id,loaded,last_id,quantity,value=result
    assert loaded==2 and last_id is not None and quantity>0 and value>0
    status,rows_read,rows_inserted,source_qty,target_qty,source_value,target_value,manifest=conn.execute(
        'select status,rows_read,rows_inserted,source_quantity,target_quantity,source_value,target_value,manifest from warehouse.etl_batch_runs where run_id=%s',
        (run_id,)).fetchone()
    assert status=='COMPLETE' and rows_read==rows_inserted==loaded
    assert source_qty==target_qty==quantity and source_value==target_value==value
    assert manifest['cursor_before']==cursor_before and min(trade_ids)>cursor_before and manifest['target_rows']==loaded
    assert conn.execute('select count(*) from warehouse.dim_product where product_id=%s',(product_id,)).fetchone()[0]==prior_dimension_count+1
    assert conn.execute('select count(*) from warehouse.dim_product where product_id=%s and is_current',(product_id,)).fetchone()[0]==1
    assert conn.execute('select count(*) from warehouse.dim_product where product_id=%s and not is_current',(product_id,)).fetchone()[0]==prior_dimension_count
    revised_name=original_name+' revised '+token[:8]
    assert conn.execute("""select count(*) from warehouse.fact_trade f
        join warehouse.dim_product d on d.product_key=f.product_key
        where f.trade_id=any(%s) and d.name=%s and d.is_current""",(trade_ids,revised_name)).fetchone()[0]==2
    assert set(row[0] for row in conn.execute('select trade_id from warehouse.fact_trade where trade_id=any(%s)',(trade_ids,)).fetchall())==set(trade_ids[:2])
    assert conn.execute('select last_trade_id from warehouse.etl_watermarks where pipeline_name=%s',('trade_fact',)).fetchone()[0]==last_id

    # A second batch in the same transaction proves cursor advancement and temp-table cleanup.
    next_batch=conn.execute('select * from warehouse.load_trade_batch(%s)',(2,)).fetchone()
    assert next_batch[1]==2 and next_batch[2]>last_id
    assert set(row[0] for row in conn.execute('select trade_id from warehouse.fact_trade where trade_id=any(%s)',(trade_ids,)).fetchall())==set(trade_ids)
    conn.execute("update warehouse.etl_watermarks set last_trade_id=%s where pipeline_name='trade_fact'",(cursor_before,))
    replay=conn.execute('select * from warehouse.load_trade_batch(%s)',(4,)).fetchone()
    assert replay[1]==4 and replay[2]==next_batch[2]
    assert conn.execute('select count(*) from warehouse.fact_trade where trade_id=any(%s)',(trade_ids,)).fetchone()[0]==4
    assert conn.execute("""select count(*) from warehouse.fact_trade f
        join warehouse.dim_product d on d.product_key=f.product_key
        where f.trade_id=any(%s) and d.name=%s and d.is_current""",(trade_ids,revised_name)).fetchone()[0]==4

def test_invoice_payment_bank_reconciliation_preserves_discrepancies(conn):
    wrong_isolation=psycopg.connect(os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1))
    try:
        with pytest.raises(psycopg.errors.ActiveSqlTransaction):
            wrong_isolation.execute('select reconciliation.run_payment_bank_checks(%s)',('WRONG-ISOLATION-'+uuid.uuid4().hex,))
    finally:
        wrong_isolation.rollback()
        wrong_isolation.close()
    conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
    token=uuid.uuid4().hex
    trade_id=conn.execute("select id from trading.trades where trade_ref='T-1001'").fetchone()[0]
    cases=[('GOOD','USD',100,'GOOD',None),('DELTA','USD',90,'DELTA',None),
           ('FX','EUR',110,'FX',None),('OVER','USD',150,'OVER',None),
           ('COMBINED_A','USD',40,'COMBINED',None),('COMBINED_B','USD',60,'COMBINED',None),
           ('MIXED_A','USD',20,'MIXED',None),('MIXED_B','EUR',30,'MIXED',None),
           ('PARTIAL_A','USD',50,'PARTIAL-A','PARTIAL-INVOICE'),
           ('PARTIAL_B','USD',50,'PARTIAL-B','PARTIAL-INVOICE')]
    payment_ids={}
    invoice_ids={}
    for suffix,payment_currency,payment_amount,reference_suffix,invoice_group in cases:
        if invoice_group and invoice_group in invoice_ids:
            invoice_id=invoice_ids[invoice_group]
        else:
            invoice_id=conn.execute("""insert into finance.invoices
                (invoice_no,trade_id,issued_at,quantity,unit_price,adjustment,currency)
                values (%s,%s,'2026-12-01T00:00:00Z',10,10,0,'USD') returning id""",
                (f'ETL-{token}-{suffix}',trade_id)).fetchone()[0]
            if invoice_group:
                invoice_ids[invoice_group]=invoice_id
        payment_id=conn.execute("""insert into finance.payments
            (payment_ref,invoice_id,paid_at,amount,currency,external_reference)
            values (%s,%s,'2026-12-02T00:00:00Z',%s,%s,%s) returning id""",
            (f'PAY-{token}-{suffix}',invoice_id,payment_amount,payment_currency,
             f'{token}-{reference_suffix}')).fetchone()[0]
        payment_ids[suffix]=payment_id
        if suffix in ('GOOD','DELTA','COMBINED_A','MIXED_A','PARTIAL_A','PARTIAL_B'):
            statement_amount={'GOOD':100,'DELTA':91,'COMBINED_A':100,'MIXED_A':50,'PARTIAL_A':50,'PARTIAL_B':50}[suffix]
            conn.execute("""insert into finance.bank_statements
                (bank_reference,booked_at,amount,currency,description)
                values (%s,'2026-12-03T00:00:00Z',%s,'USD',%s)""",
                (f'{token}-{reference_suffix}',statement_amount,suffix))
    conn.execute("""insert into finance.bank_statements
        (bank_reference,booked_at,amount,currency,description)
        values (%s,'2026-12-03T00:00:00Z',44,'USD','unlinked bank line')""",
        (f'{token}-BANK-ONLY',))

    run_ref=f'PAYBANK-{token}'
    run_id=conn.execute('select reconciliation.run_payment_bank_checks(%s)',(run_ref,)).fetchone()[0]
    status,control_total,manifest=conn.execute(
        'select status,control_total,input_manifest from reconciliation.runs where run_id=%s',(run_id,)).fetchone()
    matches=conn.execute("""select source_type,source_id,target_id,match_type,evidence
        from reconciliation.matches where run_id=%s""",(run_id,)).fetchall()
    total_matches=len(matches)
    test_matches=[row for row in matches if any(isinstance(value,str) and token in value
                                                 for value in row[4].values())]
    assert status=='COMPLETE' and control_total==len(matches) and len(test_matches)==12
    assert manifest['isolation']=='repeatable read'
    assert manifest['confirmed_matches']>=3 and manifest['candidate_matches']>=5
    assert manifest['unresolved_exceptions']>=4
    assert any(row[0]=='PAYMENT_BANK_EXACT_MATCH' and row[1]==str(payment_ids['GOOD']) and row[3]=='CONFIRMED' for row in test_matches)
    assert any(row[0]=='PAYMENT_BANK_REFERENCE_DISCREPANCY' and row[1]==str(payment_ids['DELTA']) and row[3]=='CANDIDATE' and row[4]['amount_delta']==1 for row in test_matches)
    grouped=next(row for row in test_matches if row[0]=='PAYMENT_BANK_REFERENCE_DISCREPANCY' and row[4].get('payment_count')==2)
    assert grouped[3]=='CANDIDATE' and grouped[4]['payment_total']==100 and grouped[4]['amount_delta']==0 and grouped[4]['requires_group_allocation_review']
    mixed=next(row for row in test_matches if row[0]=='PAYMENT_BANK_REFERENCE_DISCREPANCY' and row[4].get('external_reference')==f'{token}-MIXED')
    assert mixed[3]=='CANDIDATE' and mixed[4]['payment_currency_count']==2 and mixed[4]['payment_total'] is None and mixed[4]['amount_delta'] is None
    assert sum(row[0]=='PAYMENT_BANK_EXACT_MATCH' and row[1] in {str(payment_ids['PARTIAL_A']),str(payment_ids['PARTIAL_B'])} for row in test_matches)==2
    assert any(row[0]=='PAYMENT_INVOICE_CURRENCY_MISMATCH' and row[1]==str(payment_ids['FX']) for row in test_matches)
    assert any(row[0]=='INVOICE_OVERPAID' and row[4]['same_currency_paid']==150 for row in test_matches)
    assert conn.execute('select reconciliation.run_payment_bank_checks(%s)',(run_ref,)).fetchone()[0]==run_id
    assert conn.execute('select count(*) from reconciliation.matches where run_id=%s',(run_id,)).fetchone()[0]==total_matches
