"""Read-only first line support API. No arbitrary SQL or mutation endpoint is exposed."""
from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import os

app = FastAPI(title="Commodity Operations Support", version="0.1.0")
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)

@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "reachable"}
    except SQLAlchemyError as exc:
        raise HTTPException(503, "database unavailable") from exc

@app.get("/api/overview")
def overview():
    sql = text("""SELECT (SELECT count(*) FROM trades) trades,
      (SELECT count(*) FROM support_incidents WHERE status NOT IN ('CLOSED','RESOLVED')) open_incidents,
      (SELECT count(*) FROM processing_jobs WHERE status='FAILED') failed_jobs,
      (SELECT count(*) FROM v_invoice_balances WHERE outstanding<>0) invoices_with_balance""")
    with engine.connect() as conn:
        return dict(conn.execute(sql).mappings().one())

@app.get("/api/incidents")
def incidents():
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT incident_ref,title,severity,priority,status,owner,process,impact,opened_at FROM support_incidents ORDER BY opened_at DESC")).mappings().all()
        return [dict(row) for row in rows]

@app.get("/api/diagnostics/missing-invoices")
def missing_invoices():
    query = text("""SELECT t.trade_ref,c.contract_no,t.status FROM trades t JOIN contracts c ON c.id=t.contract_id
      WHERE t.status IN ('CONFIRMED','IN_TRANSIT','DELIVERED') AND NOT EXISTS(SELECT 1 FROM invoices i WHERE i.trade_id=t.id) ORDER BY t.trade_ref""")
    with engine.connect() as conn:
        return [dict(row) for row in conn.execute(query).mappings()]

@app.get('/api/trades/{trade_ref}')
def trade_detail(trade_ref: str):
    query=text('''SELECT t.trade_ref,t.status,t.booked_at,c.contract_no,c.side,c.quantity,c.unit,c.unit_price,c.currency,p.code product_code,cp.code counterparty_code
      FROM trading.trades t JOIN trading.contracts c ON c.id=t.contract_id JOIN reference.products p ON p.id=c.product_id JOIN reference.counterparties cp ON cp.id=c.counterparty_id WHERE t.trade_ref=:trade_ref''')
    with engine.connect() as conn:
        row=conn.execute(query,{'trade_ref':trade_ref}).mappings().first()
        if row is None: raise HTTPException(404,'trade not found')
        return dict(row)
