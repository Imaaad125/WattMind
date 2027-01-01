"""Offline verification, plots and tables; reads the saved experiment only."""
import hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

here=Path(__file__).resolve().parent
root=here.parents[2]
inputs=pd.read_csv(here/'inputs.csv').set_index('id')
calls=pd.read_csv(here/'host_calls.csv').set_index(['id','site'],verify_integrity=True)
rows=[];returns={};data={}
log=(here/'uart.log').read_text()
assert 'PLACEMENT_DONE' in log
for line in log.splitlines():
    if line.startswith('DATA,'):
        _,idx,h,v,i,p,t,edge,elapsed,acq,infer=line.split(',')
        idx=int(idx)
        assert idx not in data
        data[idx]=dict(history=int(h),vrms_v=float(v),irms_a=float(i),power_w=float(p),temp_c=float(t),s3=int(edge),s3_us=int(elapsed),adc_us=int(acq),infer_us=int(infer))
    elif line.startswith('RETURN,'):
        _,idx,site,decision,elapsed=line.split(',')
        key=(int(idx),int(site))
        assert key not in returns
        returns[key]=int(decision),int(elapsed)
assert set(data)==set(inputs.index) and set(returns)==set(calls.index)=={(idx,site) for idx in data for site in (1,2)}
frozen=pd.read_csv(root/'jalon3/experiments/EXP007/held_out.csv.gz')
frozen=frozen[(frozen.home==5000)&frozen.session.isin([1,2])].reset_index(drop=True)
for idx,meta in inputs.iterrows():
    d=data[idx];gold=frozen.iloc[idx-1]
    assert gold.event==meta.event and gold.anomaly==meta.label
    assert min((idx-1)%120+1,33)==d['history']
    assert abs(d['vrms_v']-gold.vrms_v)<.001 and abs(d['irms_a']-gold.irms_a)<.001
    assert abs(d['power_w']-gold.power_w)<.01 and abs(d['temp_c']-gold.temp_c)<.001
    for site in [1,2,3]:
        if site==3:
            pred,us=d['s3'],d['s3_us']
            call_ms=d['infer_us']/1000
        else:
            pred,us=returns[idx,site]
            call=calls.loc[(idx,site), :]
            assert pred==call.decision
            call_ms=call.call_ns/1e6
        assert us>=d['adc_us']>=900000
        rows.append(dict(id=idx,session=int(meta.session),event=meta.event,recovery=int(meta.recovery),label=int(meta.label),frozen_decision=int(gold.expected),site='S'+str(site),decision=pred,latency_ms=us/1000,acquisition_ms=d['adc_us']/1000,post_acquisition_ms=(us-d['adc_us'])/1000,call_ms=call_ms))
raw=pd.DataFrame(rows)
raw.to_csv(here/'matched.csv',index=False)
pivot=raw.pivot(index='id',columns='site',values='decision')
agreement=int((pivot.nunique(axis=1)==1).sum())
summary=[];events=[]
for site,g in raw.groupby('site'):
    g=g.reset_index(drop=True);p=g.decision.astype(bool);y=g.label.astype(bool)
    tp=int((p&y).sum());fp=int((p&~y).sum());fn=int((~p&y).sum());tn=int((~p&~y).sum())
    ev=g.event
    start=ev.ne(ev.shift())|g.session.ne(g.session.shift())
    for _,seg in g.groupby(start.cumsum()):
        if seg.event.iloc[0] not in ('spike','overload'):continue
        hits=seg[seg.decision==1]
        # Consecutive windows begin after previous returns. Actual episode delay
        # requires absolute device timestamps between acquisitions if detection
        # occurs after the first window. Do not infer those from a nominal 1 Hz.
        first=None if hits.empty else int(hits.id.iloc[0])
        first_id=int(seg.id.iloc[0])
        events.append(dict(site=site,session=int(seg.session.iloc[0]),event=seg.event.iloc[0],start_id=first_id,windows=len(seg),first_detected_id=first,first_window_detection_ms=float(hits.latency_ms.iloc[0]) if first==first_id else None))
    l=g.latency_ms
    summary.append(dict(site=site,n=len(g),mean_ms=l.mean(),sample_sd_ms=l.std(ddof=1),median_ms=l.median(),p95_ms=l.quantile(.95),max_ms=l.max(),all_decisions_over_2s=int((l>2000).sum()),true_detections_over_2s=int(((l>2000)&p&y).sum()),tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp),recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn),overload_recall=g[g.event=='overload'].decision.mean(),spike_recall=g[g.event=='spike'].decision.mean(),recovery_correct=int(((g.recovery==1)&~p).sum()),frozen_mismatch=int((g.decision!=g.frozen_decision).sum())))
s=pd.DataFrame(summary).set_index('site')
episodes=pd.DataFrame(events)
s['missed_episodes']=episodes.groupby('site').first_detected_id.apply(lambda x:x.isna().sum())
episodes.to_csv(here/'events.csv',index=False)
s.to_csv(here/'summary.csv')
payload=dict(clock='ESP32 QEMU esp_timer_get_time; all end-to-end timings [I]',percentile='linear empirical 0.95',matched=len(pivot),agreement=agreement,summary=json.loads(s.reset_index().to_json(orient='records',double_precision=12)),sha256={p:hashlib.sha256((here/p).read_bytes()).hexdigest() for p in ('inputs.csv','uart.log','host_calls.csv')})
(here/'summary.json').write_text(json.dumps(payload,indent=2)+'\n')
assert agreement==len(inputs) and not s.frozen_mismatch.any()
fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
for site,g in raw.groupby('site'):
    axes[0].plot(np.sort(g.latency_ms),np.arange(1,len(g)+1)/len(g),label=site)
axes[0].set(xlabel='Acquisition to decision at Edge (ms)',ylabel='Cumulative fraction',title='Controlled ESP32 QEMU replay [I]')
axes[0].legend()
for site,g in raw.groupby('site'):
    axes[1].plot(g.id,g.post_acquisition_ms,label=site,lw=1)
axes[1].set(xlabel='Matched sequence ID',ylabel='Post-acquisition latency (ms)',title='Processing, transport and return')
axes[1].legend()
fig.savefig(here/'placement.png',dpi=160)
print(s.round(4).to_string())
fig,ax=plt.subplots(figsize=(10,3),layout='constrained')
truth=raw[raw.site=='S3'].set_index('id').label
tracks=[('Reference',truth)]+[(site,values) for site,values in pivot.items()]
for j,(label,values) in enumerate(tracks):
    selected=values.index[values.astype(bool)]
    ax.scatter(selected,[j]*len(selected),s=6,marker='s')
ax.axvline(120.5,ls='--',c='gray',lw=1)
ax.set(yticks=range(4),yticklabels=[label for label,_ in tracks],xlabel='Sequence ID (dashed line = session reset)',title='Positive decisions and reference labels · matched EXP007 windows',xlim=(0,241))
fig.savefig(here/'decisions.png',dpi=160)
