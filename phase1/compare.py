"""Post-freeze comparison on the same households. Does not train or select models."""
import ast,json,sys,subprocess,tempfile
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support
root=Path(__file__).resolve().parents[1]/'jalon3'
sys.path.insert(0,str(root))
from ai import predict
from temporal import predict_window
from phase1_features import FIELDS
data=pd.read_csv(root/'experiments/EXP006/held_out.csv.gz')
exp=root/'experiments/EXP005'
# Reuse the archived feature function without executing its training entry point.
module=ast.parse((exp/'run.py').read_text())
node=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='features')
env={'BASE':list(FIELDS)}
exec(compile(ast.Module([node],type_ignores=[]),str(exp/'run.py'),'exec'),env)
features=env['features'](data)
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'check'
    subprocess.run(['g++','-O2','-std=c++17',str(exp/'check.cpp'),'-o',str(exe)],check=True)
    scores=np.fromstring(subprocess.check_output([str(exe)],input=features.to_csv(index=False,header=False,sep=' ').encode()),sep=' ')
threshold=json.loads((exp/'freeze.json').read_text())['selected']['threshold']
p2=[];p3=[]
for _,part in data.groupby(['home','session'],sort=False):
    stream=part[list(FIELDS)].to_dict('records')
    for i,r in enumerate(stream):
        p2.append(predict(r))
        p3.append(predict_window(stream[max(0,i-30):i+1])['anomaly'])
result={}
for name,pred in [('EXP002',p2),('EXP003',p3),('EXP005',scores>=threshold),('EXP006',data.expected)]:
    p=np.array(pred,dtype=bool)
    pr,re,f,_=precision_recall_fscore_support(data.anomaly,p,average='binary')
    result[name]=dict(n=len(p),precision=pr,recall=re,f1=f,matrix=confusion_matrix(data.anomaly,p).tolist(),events={event:[int(p[data.event==event].sum()),int((data.event==event).sum())] for event in ('overload','spike','sag','heat')})
print(json.dumps(result,indent=2))
