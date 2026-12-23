import time,statistics,subprocess,json,csv,urllib.request,sys
from ai import predict
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
data=list(csv.DictReader(open('test_predictions.csv')))
def post(x):
    req=urllib.request.Request('http://127.0.0.1:8877/predict',data=json.dumps(x).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=4) as resp:return json.load(resp)['anomaly']
def report(name,times):
    print(name,len(times),'mean/std ms',round(statistics.mean(times),5),round(statistics.stdev(times),5))
def measure():
    a=[];b=[]
    for d in data[::30]:
        x={k:float(d[k]) for k in ['vrms_v','irms_a','power_w','temp_c']}
        start=time.perf_counter_ns()
        result=predict(x)
        a.append((time.perf_counter_ns()-start)/1e6)
        start=time.perf_counter_ns()
        y=post(x)
        b.append((time.perf_counter_ns()-start)/1e6)
        assert y==result==int(d['compact'])
    report('S1 host REST proxy',b)
    report('S2 in-process Python',a)
if __name__=='__main__':
    p=subprocess.Popen([sys.executable,'-m','uvicorn','cloud:app','--port','8877','--no-access-log'])
    try:
        for _ in range(60):
            if p.poll()!=None:raise RuntimeError('Could not start server')
            try:urllib.request.urlopen('http://127.0.0.1:8877/health').close();break
            except OSError:time.sleep(.2)
        measure()
    finally:p.terminate();p.wait()
