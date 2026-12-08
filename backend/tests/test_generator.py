import json
from pathlib import Path
from backend.app.generate_data import generate

def test_generator_is_deterministic_and_expected_is_separate(tmp_path: Path):
    a=generate('small',123,tmp_path/'a'); b=generate('small',123,tmp_path/'b')
    assert a['sha256']==b['sha256']
    assert (tmp_path/'a/small-trades.csv').read_bytes()==(tmp_path/'b/small-trades.csv').read_bytes()
    expected=json.loads((tmp_path/'a/small-expected.json').read_text())
    assert expected['trade_count']==20
    assert expected['missing_invoice_refs']

def test_different_seed_changes_hash(tmp_path: Path):
    a=generate('small',1,tmp_path/'a'); b=generate('small',2,tmp_path/'b')
    assert a['sha256']!=b['sha256']
