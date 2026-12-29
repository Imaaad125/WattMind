"""Cloud/Fog/TLS MQTT and a QEMU ESP32 UART transport adapter. Temporary identities only."""
import argparse,contextlib,json,os,secrets,shutil,socket,subprocess,sys,tempfile,threading,time
from pathlib import Path
from urllib.request import urlopen
import paho.mqtt.client as mqtt
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'jalon3'))
from relay_parameters import CMD,ACK,deliver
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]
def stop(proc):
    proc.terminate()
    try:proc.wait(timeout=4)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
p=argparse.ArgumentParser()
p.add_argument('qemu');p.add_argument('merged_flash')
args=p.parse_args()
with tempfile.TemporaryDirectory() as tmp,contextlib.ExitStack() as cleanup:
    work=Path(tmp)
    flash=work/'flash';shutil.copyfile(args.merged_flash,flash)
    bp,cp=port(),port()
    pw={k:secrets.token_hex(24) for k in ('edge_a','fog')}
    passwd=work/'users';passwd.write_text(''.join(f'{k}:{v}\n' for k,v in pw.items()))
    subprocess.run(['mosquitto_passwd','-U',str(passwd)],check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost','-keyout',str(work/'key'),'-out',str(work/'cert')],check=True,stderr=subprocess.DEVNULL)
    acl=root/'jalon3/experiments/update_security/acl'
    config=work/'broker';config.write_text(f'listener {bp} 127.0.0.1\nallow_anonymous false\npassword_file {passwd}\nacl_file {acl}\ncertfile {work}/cert\nkeyfile {work}/key\n')
    broker=subprocess.Popen(['mosquitto','-c',str(config)],stderr=subprocess.DEVNULL);cleanup.callback(stop,broker)
    release=work/'release.json';release.write_text(json.dumps(dict(model_rev=7,power_limit_w=1500)))
    cloud=subprocess.Popen([sys.executable,'-m','uvicorn','cloud:app','--port',str(cp)],cwd=root/'jalon3',env=dict(os.environ,WATTMIND_PARAMETER_FILE=str(release)),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);cleanup.callback(stop,cloud)
    url=f'http://127.0.0.1:{cp}/registry/parameters/meter01'
    for _ in range(60):
        try:
            with urlopen(url,timeout=1):break
        except OSError:time.sleep(.1)
    vm=subprocess.Popen([args.qemu,'-machine','esp32','-nographic','-monitor','none','-serial','stdio','-drive',f'file={flash},if=mtd,format=raw'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);cleanup.callback(stop,vm)
    ready=threading.Event();subscribed=threading.Event();wire=[]
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set('edge_a',pw['edge_a']);client.tls_set(ca_certs=str(work/'cert'))
    def message(c,u,m):
        wire.append(json.loads(m.payload))
        vm.stdin.write(m.payload+b'\n');vm.stdin.flush()
    client.on_message=message
    client.on_connect=lambda c,u,f,rc,props:c.subscribe(CMD,1)
    client.on_subscribe=lambda c,u,m,rc,p:subscribed.set()
    client.connect('localhost',bp);client.loop_start()
    cleanup.callback(client.loop_stop);cleanup.callback(client.disconnect)
    def uart():
        for raw in vm.stdout:
            line=raw.decode(errors='replace').strip()
            if line=='BRIDGE_READY':ready.set()
            if line.startswith('PUBLICATION,'+ACK+','):
                body=line.split(',',2)[2]
                client.publish(ACK,body,qos=1)
    threading.Thread(target=uart,daemon=True).start()
    assert ready.wait(15) and subscribed.wait(5)
    for rev,limit in [(7,1500),(7,1500),(8,1800)]:
        release.write_text(json.dumps(dict(model_rev=rev,power_limit_w=limit)))
        assert deliver(url,'localhost','fog',pw['fog'],port=bp,cafile=str(work/'cert'),timeout=8)==rev
        assert wire[-1]==dict(model_rev=rev,power_limit_w=limit,device='meter01')
        print('PASS Cloud release -> Fog relay -> TLS MQTT -> QEMU callback/processing -> applied ACK',rev,limit,flush=True)
