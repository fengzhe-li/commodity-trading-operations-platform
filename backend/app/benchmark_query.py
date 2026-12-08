"""Repeated plan comparison for one indexed trade lookup."""
import argparse,json,os,statistics
from datetime import datetime,timezone
from pathlib import Path
import psycopg

def summarize(conn,trade_ref,repetitions):
    contract_id=conn.execute('select contract_id from trading.trades where trade_ref=%s',(trade_ref,)).fetchone()[0]
    expected=conn.execute('select trade_ref from trading.trades where contract_id=%s',(contract_id,)).fetchall()
    plans=[]
    for _ in range(repetitions):
        raw=conn.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) SELECT trade_ref FROM trading.trades WHERE contract_id=%s',(contract_id,)).fetchone()[0][0]
        plans.append(raw)
    actual=conn.execute('select trade_ref from trading.trades where contract_id=%s',(contract_id,)).fetchall()
    assert actual==expected
    times=[p['Plan']['Actual Total Time'] for p in plans]
    return {'contract_id':contract_id,'plan_node_types':sorted(set(p['Plan']['Node Type'] for p in plans)),'actual_rows':plans[-1]['Plan']['Actual Rows'],'median_execution_ms':statistics.median(times),'runs_ms':times,'shared_hit_blocks':plans[-1]['Plan'].get('Shared Hit Blocks',0),'shared_read_blocks':plans[-1]['Plan'].get('Shared Read Blocks',0),'result_rows':len(actual)}

def main():
 p=argparse.ArgumentParser();p.add_argument('--database-url',default=os.environ['DATABASE_URL']);p.add_argument('--trade-ref',default='T-0000001');p.add_argument('--repetitions',type=int,default=7);p.add_argument('--out',type=Path,default=Path('docs/benchmarks/postgres16_arm64.json'));a=p.parse_args()
 url=a.database_url.replace('postgresql+psycopg://','postgresql://',1)
 with psycopg.connect(url) as c:
  version=c.execute('select version()').fetchone()[0];rows=c.execute('select count(*) from trading.trades').fetchone()[0]
  c.execute('analyze trading.trades')
  indexed=summarize(c,a.trade_ref,a.repetitions)
  c.execute('begin');c.execute('drop index trading.trades_contract_idx')
  unindexed=summarize(c,a.trade_ref,a.repetitions)
  c.rollback()
  restored=summarize(c,a.trade_ref,a.repetitions)
  assert restored['plan_node_types']==indexed['plan_node_types']
 result={'captured_at_utc':datetime.now(timezone.utc).isoformat(),'synthetic':True,'database_version':version,'trade_rows':rows,'repetitions_per_condition':a.repetitions,'cache_policy':'cache not controlled; repeated EXPLAIN ANALYZE with buffer reads reported','query':'SELECT trade_ref FROM trading.trades WHERE contract_id = selected_trade.contract_id','equivalent_result_rows':indexed['result_rows']==unindexed['result_rows'],'indexed':indexed,'without_index':unindexed,'index_restored_after_rollback':True,'restored_plan_node_types':restored['plan_node_types']}
 a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
