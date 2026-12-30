"""One post-freeze int8 comparator. Fit calibration only on historical training windows."""
import json,struct,sys
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.metrics import f1_score
out=Path(__file__).resolve().parent
root=out.parents[1]
sys.path.insert(0,str(root))
from phase1_features import FIELDS,ordered_features
from phase1_inference import model

def vectors(d):
    return np.vstack([list(ordered_features(g[list(FIELDS)].to_numpy(dtype=np.float32).astype(float))) for _,g in d.groupby(['home','session'],sort=False)]).astype(np.float32)
train=vectors(pd.read_csv(root/'models/EXP002/train.csv'))
lo=train.min(axis=0);step=np.maximum((train.max(axis=0)-lo)/255,np.finfo('float32').eps)
bias,roots,nodes=model()
leaf_scale=max(abs(v) for v,_,f in nodes if f==255)/127
# Signed int8 input values, thresholds and leaves. Children remain uint16.
def quant(v,i):return np.clip(np.rint((v-lo[i])/step[i]),0,255).astype('int16')-128
qnodes=[(int(np.rint(v/leaf_scale)) if f==255 else int(quant(v,f)),right,f) for v,right,f in nodes]
blob=struct.pack('<HHdd',len(nodes),len(roots),bias,leaf_scale)+lo.astype('<f4').tobytes()+step.astype('<f4').tobytes()+struct.pack('<'+'H'*len(roots),*roots)+b''.join(struct.pack('<bBH',v,f,right) for v,right,f in qnodes)
(out/'int8_candidate.bin').write_bytes(blob)
d=pd.read_csv(out/'held_out.csv.gz');x=vectors(d)
qx=np.clip(np.rint((x-lo)/step),0,255).astype('int16')-128
score=np.full(len(x),bias)
for start in roots:
    work=[(start,np.arange(len(x)))]
    while work:
        i,rows=work.pop();v,right,f=qnodes[i]
        if f==255:score[rows]+=v*leaf_scale
        else:
            left=qx[rows,f]<=v
            work.extend([(i+1,rows[left]),(i+right,rows[~left])])
p=score>=0
ref=d.expected.astype(bool)
acc=lambda y:float(np.mean(y==d.anomaly))
result=dict(rows=len(p),bytes=len(blob),source='training-only range calibration; frozen EXP006; single comparison; no threshold adjustment',changed=int((p!=ref).sum()),accuracy_float=acc(ref),accuracy_int8=acc(p),accuracy_loss_pp=100*(acc(ref)-acc(p)),f1_float=f1_score(d.anomaly,ref),f1_int8=f1_score(d.anomaly,p),overload=float(p[d.event=='overload'].mean()),spike=float(p[d.event=='spike'].mean()))
print(json.dumps(result,indent=2))
