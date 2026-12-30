"""Serialize frozen EXP005 raw inputs in their original order, without running inference."""
import csv
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
exp=here.parents[1]/'EXP005'
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
raw=exp/'fresh_synthetic.csv'
scores=exp/'fresh_synthetic_scores.csv'
rows=read(raw); ref=read(scores)
threshold=json.loads((exp/'freeze.json').read_text())['selected']['threshold']
assert threshold==.375 and len(rows)==len(ref)==10000
assert digest(exp/'model.h')==digest(here.parent/'exp005_replay/model.h')
items=[]
for row,gold in zip(rows,ref):
    assert all(row[k]==gold[k] for k in ('home','session','ts_utc','anomaly','event'))
    features=','.join(float(row[k]).hex()+'f' for k in ('vrms_v','irms_a','power_w','temp_c'))
    items.append('{%s,%s,{%s}},' % (row['home'],row['session'],features))
(here/'main/inputs.inc').write_text('\n'.join(items)+'\n')
(here/'inputs.json').write_text(json.dumps(dict(rows=len(rows),households=len({r['home'] for r in rows}),
    threshold=threshold,sha256={p.name:digest(p) for p in [raw,scores,exp/'model.bin',exp/'model.h',here/'main/inputs.inc']}),indent=2)+'\n')
