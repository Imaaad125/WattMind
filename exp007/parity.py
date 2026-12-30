"""Run from repository root using EXP007 dependencies."""
import subprocess,tempfile,sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,'jalon3')
from phase1_features import FIELDS,ordered_features
d=pd.read_csv('jalon3/experiments/EXP007/held_out.csv.gz')
features=[];records=[]
for _,g in d.groupby(['home','session'],sort=False):
    rows=g[list(FIELDS)].to_numpy(dtype=np.float32).astype(float)
    features.extend(ordered_features(rows))
    for i,row in enumerate(rows):records.append(f'{int(i==0)} '+' '.join(map(str,row)))
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'parity'
    subprocess.run(['g++','-std=c++17','-O2','-Ijalon3/edge','exp007/host.cpp','-o',str(exe)],check=True)
    raw=subprocess.check_output([str(exe)],input='\n'.join(records).encode())
got=np.frombuffer(raw,dtype=[('x','<f4',40),('p','<i4')])
assert len(got)==len(d)
assert np.array_equal(got['x'],np.array(features,dtype=np.float32))
assert np.array_equal(got['p'],d.expected)
print(f'PASS {len(d)} predictions and {len(d)*40} feature values; {len(features) and len(set(zip(d.home,d.session)))} session resets [M] host')
