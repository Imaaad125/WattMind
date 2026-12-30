"""Reproduce EXP007 with the archived synthetic generator. No historical test input."""
import hashlib,json,sys,struct
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support
out=Path(__file__).resolve().parent
root=out.parents[1]
sys.path.insert(0,str(root))
from phase1_features import FIELDS,ordered_features

def synthetic(seed,lo,count):
    source=json.loads((root/'notebooks/WattMind_EXP002_Team13.ipynb').read_text(encoding='utf-8-sig'))
    cell=''.join(source['cells'][6]['source']).split('def check(data):')[0]
    assert 'range(20)' in cell and 'default_rng(82903)' in cell
    env=dict(np=np,pd=pd,partition=lambda _: 'synthetic',start=lambda _:pd.Timestamp('2027-04-01',tz='UTC'))
    exec(cell.replace('range(20)',f'range({lo},{lo+count})').replace('default_rng(82903)',f'default_rng({seed})'),env)
    return env['df']

def xy(d):
    return np.vstack([list(ordered_features(g[list(FIELDS)].to_numpy(dtype='float32').astype(float))) for _,g in d.groupby(['home','session'],sort=False)]).astype('float32')

def metrics(d,p):
    pr,re,f,_=precision_recall_fscore_support(d.anomaly,p,average='binary',zero_division=0)
    return dict(n=len(d),precision=pr,recall=re,f1=f,overload=p[d.event=='overload'].mean(),spike=p[d.event=='spike'].mean(),matrix=confusion_matrix(d.anomaly,p).tolist())

def save(name,d):
    (out/name).write_text(json.dumps(d,indent=2)+'\n')

def rank(m):
    return min(0,m['f1']-.90,m['overload']-.95,m['spike']-.95),m['f1']

from scenarios import stable
train=pd.concat([pd.read_csv(root/'models/EXP002/train.csv'),synthetic(749101,1000,22),stable(749111,3000,32)],ignore_index=True)
val=pd.concat([synthetic(749102,1100,12),stable(749112,4000,15)],ignore_index=True)
assert set(train.home).isdisjoint(val.home)
x,v=xy(train),xy(val)
best=None
results=[]
for depth,trees in [(3,40),(4,60)]:
    model=GradientBoostingClassifier(n_estimators=trees,max_depth=depth,min_samples_leaf=10,random_state=731,subsample=.8)
    model.fit(x,train.anomaly,sample_weight=np.where(train.event.isin(['overload','spike']),4.,1.))
    scores=model.decision_function(v)
    for cutoff in [-1.,-.5,0.,.5,1.]:
        record=dict(depth=depth,trees=trees,cutoff=cutoff,**metrics(val,scores>=cutoff))
        results.append(record)
        if best is None or rank(record)>rank(best[0]):best=(record,model)
record,model=best
nodes=[];roots=[]
for tree in model.estimators_.ravel():
    t=tree.tree_;roots.append(len(nodes))
    for i,f in enumerate(t.feature):
        leaf=f<0
        value=np.float32(model.learning_rate*t.value[i,0,0] if leaf else t.threshold[i])
        if not leaf and value>t.threshold[i]:value=np.nextafter(value,np.float32(-np.inf))
        nodes.append((float(value),0 if leaf else int(t.children_right[i]-i),255 if leaf else int(f)))
bias=float(model._raw_predict_init(x[:1])[0,0])-record['cutoff']
blob=struct.pack('<HHd',len(nodes),len(roots),bias)+struct.pack('<'+'H'*len(roots),*roots)+b''.join(struct.pack('<fHBx',*n) for n in nodes)
assert len(blob)<=100000
(root/'edge/exp007.bin').write_bytes(blob)
(root/'edge/exp007_model.h').write_text('#pragma once\n#include <stdint.h>\nnamespace exp007 {\nstruct Node {float v; uint16_t right; uint8_t f,pad;};\nstatic_assert(sizeof(Node)==8,"node layout");\nconstexpr double bias='+repr(bias)+';\nconstexpr uint16_t roots[]={'+','.join(map(str,roots))+'};\nconstexpr Node nodes[]={\n'+''.join('{%.12eF,%d,%d,0},\n'%n for n in nodes)+'};\n}\n')
save('freeze.json',dict(selected=record,candidates=results,bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest(),train_seed=749101,validation_seed=749102,test_seed=749103))
fresh=pd.concat([synthetic(749103,1200,20),stable(749113,5000,24)],ignore_index=True)
assert set(fresh.home).isdisjoint(set(train.home)|set(val.home))
z=xy(fresh)
from exp007_inference import decision
full=model.decision_function(z)>=record['cutoff']
export=np.array([decision(row) for row in z])
result=dict(full=metrics(fresh,full),exported=metrics(fresh,export),changed=int(np.sum(full!=export)))
save('held_out.json',result)
fresh.assign(expected=export.astype(int)).to_csv(out/'held_out.csv.gz',index=False)
print(json.dumps(result),flush=True)
