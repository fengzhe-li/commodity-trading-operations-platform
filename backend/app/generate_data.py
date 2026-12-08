"""Deterministic, streaming synthetic fixture generator and independent expected results."""
import argparse,csv,hashlib,json,random
from decimal import Decimal
from pathlib import Path

def generate(size:str,seed:int,out:Path,rows:int|None=None):
    n=rows if rows is not None else {'small':20,'medium':2000,'large':50000}[size]
    if n<1: raise ValueError('rows must be positive')
    label=str(n) if rows is not None else size
    rng=random.Random(seed);out.mkdir(parents=True,exist_ok=True)
    file=out/f'{label}-trades.csv';missing=[];delivered_total=Decimal('0')
    with file.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['trade_ref','qty','price','invoice_present','delivered']);writer.writeheader()
        for i in range(1,n+1):
            qty=round(rng.uniform(100,10000),3);price=round(rng.uniform(40,130),6);invoice_present=i%17!=0;delivered=round(qty*rng.choice([0.5,0.75,1]),3)
            trade_ref=f'T-{i:07d}'
            writer.writerow({'trade_ref':trade_ref,'qty':qty,'price':price,'invoice_present':invoice_present,'delivered':delivered})
            if not invoice_present:missing.append(trade_ref)
            delivered_total+=Decimal(str(delivered))
    expected={'missing_invoice_refs':missing,'trade_count':n,'delivered_quantity':float(delivered_total.quantize(Decimal('0.001')))}
    (out/f'{label}-expected.json').write_text(json.dumps(expected,indent=2)+'\n')
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    manifest={'seed':seed,'size':label,'trade_rows':n,'sha256':digest,'expected_results':'independent Decimal aggregate and generated-key set','synthetic':True}
    (out/f'{label}-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--size',choices=['small','medium','large'],default='small');p.add_argument('--rows',type=int);p.add_argument('--seed',type=int,default=20261207);p.add_argument('--out',type=Path,default=Path('data'));a=p.parse_args();print(json.dumps(generate(a.size,a.seed,a.out,a.rows),indent=2))
