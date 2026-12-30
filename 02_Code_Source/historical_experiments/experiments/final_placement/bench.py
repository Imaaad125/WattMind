"""Local release-to-decision replay. Invoke via run.sh."""
import csv
import hashlib
import http.client
import json
import os
import platform
import queue
import resource
import socket
import sys
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from ai import predict,roots,nodes,limit
ARCH=ROOT/'evidence/historical_21dec'
SRC=ARCH/'S123_20261221_182524/live.csv'
KEYS=('vrms_v','irms_a','power_w','temp_c')
clock=time.perf_counter_ns
pack=lambda obj:json.dumps(obj,separators=(',',':')).encode()
http=http.client.HTTPConnection(os.getenv('WM_CLOUD','127.0.0.1:18479'),timeout=5)
def info():
    http.request('GET','/info')
    return json.load(http.getresponse())
rows=list(csv.DictReader(SRC.open()))
edge=list(csv.DictReader((ARCH/'wp4_checks/validation932.csv').open()))
digest=hashlib.sha256((ROOT/'edge/model_data.h').read_bytes()).hexdigest()
assert len(rows)==len(edge)==932 and info()['sha256']==digest==hashlib.sha256((ROOT/'model_data.h').read_bytes()).hexdigest()
for r,e in zip(rows,edge):
    assert r['id']==e['seq'] and all(float(r[k])==float(e[k]) for k in KEYS)
    assert r['reference']==e['edge_ai']
base='wattmind/bench/'+str(os.getpid())
paced=os.getenv('WM_PACED')=='1'
results=queue.Queue()
details={}
def connect(topic,callback):
    ready=threading.Event()
    c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_connect=lambda c,u,f,r,p:c.subscribe(topic,1)
    c.on_subscribe=lambda c,u,m,r,p:ready.set()
    c.on_message=callback
    c.connect(os.getenv('WM_BROKER','127.0.0.1'),int(os.getenv('WM_PORT','18885')))
    c.loop_start()
    assert ready.wait(5)
    return c
def handle(c,u,msg):
    worker_start=time.thread_time_ns()
    req=json.loads(msg.payload)
    case=req['case'];i=req['id'];x=req['x']
    request_bytes=response_bytes=http_ns=0
    if case=='S1':
        body=pack(x); t=clock()
        http.request('POST','/predict',body,{'Content-Type':'application/json'})
        response=http.getresponse();raw=response.read()
        assert response.status==200
        out=json.loads(raw);http_ns=clock()-t
        decision=out['anomaly'];pure=out['inference_ns']
        request_bytes=len(body);response_bytes=len(raw)
    else:
        t=clock();decision=predict(x);pure=clock()-t
    ready=clock()
    details[case,i]=(ready,pure,http_ns,request_bytes,response_bytes,time.thread_time_ns()-worker_start)
    c.publish(base+'/result',pack([i,decision]),qos=1)
def receive(c,u,msg):
    result=json.loads(msg.payload)
    results.put((clock(),result,len(msg.payload)))
worker=connect(base+'/request',handle)
sender=connect(base+'/result',receive)
fields='case seq decision archive_edge decision_ready_ms roundtrip_ms pure_ms http_ms http_residual_ms outer_residual_ms mqtt_up mqtt_down http_up http_down worker_cpu_us'.split()
try:
    metadata=dict(host=platform.platform(),python=sys.version,clock=str(time.get_clock_info('perf_counter')),
        model_sha256=digest,input_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),trees=len(roots),nodes=len(nodes),
        cutoff=limit,source_bytes=(ROOT/'model_data.h').stat().st_size,warmup=32,cloud_before=info())
    resume=os.getenv('WM_RESUME_S1')=='1'
    if resume:
        previous=list(csv.DictReader((HERE/'raw.csv').open()))
        assert len(previous)==932 and all(r['case']=='S2' and int(r['seq'])==i for i,r in enumerate(previous,1))
    with (HERE/('paced.csv' if paced else 'raw.csv')).open('a' if resume else 'w',newline='') as f:
        writer=csv.writer(f)
        if not resume:writer.writerow(fields)
        for case in (('S1',) if resume else ('S2','S1')):
            if case=='S1':http.close()
            block_start=clock()
            for j,r in enumerate(rows[:32]+(rows[:100] if paced else rows)):
                i=int(r['id'])
                x={k:float(r[k]) for k in KEYS}
                if paced and j>=32:
                    if j==32: period_start=clock()
                    due=period_start+(j-32)*100_000_000
                    time.sleep(max(0,(due-clock())/1e9))
                t=clock()
                body=pack(dict(case=case,id=i,x=x))
                sender.publish(base+'/request',body,qos=1)
                end,(rid,decision),reply_bytes=results.get(timeout=10)
                ready,pure,h,up,down,cpu=details.pop((case,i))
                assert rid==i and decision==int(r['reference'])
                if j>=32:
                    writer.writerow([case,i,decision,int(r['reference']),(ready-t)/1e6,(end-t)/1e6,pure/1e6,h/1e6,(h-pure)/1e6 if h else '',(end-t-pure)/1e6,len(body),reply_bytes,up,down,cpu/1e3])
            if paced:
                metadata[case+'_last_completion_s']=(end-period_start)/1e9
                assert end-period_start<10_000_000_000
                time.sleep(max(0,(period_start+10_000_000_000-clock())/1e9))
            metadata[case+'_block_seconds_including_warmup']=(clock()-block_start)/1e9
    metadata['resumed_s1']=resume
    metadata.update(cloud_after=info(),combined_host_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (HERE/('paced_metadata.json' if paced else 'metadata.json')).write_text(json.dumps(metadata,indent=2))
finally:
    for client in (sender,worker):client.disconnect();client.loop_stop()
    http.close()
