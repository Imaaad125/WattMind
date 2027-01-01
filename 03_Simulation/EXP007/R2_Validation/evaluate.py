"""Frozen, window-aligned replay. Run from any directory using pandas/numpy."""
from pathlib import Path
import json, sys, hashlib
import numpy as np
import pandas as pd
from scenarios import stable
out=Path(__file__).resolve().parent
root=out.parents[2]
sys.path.insert(0,str(root/'jalon3'))
from exp007_inference import predict_history
from phase1_features import FIELDS
source=root/'jalon3/experiments/EXP007/held_out.csv.gz'
archived=pd.read_csv(source)
fresh=stable(731902,70000,48)
assert set(fresh.home).isdisjoint(archived.home)
episodes=[]
for cohort,data in [('archive',archived),('fresh',fresh)]:
    for (home,session),g in data.groupby(['home','session'],sort=False):
        records=g.to_dict('records')
        if cohort=='archive':
            ai=g.expected.to_numpy()
        else:
            ai=np.array([predict_history(records[max(0,i-32):i+1]) for i in range(len(g))])
        p=(g.vrms_v.to_numpy('float32')*g.irms_a.to_numpy('float32')*np.float32(.9))
        alarm=[]; active=False
        for power in p:
            if power>=1800: active=True
            elif power<1620: active=False
            alarm.append(active)
        for event in ['overload','spike']:
            mask=g.event.to_numpy()==event
            for start in np.flatnonzero(mask & ~np.r_[False,mask[:-1]]):
                end=start+1
                while end<len(g) and mask[end]: end+=1
                row=dict(cohort=cohort,home=home,session=session,event=event,start=start,duration=end-start,
                         power_w='|'.join('%.1f'%x for x in p[start:end]),alarm_active_before=bool(start and alarm[start-1]))
                for key,values in [('ai',ai),('alarm',alarm)]:
                    hits=np.flatnonzero(values[start:end])
                    row[key+'_window']=int(hits[0]+1) if len(hits) else None
                episodes.append(row)
df=pd.DataFrame(episodes)
df.to_csv(out/'episodes.csv',index=False)
problem=df[(df.cohort=='archive') & ~(df.ai_window<=2)]
problem.to_csv(out/'exceptions.csv',index=False)
summary=[]
for (cohort,event),g in df.groupby(['cohort','event']):
    for k in ['ai','alarm']:
        v=g[k+'_window']
        summary.append(dict(cohort=cohort,event=event,path=k,episodes=len(v),within_two=int((v<=2).sum()),missed=int(v.isna().sum()),late=int((v>2).sum()),max_detected=int(v.max())))
(out/'results.json').write_text(json.dumps(dict(seed=731902,fresh_windows=len(fresh),archive_windows=len(archived),model_sha256=hashlib.sha256((root/'jalon3/edge/exp007.bin').read_bytes()).hexdigest(),results=summary),indent=2)+'\n')
pd.DataFrame(summary).set_index(['cohort','event','path'])[['within_two','late','missed']].plot.bar(stacked=True,ylabel='Episodes',figsize=(9,5)).figure.savefig(out/'episodes.png',bbox_inches='tight')
print(pd.DataFrame(summary).to_string(index=False))
