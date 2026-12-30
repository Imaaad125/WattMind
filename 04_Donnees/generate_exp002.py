"""Team 13 notebook, original generator; writes to a new directory."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path)
parser.add_argument("--fresh",action="store_true",help="generate the post-freeze EXP005 synthetic cohort")
args=parser.parse_args()
root=args.out
root.mkdir(parents=True,exist_ok=False)
splits=['train','validation','test']
def partition(h):
    return splits[0 if h<14 else 1 if h<17 else 2]
def start(s):
    return pd.Timestamp('2026-01-01',tz='UTC')+pd.Timedelta(days=15*splits.index(s))
rng=np.random.default_rng(20261229 if args.fresh else 82903)
rows=[]
for h in (range(100,110) if args.fresh else range(20)):
    split="fresh" if args.fresh else partition(h)
    base=rng.uniform(180,620)
    for session in range(5):
        n=200
        x=np.arange(n)
        load=base+np.zeros(n)
        for _ in range(6):
            j=int(rng.integers(0,180))
            load[j:j+rng.integers(8,42)]+=rng.uniform(80,720)
        load=np.minimum(load,1660)
        if rng.random()<.6: load[3:19]+=rng.uniform(800,1650)
        voltage=rng.normal(229,4,n)
        temp=rng.uniform(19,34)+np.repeat(rng.normal(0,.25,80),3)[:n]
        event=np.full(n,'normal',dtype='<U12')
        # Schedule states before computing measurements. Labels are injected causes.
        for j,kind in zip([32,93,156],rng.choice(['overload','spike','sag','heat'],3,replace=False)):
            a=j+int(rng.integers(-6,7))
            sl=slice(a,a+int(rng.integers(1,4) if kind=='spike' else rng.integers(12,32)))
            event[sl]=kind
            if kind=='overload': load[sl]=rng.uniform(1600,3860)
            if kind=='spike': load[sl]+=rng.uniform(900,2600)
            if kind=='sag': voltage[sl]-=rng.uniform(7,39)
            if kind=='heat': temp[sl]+=rng.uniform(6,24)
        v=np.round(np.clip(voltage,0,260)*4095/260)*260/4095
        i=np.round(np.clip((load+rng.normal(0,42,n))/(.9*v),0,20)*4095/20)*20/4095
        p=.9*v*i
        rows.append(pd.DataFrame(dict(split=split,home=h+100,session=h*5+session,
           ts_utc=pd.date_range((pd.Timestamp("2027-01-01",tz="UTC") if args.fresh else start(split))+pd.Timedelta(days=90)+pd.Timedelta(days=2*session,hours=h%12),periods=n,freq='s'),
           vrms_v=v,irms_a=i,power_w=p,temp_c=temp,event=event,anomaly=(event!='normal').astype(int))))
df=pd.concat(rows,ignore_index=True)
if args.fresh:
    assert len(df)==10000 and df.home.nunique()==10
    df.to_csv(root/"fresh_synthetic.csv", index=False)
    raise SystemExit(0)
def check(data):
    for a,b in zip(splits,splits[1:]):
        left,right=data[data.split==a],data[data.split==b]
        assert left.ts_utc.max()<right.ts_utc.min() and set(left.home).isdisjoint(right.home)
    assert not data.isna().any().any()
check(df)
assert len(df)==20000 and not df.duplicated(['home','ts_utc']).any()
assert np.allclose(df.power_w,df.vrms_v*df.irms_a*.9)
assert list(df.groupby('split').size().reindex(splits))==[14000,3000,3000]
df.to_csv(root/'edge.csv',index=False)
for s in splits: df[df.split==s].to_csv(root/(s+'.csv'),index=False)
print(pd.crosstab(df.split,df.event).reindex(splits).to_string())
