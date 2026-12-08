"""Apply ordered PostgreSQL bootstrap SQL files to an empty demo database."""
import argparse, os
from pathlib import Path
import psycopg
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(); p.add_argument('--seed',action='store_true'); args=p.parse_args()
url=os.environ['DATABASE_URL'].replace('postgresql+psycopg://','postgresql://',1)
with psycopg.connect(url) as conn:
    for path in sorted((ROOT/'sql'/'schema').glob('*.sql')):
        conn.execute(path.read_text())
        print(f'applied {path.relative_to(ROOT)}')
    if args.seed:
        conn.execute((ROOT/'sql'/'seed'/'seed.sql').read_text())
        print('loaded sql/seed/seed.sql')
        fault=(ROOT/'sql'/'incidents'/'001_fault_fixtures.sql')
        conn.execute(fault.read_text())
        print('loaded sql/incidents/001_fault_fixtures.sql')
