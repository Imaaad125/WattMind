"""Exercise the real Cloud endpoint, Fog activation/inference and restart."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from model_registry import activate, envelope, fetch, pull
from temporal import predict_window

window=[dict(vrms_v=229,irms_a=2,power_w=412,temp_c=22)]
def check(name,condition):
    assert condition,name
    print('PASS',name)
def rejected(name,action):
    try: action()
    except ValueError: check(name,True)
    else: raise AssertionError(name)

with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'release'; db=Path(tmp)/'registry.db'
    params=Path(tmp)/'params'
    params.write_text('{"model_rev":2,"power_limit_w":1700}')
    model=json.loads((ROOT/'temporal.json').read_bytes())
    path.write_text(json.dumps(envelope(model,1)))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}/registry/EXP003/latest'
    env=dict(os.environ,WATTMIND_RELEASE_FILE=str(path),WATTMIND_PARAMETER_FILE=str(params))
    server=subprocess.Popen([sys.executable,'-m','uvicorn','cloud:app','--port',str(port)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for i in range(80):
            try: release=fetch(url); break
            except URLError: time.sleep(.05)
        check('Cloud parameter release',fetch(url.replace('EXP003/latest','parameters/meter01'))=={'model_rev':2,'power_limit_w':1700})
        check('Cloud to Fog activation',pull(url,db)=='activated')
        check('repeat idempotent',pull(url,db)=='already active')
        baseline=predict_window(window)
        os.environ['WATTMIND_FOG_REGISTRY']=str(db)
        check('original inference parity',predict_window(window)==baseline)
        rejected('digest mismatch',lambda:activate(db,dict(release,sha256='0'*64)))
        bad=dict(model,trees=[[[0,1,0,0,0]]])
        rejected('invalid topology',lambda:activate(db,envelope(bad,2)))
        alternate=dict(model,trees=[[[-2,-2,-1,-1,1-baseline['anomaly']]]])
        rejected('same revision conflict',lambda:activate(db,envelope(alternate,1)))
        path.write_text(json.dumps(envelope(alternate,2)))
        check('full Fog model hot reload',pull(url,db)=='activated' and predict_window(window)['anomaly']!=baseline['anomaly'])
        pred=subprocess.check_output([sys.executable,'-c','from temporal import predict_window;print(predict_window('+repr(window)+')["anomaly"])'],cwd=ROOT)
        check('Fog restart persistence',int(pred)==1-baseline['anomaly'])
        rejected('stale revision',lambda:activate(db,release))
        path.write_text(json.dumps(envelope(model,3)))
        check('rollback via newer revision',pull(url,db)=='activated' and predict_window(window)==baseline)
    finally:
        os.environ.pop('WATTMIND_FOG_REGISTRY',None)
        server.terminate();server.wait()
