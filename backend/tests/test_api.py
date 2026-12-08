from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)

def test_live_health_and_dashboard_queries():
    assert client.get('/health').json()=={'status':'ok','database':'reachable'}
    overview=client.get('/api/overview')
    assert overview.status_code==200
    body=overview.json()
    assert body['trades']>=2 and body['open_incidents']>=1 and body['failed_jobs']>=1

def test_missing_invoice_api_returns_authoritative_row():
    response=client.get('/api/diagnostics/missing-invoices')
    assert response.status_code==200
    assert any(row['trade_ref']=='T-1002' for row in response.json())

def test_no_arbitrary_sql_endpoint():
    paths={route.path for route in app.routes}
    assert not any('execute' in p or p.endswith('/query') for p in paths)
