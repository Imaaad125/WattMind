"""EXP003. Input is an ordered list of 1 to 31 consecutive valid windows."""
import json,struct,os
from model_registry import active
from pathlib import Path
model=json.loads(Path(__file__).with_name('temporal.json').read_text())
def predict_window(window):
    if not 1<=len(window)<=31:raise ValueError('Expected between 1 and 31 readings')
    path=os.getenv('WATTMIND_FOG_REGISTRY')
    current=active(path) if path else model
    r=window[-1]
    x=[r[k] for k in ('vrms_v','irms_a','power_w','temp_c')]
    for k in ('power_w','temp_c','vrms_v'):
        hist=[t[k] for t in window[:-1]]
        x.extend([r[k]-sum(hist[-n:])/len(hist[-n:]) if hist else 0 for n in (1,5,30)])
    x=[struct.unpack('f',struct.pack('f',v))[0] for v in x]
    total=0
    for tree in current['trees']:
        i=0
        while tree[i][0]>=0:
            f,t,l,right,_=tree[i]
            i=l if x[f]<=t else right
        total+=tree[i][-1]
    score=total/len(current['trees'])
    return dict(model='EXP003',score=score,anomaly=int(score>=current['threshold']))
if __name__=='__main__':
    import csv
    history=[]
    last=None
    tp=fp=fn=tn=0
    for r in csv.DictReader(open('test_predictions.csv')):
        if last!=r['session']:history=[]
        last=r['session']
        history.append({k:float(r[k]) for k in ('vrms_v','irms_a','power_w','temp_c')})
        pred=predict_window(history[-31:])['anomaly']
        if r['anomaly']=='1':
            tp+=pred;fn+=1-pred
        else:fp+=pred;tn+=1-pred
    print('TP FP FN TN',tp,fp,fn,tn,'F1',2*tp/(2*tp+fp+fn))
