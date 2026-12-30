"""Run one process per placement alongside the normal Fog receiver."""
import argparse
import getpass
import json
import ssl
import sys
from pathlib import Path
from urllib.request import Request,urlopen
import paho.mqtt.client as mqtt
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ai import predict,fl
p=argparse.ArgumentParser()
p.add_argument('case',choices=['S1','S2']);p.add_argument('broker');p.add_argument('user')
p.add_argument('--cloud',default='http://127.0.0.1:8877/predict')
a=p.parse_args()
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.username_pw_set(a.user,getpass.getpass()); c.tls_set_context(ssl.create_default_context())
topic='m2i2a/equipe13/edge/meter01/mesures'
c.on_connect=lambda cli,u,f,rc,props:cli.subscribe(topic,1) if not rc.is_failure else None
def receive(cli,u,m):
    d=json.loads(m.payload)
    if d.get('kind')=='gap' or any(d.get(k) is None for k in ('vrms_v','irms_a','power_w','temp_c')):return
    x={k:fl(d[k]) for k in ('vrms_v','irms_a','power_w','temp_c')}
    if a.case=='S1':
        req=Request(a.cloud,data=json.dumps(x).encode(),headers={'Content-Type':'application/json'})
        with urlopen(req,timeout=5) as response: decision=json.load(response)['anomaly']
    else:decision=predict(x)
    reply={k:d[k] for k in ('device','boot_id','seq','uptime_ms','window_ms')}
    reply.update(case=a.case,decision=decision)
    cli.publish('m2i2a/equipe13/fog/meter01/bench_result',json.dumps(reply),1)
c.on_message=receive;c.connect(a.broker,8883);c.loop_forever()
