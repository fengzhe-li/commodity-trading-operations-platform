"""Real PostgreSQL invariants; set TEST_DATABASE_URL to a disposable loaded database."""
import os,uuid
import psycopg
import pytest
pytestmark=pytest.mark.skipif(not os.getenv('TEST_DATABASE_URL'),reason='requires real disposable PostgreSQL')

@pytest.fixture
def conn():
    c=psycopg.connect(os.environ['TEST_DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1))
    with c.transaction():
        yield c
    c.close()

def test_schema_objects_and_engine_version(conn):
    version=conn.execute('select current_setting(\'server_version_num\')::int').fetchone()[0]
    assert version>=160000 and version<170000
    assert conn.execute("select count(*) from information_schema.schemata where schema_name in ('trading','inventory','finance','ledger','temporal','warehouse','support')").fetchone()[0]==7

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
        with pytest.raises(psycopg.errors.RaiseException):
            with conn.transaction(): conn.execute("update ledger.journal_entries set source_id='tampered' where entry_id=%s",(good,))

def test_duplicate_integration_key_is_rejected(conn):
    key='test-'+uuid.uuid4().hex
    with conn.transaction():
        conn.execute("insert into raw.integration_events(source,event_key,event_type,occurred_at,payload) values ('test',%s,'test',now(),'{}')",(key,))
        with pytest.raises(psycopg.errors.UniqueViolation):
            with conn.transaction(): conn.execute("insert into raw.integration_events(source,event_key,event_type,occurred_at,payload) values ('test',%s,'test',now(),'{}')",(key,))
