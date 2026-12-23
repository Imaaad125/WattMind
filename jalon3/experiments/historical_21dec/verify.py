from ai import *
import csv,os,time,statistics,subprocess,sys,urllib.request
from pathlib import Path
os.chdir(base)
def get(endpoint,payload=None):
    with urllib.request.urlopen('http://127.0.0.1:8765/'+endpoint,data=json.dumps(payload).encode() if payload else None,timeout=5) as r:return json.load(r)
def post(endpoint,payload):
    req=urllib.request.Request('http://127.0.0.1:8765/'+endpoint,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=5) as r:return json.load(r)
if __name__=='__main__':
    rs=list(csv.DictReader(open('test_predictions.csv')))
    inputs=[{k:float(d[k]) for k in ['vrms_v','irms_a','power_w','temp_c']} for d in rs]
    assert all(predict(x)==int(d['compact']) for x,d in zip(inputs,rs))
    print('Edge parity:',len(rs))
    print(get('health'))
    assert get('measurements/latest')['device']=='meter01'
    print('Rows, alerts, progress',len(get('measurements')),len(get('alerts')),get('progress')[:1])
    times=[]
    for x in inputs[:100]:
        t=time.perf_counter()
        y=post('predict',x)
        times.append(1000*(time.perf_counter()-t))
        assert y['anomaly']==predict(x)
    print('100 localhost requests mean/std ms:',statistics.mean(times),statistics.stdev(times))
    result=post('forecast',dict(hour=0,weekday=4,month=1,past_wh=[1690.5,2034.3666666666663,2875.366666666667,337.7,363.7,1660.7]))
    print('UCI replay',result)
    assert abs(result['wh']-1400.150731)<.001
    from streamlit.testing.v1 import AppTest
    a=AppTest.from_file('dashboard.py').run(timeout=20)
    print('UI', [m.value for m in a.metric])
    assert not a.exception and len(a.metric)==6
