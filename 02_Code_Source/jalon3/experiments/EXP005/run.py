"""EXP005. Run from any directory. Outputs alongside this script."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DATA = ROOT / 'models/EXP002'
BASE = ['vrms_v','irms_a','power_w','temp_c']
NAMES = ['weighted','specialist','variation']


def save(name, value):
    (OUT/name).write_text(json.dumps(value, indent=2) + '\n')


def features(d):
    x = d[BASE].copy()
    groups = d.groupby(['home','session'], sort=False)
    assert groups.ts_utc.apply(lambda s: s.is_monotonic_increasing and s.is_unique).all()
    for col in ['power_w','temp_c','vrms_v','irms_a']:
        for n in (1,5,30) if col != 'irms_a' else (1,5):
            x[f'{col}_{n}'] = x[col] - groups[col].transform(lambda s: s.shift().rolling(n,min_periods=1).mean())
    # Hold the largest upward power/current step over three causal windows.
    for col in ['power_w','irms_a']:
        x[col+'_rise3'] = x[col+'_1'].groupby([d.home,d.session]).transform(lambda s:s.rolling(3,min_periods=1).max())
    return x.fillna(0).astype('float32')


def train(name, d, x):
    spike = d.event.eq('spike')
    weights = np.where(spike, 6 if name=='weighted' else 2, np.where(d.event.eq('overload'),2,1))
    cols = x.shape[1] if name=='variation' else 13
    rf = RandomForestClassifier(n_estimators=48,max_depth=8,min_samples_leaf=4,random_state=2303,n_jobs=1)
    rf.fit(x.iloc[:,:cols].values,d.anomaly,sample_weight=weights)
    forests = [rf.estimators_]
    if name=='specialist':
        tree = DecisionTreeClassifier(max_depth=4,min_samples_leaf=4,random_state=2303)
        tree.fit(x.values,spike,sample_weight=np.where(spike,8,1))
        forests.append([tree])
    return forests


def score(groups,x):
    return np.maximum.reduce([np.mean([t.predict_proba(x.values[:,:t.n_features_in_])[:,1] for t in group],axis=0) for group in groups])


def metrics(d,p):
    y=d.anomaly.values.astype(bool)
    tp=int((p&y).sum()); fp=int((p&~y).sum()); fn=int((~p&y).sum())
    return dict(tp=tp,fp=fp,fn=fn,tn=len(y)-tp-fp-fn,f1=2*tp/max(1,2*tp+fp+fn),
                precision=tp/max(1,tp+fp),recall=tp/max(1,tp+fn),
                overload=float(p[d.event=='overload'].mean()),spike=float(p[d.event=='spike'].mean()))


def rank(r):
    short=max(0,.95-r['overload'],.95-r['spike'],.9-r['f1'])
    return -short,r['f1']


d=pd.read_csv(DATA/'train.csv')
x=features(d)
sp=d.event.eq('spike')
runs=(sp.ne(sp.shift())|d.session.ne(d.session.shift())|d.home.ne(d.home.shift())).cumsum()
save('training_profile.json',dict(counts=d.event.value_counts().to_dict(),duration_windows=sp[sp].groupby(runs[sp]).size().value_counts().to_dict(),
    quantiles={k:x[d.event==k].quantile([.1,.5,.9]).to_dict() for k in d.event.unique()}))
oof=pd.DataFrame(d[['home','session','ts_utc','event','anomaly']])
best={}
grid=[]
for name in NAMES:
    s=np.zeros(len(d))
    for h in d.home.unique():
        held=d.home.eq(h)
        s[held]=score(train(name,d[~held],x[~held]),x[held])
    oof[name]=s
    rows=[dict(name=name,threshold=i/40,**metrics(d,s>=i/40)) for i in range(4,33)]
    grid.extend(rows)
    best[name]=max(rows,key=rank)
    print(name,best[name],flush=True)
chosen=max(best.values(),key=rank)
name=chosen['name']; cutoff=chosen['threshold']
groups=train(name,d,x)
joblib.dump(groups,OUT/'frozen.joblib',compress=3)
save('freeze.json',dict(selected=chosen,all_oof=best,features=list(x),sklearn=sklearn.__version__,
     seed=2303,fresh_seed=20261229,train_sha256=hashlib.sha256((DATA/'train.csv').read_bytes()).hexdigest()))
oof.to_csv(OUT/'oof.csv',index=False)
pd.DataFrame(grid).to_csv(OUT/'grid.csv',index=False)

# Freeze precedes loading either evaluation cohort. Generate a new random draw
# from the archived synthetic process, retaining the notebook's acquisition equations.
nb=json.loads((ROOT/'notebooks/WattMind_EXP002_Team13.ipynb').read_text(encoding='utf-8-sig'))
cell=''.join(nb['cells'][6]['source']).split('def check(data):')[0]
assert 'default_rng(82903)' in cell and 'for h in range(20)' in cell
cell=cell.replace('default_rng(82903)','default_rng(20261229)').replace('range(20)','range(100,110)')
env=dict(np=np,pd=pd,partition=lambda h:'fresh',start=lambda _:pd.Timestamp('2027-01-01',tz='UTC'))
exec(cell,env)
fresh=env['df']
fresh.to_csv(OUT/'fresh_synthetic.csv',index=False)

# Node payload is uint32: exact downward-rounded float32 split bits or Q16 leaf.
nodes=[]; roots=[]; ends=[]
for group in groups:
    for est in group:
        t=est.tree_; offset=len(nodes); roots.append(offset)
        for i,f in enumerate(t.feature):
            if f<0:
                prob=t.value[i,0,1]/t.value[i,0].sum()
                nodes.append((round(prob*65535),0,255))
            else:
                split=np.float32(t.threshold[i])
                if split>t.threshold[i]: split=np.nextafter(split,np.float32(-np.inf))
                nodes.append((int(split.view(np.uint32)),int(t.children_right[i]-i),int(f)))
    ends.append(len(roots))
blob=b''.join(struct.pack('<IHBx',*n) for n in nodes)
assert len(nodes)<65536
(OUT/'model.h').write_text('#pragma once\n#include <cstdint>\nstruct Node {uint32_t v;uint16_t right;uint8_t f,pad;};\nstatic_assert(sizeof(Node)==8);\nconstexpr Node nodes[]={\n'+''.join('{%du,%d,%d,0},\n'%n for n in nodes)+'};\nconstexpr uint16_t roots[]={'+','.join(map(str,roots))+'};\nconstexpr uint16_t ends[]={'+','.join(map(str,ends))+'};\nconstexpr double cutoff='+repr(cutoff)+';\n')
(OUT/'model.bin').write_bytes(blob+struct.pack('<'+'H'*(len(roots)+len(ends))+'d',*roots,*ends,cutoff))
subprocess.run(['g++','-std=c++17','-O2',str(OUT/'check.cpp'),'-o',str(OUT/'check')],check=True)


def pyquant(row):
    scores=[]; start=0
    for end in ends:
        total=0
        for i in roots[start:end]:
            while True:
                bits,right,f=nodes[i]
                if f==255: break
                t=struct.unpack('<f',struct.pack('<I',bits))[0]
                i+=1 if row[f]<=t else right
            total+=bits
        scores.append(total/((end-start)*65535))
        start=end
    return max(scores)


result={}
valid=pd.read_csv(DATA/'validation.csv')
assert not(set(d.home)&set(valid.home) or set(fresh.home)&(set(d.home)|set(valid.home)))
for label,data in [('development',valid),('fresh_synthetic',fresh)]:
    z=features(data)
    full=score(groups,z)
    q=np.array([pyquant(r) for r in z.values])
    cpp=subprocess.run([str(OUT/'check')],input=z.to_csv(index=False,header=False,sep=' ').encode(),capture_output=True,check=True)
    c=np.fromstring(cpp.stdout,sep=' ')
    assert len(c)==len(q)
    result[label]=dict(rows=len(z),full=metrics(data,full>=cutoff),quantized=metrics(data,q>=cutoff),
        max_score_error=float(np.abs(full-q).max()),changed=int(((full>=cutoff)!=(q>=cutoff)).sum()),
        cpp_mismatches=int(((c>=cutoff)!=(q>=cutoff)).sum()),cpp_max_score_error=float(np.abs(c-q).max()))
    pred=data[['home','session','ts_utc','event','anomaly']].copy()
    pred=pred.assign(full_score=full,quantized_score=q,cpp_score=c)
    pred.to_csv(OUT/(label+'_scores.csv'),index=False)
result['model_bytes']=(OUT/'model.bin').stat().st_size
result['nodes']=len(nodes)
save('evaluation.json',result)
print(json.dumps(result),flush=True)
