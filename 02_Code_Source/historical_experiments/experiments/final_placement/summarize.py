"""Regenerate tables and figures from saved rows; no network or retraining."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from ai import nodes,roots
def depth(i):
    l,r,f,*_=nodes[i]
    return 0 if f<0 else 1+max(depth(l),depth(r))

hist=ROOT/'evidence/historical_21dec/S123_20261221_182524'
df=pd.read_csv(HERE/'raw.csv')
live=pd.read_csv(hist/'live.csv')
assert all(len(g)==932 and list(g.seq)==list(live.id) and (g.decision==live.reference.values).all() for _,g in df.groupby('case'))
assert set(df.case)=={'S1','S2'}
def stats(x):
    return dict(n=len(x),mean=x.mean(),sd=x.std(ddof=1),median=x.median(),p95=x.quantile(.95),maximum=x.max())
records=[]
for case,g in df.groupby('case'):
    for k in ['pure_ms','decision_ready_ms','roundtrip_ms','outer_residual_ms']+(['http_ms','http_residual_ms'] if case=='S1' else []):
        records.append(dict(case=case,scope=k,evidence='M',**stats(g[k])))
records.append(dict(case='S3',scope='pure_ms',evidence='I',**stats(live.wokwi_ms)))
tab=pd.DataFrame(records)
tab.to_csv(HERE/'latencies.csv',index=False)
traffic=df.groupby('case')[['mqtt_up','mqtt_down','http_up','http_down']].sum()
traffic.to_csv(HERE/'body_bytes.csv')
t=pd.read_csv(hist/'test.csv'); labels=pd.read_csv(ROOT/'models/EXP002/test_predictions.csv')
keys=['vrms_v','irms_a','power_w','temp_c']
assert np.allclose(t[keys],labels[keys],rtol=0,atol=1e-10)
quality=[]
for name in ['docker','fog']:
    y=labels.anomaly; p=t[name]
    tp=int(((p==1)&(y==1)).sum()); tn=int(((p==0)&(y==0)).sum())
    fp=int(((p==1)&(y==0)).sum()); fn=int(((p==0)&(y==1)).sum())
    quality.append(dict(evaluator=name,n=len(y),tn=tn,fp=fp,fn=fn,tp=tp,accuracy=(tp+tn)/len(y),precision=tp/(tp+fp),recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn)))
pd.DataFrame(quality).to_csv(HERE/'quality.csv',index=False)
fig,axes=plt.subplots(1,2,figsize=(9,3.5),layout='constrained')
for ax,title,series in [(axes[0],'Inférence seule',[(case+' [M]',g.pure_ms) for case,g in df.groupby('case')]+[('S3 Wokwi [I]',live.wokwi_ms)]),
                        (axes[1],'Rejeu MQTT local, décision retournée',[(case+' [M]',g.roundtrip_ms) for case,g in df.groupby('case')])]:
    for name,x in series:
        ax.plot(np.sort(x),np.arange(1,len(x)+1)/len(x),label=name)
    ax.set_xscale('log');ax.set_xlabel('Latence (ms, échelle logarithmique)');ax.set_ylabel('Fraction cumulée');ax.set_title(title);ax.legend();ax.grid(alpha=.25)
fig.savefig(HERE/'latency.png',dpi=170)
fig,ax=plt.subplots(figsize=(6,3),layout='constrained')
(traffic*60/932).rename(columns={'mqtt_up':'MQTT aller','mqtt_down':'MQTT retour','http_up':'REST aller','http_down':'REST retour'}).plot.bar(stacked=True,rot=0,ax=ax)
ax.set_ylabel('Octets applicatifs/min à 1 Hz [E]');ax.set_xlabel('Rejeu local instrumenté');ax.legend(fontsize=8,ncol=2)
fig.savefig(HERE/'traffic.png',dpi=170)
print('Tree comparisons worst-case bound:',sum(depth(i) for i in roots))
