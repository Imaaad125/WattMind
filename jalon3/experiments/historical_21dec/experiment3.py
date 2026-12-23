"""Reproducible follow-up. Use the EXP-002 train, validation and test files."""
import numpy as np,pandas as pd,sys
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_recall_fscore_support
from ai import predict
src=Path(sys.argv[1])
def dataset(name):
    d=pd.read_csv(src/(name+'.csv'))
    x=d[['vrms_v','irms_a','power_w','temp_c']].copy()
    for k in ['power_w','temp_c','vrms_v']:
        g=d.groupby('session')[k]
        x[k+'_delta']=g.diff().fillna(0)
        for t in (5,30):
            mean=g.transform(lambda z:z.shift().rolling(t,min_periods=1).mean())
            x[k+'_change'+str(t)]=(x[k]-mean).fillna(0)
    return d,x
train,X=dataset('train')
valid,V=dataset('validation')
test,T=dataset('test')
def metrics(d,p):
    pr,re,f,_=precision_recall_fscore_support(d.anomaly,p,average='binary',zero_division=0)
    return np.array([pr,re,f,*[p[d.event==k].mean() for k in ('overload','spike','normal')]])
assert not set(train.home)&set(test.home)
candidates=[]
for depth in (5,8,12):
    m=RandomForestClassifier(n_estimators=48,max_depth=depth,min_samples_leaf=4,n_jobs=2,random_state=2303).fit(X,train.anomaly)
    v=m.predict_proba(V)[:,1]
    for c in np.arange(.1,.81,.025):
        pr,re,f,o,s,fp=metrics(valid,v>=c)
        candidates.append(((min(o,s)>=.95,f if min(o,s)>=.95 else f-2*(.95-min(o,s))),depth,c,m))
_,depth,c,m=max(candidates,key=lambda z:z[0])
print('Validation selection',depth,c,metrics(valid,m.predict_proba(V)[:,1]>=c))
p=m.predict_proba(T)[:,1]>=c
old=np.array([predict(d) for d in test.to_dict('records')])
print('precision recall F1 overload_recall spike_recall false_positive_rate')
print('EXP002',metrics(test,old))
print('EXP003',metrics(test,p))
import json
def export(t):
    t=t.tree_
    return [[int(t.feature[j]),float(t.threshold[j]),int(t.children_left[j]),int(t.children_right[j]),float(t.value[j,0,1]/t.value[j,0].sum())] for j in range(t.node_count)]
json.dump(dict(features=list(X),threshold=c,trees=[export(t) for t in m.estimators_]),open('temporal.json','w'))
