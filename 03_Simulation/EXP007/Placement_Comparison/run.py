"""Single request in flight; stop at the same ESP32 consumer for every placement."""
import argparse,contextlib,csv,json,os,queue,shutil,socket,subprocess,sys,tempfile,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests,paho.mqtt.client as mqtt
here=Path(__file__).resolve().parent;root=here.parents[2]
sys.path.insert(0,str(root/'jalon3'))
from fog import connect_db,ingest
from exp007_inference import predict_history
from test_fog import packet
fields=('vrms_v','irms_a','power_w','temp_c')
p=argparse.ArgumentParser();p.add_argument('qemu');p.add_argument('flash');args=p.parse_args()
source=list(csv.DictReader((here/'inputs.csv').open()))
def stop(proc):
    proc.terminate()
    try:proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
with tempfile.TemporaryDirectory() as tmp,contextlib.ExitStack() as cleanup:
    tmp=Path(tmp)
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    conf=tmp/'broker.conf';conf.write_text(f'listener {port} 127.0.0.1\nallow_anonymous true\npersistence false\n')
    broker=subprocess.Popen(['mosquitto','-c',str(conf)],stderr=subprocess.DEVNULL);cleanup.callback(stop,broker)
    cid=subprocess.check_output(['docker','run','-d','-p','127.0.0.1::8080','wattmind-exp007:verified'],text=True).strip()
    cleanup.callback(subprocess.run,['docker','rm','-f',cid],stdout=subprocess.DEVNULL)
    blob=subprocess.check_output(['docker','exec',cid,'sha256sum','/service/edge/exp007.bin'],text=True).split()[0]
    assert blob=='b31b9277395ef8feca8d1d1e5716bd0b299a971b08842948b2d271f0c6e8749a'
    http=requests.Session();http.trust_env=False
    url='http://127.0.0.1:'+subprocess.check_output(['docker','port',cid,'8080/tcp'],text=True).strip().split(':')[-1]
    def cloud(window):
        r=http.post(url+'/predict/EXP007/window',json={'readings':window},timeout=3);r.raise_for_status()
        result=r.json();assert result['model']=='EXP007';return result['anomaly']
    for _ in range(50):
        try:
            if http.get(url+'/health',timeout=1).ok:break
        except requests.ConnectionError:time.sleep(.1)
    sample=[dict(zip(fields,(228.,2.,410.,24.)))]
    for _ in range(32):cloud(sample);predict_history(sample)
    pool=ThreadPoolExecutor(2);cleanup.callback(pool.shutdown)
    errors=queue.Queue();history=[];state={};jobs=[]
    lock=threading.Lock()
    flash=tmp/'flash.bin';shutil.copyfile(args.flash,flash)
    vm=subprocess.Popen([args.qemu,'-machine','esp32','-nographic','-monitor','none','-serial','stdio','-drive',f'file={flash},if=mtd,format=raw'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);cleanup.callback(stop,vm)
    def client(topic,callback):
        ready=threading.Event();c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.on_connect=lambda c,u,f,rc,props:c.subscribe(topic,1)
        c.on_subscribe=lambda c,u,m,rc,p:ready.set()
        def receive(c,u,m):
            try:callback(c,json.loads(m.payload))
            except BaseException as e:errors.put(e);vm.terminate()
        c.on_message=receive;c.connect('127.0.0.1',port);c.loop_start();cleanup.callback(c.loop_stop);cleanup.callback(c.disconnect)
        assert ready.wait(5);return c
    def relay(c,msg):
        with lock:
            vm.stdin.write(('R,%d,%d,%d\n'%tuple(msg)).encode());vm.stdin.flush()
    driver=client('wmbench/result',relay)
    def evaluate(c,idx,site,window):
        try:
            started=time.perf_counter_ns()
            answer=(cloud if site==1 else predict_history)(window)
            elapsed=time.perf_counter_ns()-started
            jobs.append([idx,site,answer,elapsed])
            c.publish('wmbench/result',json.dumps([idx,site,answer]),qos=1)
        except BaseException as e:errors.put(e);vm.terminate()
    def accept(c,msg):
        idx,record=msg
        if 'db' not in state:state['db']=connect_db(tmp/'fog.db')
        assert ingest(state['db'],json.dumps(record))['ack_seq']==record['seq']
        if record['seq']==1:history.clear()
        history.append({k:record[k] for k in fields});del history[:-33]
        assert len(history)==record['ai_history']
        for site in ((1,2) if idx%2 else (2,1)):pool.submit(evaluate,c,idx,site,list(history))
    receiver=client('wmbench/telemetry',accept)
    deadline=threading.Timer(600,vm.terminate);deadline.start();cleanup.callback(deadline.cancel)
    done=False
    with (here/'uart.log').open('w',buffering=1) as log:
        for raw in vm.stdout:
            line=raw.decode(errors='replace').strip();print(line,file=log)
            if line=='PLACEMENT_DONE':done=True;break
            if not line.startswith('DATA,'):continue
            _,i,h,*tail=line.split(',');idx=int(i);meta=source[idx-1]
            r=packet((idx-1)%120+1);r.update(zip(fields,map(float,tail[:4])))
            r.update(boot_id=f"{int(meta['session']):016x}",ai_version='EXP007',ai_history=int(h),edge_ai=int(tail[4]))
            driver.publish('wmbench/telemetry',json.dumps([idx,r]),qos=1)
    if not errors.empty():raise errors.get()
    assert done and len(jobs)==2*len(source)
    with (here/'host_calls.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['id','site','decision','call_ns']);w.writerows(sorted(jobs))
    print('PASS',len(source),'matched acquisitions; cloud digest',blob)
