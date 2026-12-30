"""Verify complete ordered ESP32 serial output against frozen reference and labels."""
import csv,json,re,statistics,sys
from pathlib import Path
here=Path(__file__).resolve().parent
log=Path(sys.argv[1]).read_text()
assert 'EXP005_DONE,min_heap=' in log
rows=re.findall(r'EXP005,(\d+),(\d+),(\d+),([01]),(\d+)',log)
with (here.parents[1]/'EXP005/fresh_synthetic_scores.csv').open() as f: gold=list(csv.DictReader(f))
assert len(rows)==len(gold)==10000
tp=fp=fn=pydiff=cppdiff=0
hits={'overload':[0,0],'spike':[0,0]}
times=[]
for i,(r,g) in enumerate(zip(rows,gold)):
    seq,home,session,p,us=map(int,r)
    assert (seq,home,session)==(i,int(g['home']),int(g['session']))
    pydiff+=p!=(float(g['quantized_score'])>=.375)
    cppdiff+=p!=(float(g['cpp_score'])>=.375)
    y=int(g['anomaly']);tp+=p*y;fp+=p*(1-y);fn+=(1-p)*y
    if g['event'] in hits:
        pair=hits[g['event']];pair[0]+=p;pair[1]+=1
    times.append(us)
print(json.dumps(dict(rows=len(rows),python_differences=pydiff,cpp_differences=cppdiff,
    f1=2*tp/(2*tp+fp+fn),event_hits_and_totals=hits,mean_us=statistics.mean(times),
    sample_sd_us=statistics.stdev(times)),indent=2))
sys.exit(int(bool(pydiff or cppdiff)))
