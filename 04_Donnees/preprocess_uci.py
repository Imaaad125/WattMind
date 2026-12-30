"""Reproduce the archived hourly UCI table from the original ZIP."""
import zipfile,hashlib
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path)
parser.add_argument('uci_zip',type=Path)
args=parser.parse_args()
root,path=args.out,args.uci_zip
if hashlib.sha256(path.read_bytes()).hexdigest()!='9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff':
    raise ValueError('Unexpected UCI archive digest')
root.mkdir(parents=True,exist_ok=False)
with zipfile.ZipFile(path) as z, z.open('household_power_consumption.txt') as f:
    data=pd.read_csv(f,sep=';',usecols=['Date','Time','Global_active_power'],na_values=['?'])
data.index=pd.to_datetime(data.Date+' '+data.Time,format='%d/%m/%Y %H:%M:%S')
assert data.index.is_unique and data.index.is_monotonic_increasing
hour=data.Global_active_power.resample('h').sum(min_count=60)*1000/60
print('Minute rows',len(data),'| missing power',data.Global_active_power.isna().sum(),'| incomplete hours',hour.isna().sum())
h=hour.to_frame('Wh')
h['hour']=h.index.hour
h['weekday']=h.index.dayofweek
h['month']=h.index.month
for lag in [1,2,3,24,48,168]:h['lag'+str(lag)]=hour.shift(lag)
h=h.dropna()
h['split']=np.where(h.index.year<2009,'train',np.where(h.index.year==2009,'validation','test'))
h.to_csv(root/'uci_hourly.csv')
