"""Evaluate frozen candidates and record per-transition delay at 1 Hz (synthetic)."""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd
out=Path(__file__).resolve().parent
root=out.parents[1];sys.path.insert(0,str(root))
from phase1_features import FIELDS,ordered_features
from phase1_inference import decision as old
from exp007_inference import decision as new
d=pd.read_csv(out/'held_out.csv.gz')
episodes=[]
for (home,session),part in d.groupby(['home','session'],sort=False):
    events=part.event.to_numpy()
    predictions=part.expected.to_numpy()
    for event in ('overload','spike'):
        mask=events==event
        starts=np.flatnonzero(mask & ~np.r_[False,mask[:-1]])
        for start in starts:
            end=start
            while end<len(mask) and mask[end]:end+=1
            hits=np.flatnonzero(predictions[start:end])
            episodes.append(dict(home=home,session=session,domain='stable' if home>=5000 else 'historical_generator',event=event,start=int(start),duration=end-start,first_positive_window=int(hits[0])+1 if len(hits) else None))
e=pd.DataFrame(episodes);e.to_csv(out/'episode_delay.csv',index=False)
stats={}
for key,g in e.groupby(['domain','event']):
    delays=g.first_positive_window
    stats['/'.join(key)]=dict(events=len(g),within_two=int((delays<=2).sum()),missed=int(delays.isna().sum()),max_detected=float(delays.max()))
train=pd.read_csv(root/'models/EXP002/train.csv')
result={'delay':stats,'original_training':{'max_overload_w':float(train.loc[train.event=='overload','power_w'].max()),'adjacent_identical_voltage_fraction':float(train.groupby(['home','session']).vrms_v.diff().eq(0).mean())},'bench':{}}
normal=[228.8,1.99,410.3,24.]
for w in [1800.,2200.,3000.,4117.7]:
    high=[228.8,min(20,w/(228.8*.9)),w,24.]
    for title,rows,start in [('cold',[high]*40,0),('step',[normal]*40+[high]*40,40),('spike',[normal]*40+[high]+[normal]*10,40)]:
        seq=np.array(rows,dtype=np.float32).astype(float)
        preds=np.array([[old(np.float32(x)),new(np.float32(x))] for x in ordered_features(seq)])
        result['bench'][f'{w}/{title}']={'EXP006':preds[:,0].astype(int).tolist(),'EXP007':preds[:,1].astype(int).tolist()}
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
# Switch one feature block at a time between the last negative and first
# positive EXP006 row. This probes a deterministic path, not causal attribution
# across all possible loads.
seq=np.asarray([normal]*40+[[228.8,20,4117.7,24]]*40,dtype=np.float32).astype(float)
vectors=list(ordered_features(seq))
a,b=np.float32(vectors[55]),np.float32(vectors[56])
blocks={}
for group,width in enumerate((1,4,16,32)):
    start=4+3*group
    x=a.copy();x[start:start+3]=b[start:start+3]
    blocks[str(width)]=int(old(x))
result['power_block_probe']={'window16':int(old(a)),'window17':int(old(b)),'one_block_swapped':blocks}
stable_rows=d[d.home>=5000].copy()
after=stable_rows.groupby(['home','session']).event.shift().isin(['spike','overload']) & stable_rows.event.eq('normal')
result['first_recovery_window']={'normal':int((stable_rows.loc[after,'expected']==0).sum()),'total':int(after.sum())}
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
