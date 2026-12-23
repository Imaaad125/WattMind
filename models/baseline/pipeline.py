# %% Setup
from pathlib import Path
import numpy as np, pandas as pd, sklearn, json, shutil, subprocess, joblib
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix, accuracy_score
import matplotlib.pyplot as plt
from threadpoolctl import threadpool_limits
threadpool_limits(1)
root=Path('WattMind_WP6')
root.mkdir(exist_ok=True)
seed=2302
rng=np.random.default_rng(seed)
splits=['train','validation','test']
def partition(h):
    return splits[0 if h<14 else 1 if h<17 else 2]
def start(s):
    return pd.Timestamp('2026-01-01',tz='UTC')+pd.Timedelta(days=15*splits.index(s))
print('scikit-learn',sklearn.__version__,'| seed',seed)
# %% Simulate five independent 200-second sessions per home
rows=[]
for h in range(20):
    split=partition(h)
    base=rng.uniform(180,620)
    for session in range(5):
        n=200
        x=np.arange(n)
        load=base+np.zeros(n)
        for _ in range(6):
            j=int(rng.integers(0,180))
            load[j:j+rng.integers(8,42)]+=rng.uniform(80,720)
        load=np.minimum(load,1660)
        voltage=rng.normal(229,2,n)
        temp=rng.uniform(20,31)+np.repeat(rng.normal(0,.25,80),3)[:n]
        event=np.full(n,'normal',dtype='<U12')
        # Schedule states before computing measurements. Labels are injected causes.
        for j,kind in zip([32,93,156],rng.choice(['overload','spike','sag','heat'],3,replace=False)):
            a=j+int(rng.integers(-6,7))
            sl=slice(a,a+int(rng.integers(1,4) if kind=='spike' else rng.integers(12,32)))
            event[sl]=kind
            if kind=='overload': load[sl]=rng.uniform(1830,3860)
            if kind=='spike': load[sl]+=rng.uniform(1500,2600)
            if kind=='sag': voltage[sl]-=rng.uniform(14,41)
            if kind=='heat': temp[sl]+=rng.uniform(10,26)
        v=np.round(np.clip(voltage,0,260)*4095/260)*260/4095
        i=np.round(np.clip((load+rng.normal(0,22,n))/(.9*v),0,20)*4095/20)*20/4095
        p=.9*v*i
        rows.append(pd.DataFrame(dict(split=split,home=h,session=h*5+session,
           ts_utc=pd.date_range(start(split)+pd.Timedelta(days=2*session,hours=h%12),periods=n,freq='s'),
           vrms_v=v,irms_a=i,power_w=p,temp_c=temp,event=event,anomaly=(event!='normal').astype(int))))
df=pd.concat(rows,ignore_index=True)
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
# %% Explore training data
train=df[df.split=='train']
print(train[['vrms_v','irms_a','power_w','temp_c']].describe().round(2).to_string())
fig,ax=plt.subplots(1,2,figsize=(11,3.5),layout='constrained')
sample=train[train.session==0]
ax[0].plot(sample.index,sample.power_w,color='#136e80')
ax[0].axhline(1800,ls='--',color='#bf4f21',label='1,800 W')
ax[0].set(xlabel='Seconds',ylabel='Power (W)',title='One simulated training session')
ax[0].legend()
train.event.value_counts().sort_values().plot.barh(ax=ax[1],color='#136e80')
ax[1].set(xlabel='Samples',ylabel='',title='Training labels')
fig.savefig(root/'eda.png',dpi=150)
plt.show()
# %% Fit the Edge model and choose a decision cutoff using validation only
features=['vrms_v','irms_a','power_w','temp_c']
def xy(s):
    z=df[df.split==s]
    return z[features].to_numpy(dtype=np.float32),z.anomaly.to_numpy()
X,y=xy('train')
V,vy=xy('validation')
forest=RandomForestClassifier(n_estimators=15,max_depth=5,min_samples_leaf=6,random_state=seed,n_jobs=1).fit(X,y)
joblib.dump(forest,root/'forest.joblib')
def f1(y,p):
    return precision_recall_fscore_support(y,p,average='binary',zero_division=0)[2]
scores=forest.predict_proba(V)[:,1]
cut=max(np.arange(.15,.86,.05),key=lambda c:f1(vy,scores>=c))
print('Validation cutoff',round(cut,2),'F1',round(f1(vy,scores>=cut),4))
# %% Compress inputs and tree thresholds to signed INT8, leaves to unsigned 8-bit probabilities
lo=np.array([0,0,0,-40],dtype='f')
hi=np.array([260,20,4680,80],dtype='f')
def q(X):
    return np.floor(np.clip((X-lo)*np.float32(255)/(hi-lo),0,255)+np.float32(.5)).astype(int)-128
nodes=[]
roots=[]
for estimator in forest.estimators_:
    t=estimator.tree_
    base=len(nodes)
    roots.append(base)
    for j in range(t.node_count):
        f=int(t.feature[j])
        if f<0:
            nodes.append([0,0,-1,0,int(round(255*t.value[j,0,1]/t.value[j,0].sum()))])
        else:
            threshold=int(np.floor((float(t.threshold[j])-float(lo[f]))*255/float(hi[f]-lo[f])))-128
            nodes.append([base+int(t.children_left[j]),base+int(t.children_right[j]),f,int(np.clip(threshold,-128,127)),0])
limit=int(np.ceil(cut*255*len(roots)))
def compact(X):
    a=np.array(nodes)
    values=q(X)
    total=np.zeros(len(X),dtype=int)
    for r in roots:
        idx=np.full(len(X),r)
        for _ in range(5):
            left,right,f,th,_=a[idx].T
            idx=np.where(f<0,idx,np.where(values[np.arange(len(X)),f]<=th,left,right))
        assert (a[idx,2]<0).all()
        total+=a[idx,4]
    return (total>=limit).astype(int)
assert len(nodes)<65536
header="""#pragma once
#include <stdint.h>
#include <math.h>
namespace wattmind {
struct Node { uint16_t left,right; int8_t feature,threshold; uint8_t prob; };
static const Node nodes[] = {
"""+',\n'.join('  {'+','.join(map(str,n))+'}' for n in nodes)+"""
};
static const uint16_t roots[]={"""+','.join(map(str,roots))+"""};
static inline int8_t encode(float x,float low,float high){
  float z=(x-low)*255.0f/(high-low);
  return (int8_t)((int)floorf(fminf(255.f,fmaxf(0.f,z))+0.5f)-128);
}
// Returns -1 for missing data. Keep the independent overload alert active.
static inline int predict(float v,float i,float p,float t){
  if(!isfinite(v)||!isfinite(i)||!isfinite(p)||!isfinite(t)) return -1;
  int8_t x[]={encode(v,0,260),encode(i,0,20),encode(p,0,4680),encode(t,-40,80)};
  unsigned sum=0;
  for(uint16_t idx:roots){
    while(nodes[idx].feature>=0){
      const Node& n=nodes[idx];
      idx=x[n.feature]<=n.threshold?n.left:n.right;
    }
    sum+=nodes[idx].prob;
  }
  return sum>="""+str(limit)+""";
}
}
"""
(root/'model_data.h').write_text(header)
print('Nodes',len(nodes),'| model array bytes assuming 8-byte nodes',8*len(nodes)+2*len(roots))
# %% Evaluate untouched sessions and reproduce the existing hysteresis rule
def hysteresis(z):
    out=[]
    for _,g in z.groupby('session',sort=False):
        state=False
        for p in g.power_w:
            state=p>=1800 or (state and p>=1620)
            out.append(int(state))
    return np.array(out)
T,ty=xy('test')
test=df[df.split=='test'].copy()
metrics=[]
for name,pred in [('rule',hysteresis(test)),('forest',forest.predict(T)),('compact',compact(T))]:
    test[name]=pred
    pr,rec,f,_=precision_recall_fscore_support(ty,pred,average='binary',zero_division=0)
    tn,fp,fn,tp=confusion_matrix(ty,pred).ravel()
    metrics.append(dict(model=name,accuracy=accuracy_score(ty,pred),precision=pr,recall=rec,f1=f,tn=tn,fp=fp,fn=fn,tp=tp))
m=pd.DataFrame(metrics).set_index('model')
print(m.round(4).to_string())
print('Accuracy loss in percentage points',round(100*(m.loc['forest','accuracy']-m.loc['compact','accuracy']),4))
rates=test.groupby('event')[['rule','forest','compact']].mean()
print('Positive rate by event (normal = false positive rate)\n',rates.round(4).to_string())
test.to_csv(root/'test_predictions.csv',index=False)
m.to_csv(root/'edge_metrics.csv')
rates.to_csv(root/'event_rates.csv')
# %% Compile and test the exported header on the host computer
(root/'check.cpp').write_text("""#include "model_data.h"
#include <cstdio>
int main(){
  using namespace wattmind;
  fprintf(stderr,"Host array bytes %zu\\n",sizeof(nodes)+sizeof(roots));
  float v,i,p,t;
  while(scanf("%f%f%f%f",&v,&i,&p,&t)==4) printf("%d\\n",predict(v,i,p,t));
}""")
if shutil.which('g++'):
    subprocess.run(['g++','-O2','-std=c++11','check.cpp','-o','check'],cwd=root,check=True)
    result=subprocess.run(['./check'],cwd=root,input=''.join(' '.join(map(str,row))+'\n' for row in T),text=True,capture_output=True,check=True)
    assert np.array_equal(np.fromstring(result.stdout,sep=' ',dtype=int),test.compact)
    print(result.stderr.strip(),'| C++ and Python compact predictions match on',len(T),'test rows')
    (root/'check').unlink()
else: print('Host parity check skipped. g++ unavailable.')
# %% Sensitivity check with overlapping states, never used for tuning
stress=T.copy()
noise=np.random.default_rng(420)
# Milder voltage dips, cool heating faults, warm normal homes and benign high loads
stress[:,0]+=noise.normal(0,4,len(T))
stress[:,3]+=noise.normal(0,4,len(T))
stress[test.event=='heat',3]-=6
stress[test.event=='sag',0]+=9
stress[test.event=='overload',1]*=.84
stress[(test.event=='normal') & (noise.random(len(T))<.08),1]+=7.5
stress[:,1]=stress[:,1].clip(0,20)
stress[:,2]=stress[:,0]*stress[:,1]*.9
stress_scores=pd.DataFrame([{'model':k,'stress_f1':f1(ty,p)} for k,p in [('forest',forest.predict(stress)),('compact',compact(stress))]])
print(stress_scores.round(4).to_string(index=False))
stress_scores.to_csv(root/'stress.csv',index=False)
# %% Independent hourly consumption series for the Fog, 14 days per home
# These are separate synthetic profiles, not aggregates of the short Edge sessions.
hourly=[]
for h in range(20):
    s=partition(h)
    ts=pd.date_range(start(s),periods=14*24,freq='h')
    hr=ts.hour.to_numpy()
    weekend=np.isin(ts.dayofweek,[4,5]).astype(int)
    scale=rng.uniform(.75,1.25)
    profile=190+470*np.exp(-((hr-8)/2.1)**2)+850*np.exp(-((hr-20)/2.7)**2)+weekend*230
    residual=0
    values=[]
    for level in profile:
        residual=.72*residual+rng.normal(0,50)
        values.append(max(65,scale*level+residual+rng.normal(0,25)+rng.binomial(1,.05)*350))
    g=pd.DataFrame(dict(home=h,split=s,ts_utc=ts,wh=values,hour=hr,weekend=weekend))
    for lag in [1,2,24,48]:
        g['lag'+str(lag)]=g.wh.shift(lag)
    hourly.append(g)
raw=pd.concat(hourly,ignore_index=True)
raw[['home','split','ts_utc','wh']].to_csv(root/'hourly.csv',index=False)
fog=raw.dropna().copy()
check(fog)
cols=['hour','weekend','lag1','lag2','lag24','lag48']
def part(s):
    g=fog[fog.split==s]
    return g[cols],g.wh
A,b=part('train')
B,c=part('validation')
D,e=part('test')
models=[GradientBoostingRegressor(n_estimators=n,max_depth=3,loss='huber',random_state=seed).fit(A,b) for n in [50,110]]
model=min(models,key=lambda m:np.mean(abs(c-m.predict(B))))
joblib.dump(model,root/'forecast.joblib')
print('Forecast horizon 1 hour | selected trees',model.n_estimators,'| test rows',len(e))
forecasts=fog[fog.split=='test'].copy()
summary=[]
for k,p in [('seasonal_naive',D.lag24),('gradient_boosting',model.predict(D))]:
    forecasts[k]=p
    summary.append(dict(model=k,MAE_Wh=np.mean(abs(e-p)),MAPE_percent=np.mean(abs((e-p)/e))*100))
fm=pd.DataFrame(summary)
print(fm.round(3).to_string(index=False))
fm.to_csv(root/'forecast_metrics.csv',index=False)
forecasts.to_csv(root/'forecast_predictions.csv',index=False)
fig,ax=plt.subplots(figsize=(10,3.6),layout='constrained')
for k,color in [('wh','#142945'),('seasonal_naive','#bb7650'),('gradient_boosting','#078270')]:
    ax.plot(forecasts[k].iloc[:72].to_numpy(),label=k,color=color)
ax.set(xlabel='Test hour',ylabel='Hourly energy (Wh)',title='First 72 rolling forecasts for held-out home 17')
ax.legend(ncol=3,fontsize=8)
fig.savefig(root/'forecast.png',dpi=150)
plt.show()
# %% Save the run
(root/'metadata.json').write_text(json.dumps(dict(seed=seed,sklearn=sklearn.__version__,numpy=np.__version__,pandas=pd.__version__,edge_features=features,cutoff=cut,fog_features=cols,integer_limit=limit,source='synthetic',version='wp6-v1'),indent=2))
shutil.make_archive('WattMind_results','zip',root)
print('Outputs saved in WattMind_results.zip')
