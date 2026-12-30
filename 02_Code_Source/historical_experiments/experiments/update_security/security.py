"""Loopback TLS broker. Requires mosquitto, mosquitto_passwd, openssl and paho-mqtt 2.x."""
import os
import queue
import secrets
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
from pathlib import Path
import paho.mqtt.client as mqtt

BASE = 'm2i2a/equipe13/'
HERE = Path(__file__).resolve().parent


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print('PASS', label, flush=True)


def client(user, pw):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)
    c.tls_set(ca_certs=str(tmp/'cert'))
    if user:
        c.username_pw_set(user,pw)
    c.conn, c.pub, c.sub, c.msg = [queue.Queue() for _ in range(4)]
    c.on_connect=lambda c,u,f,r,p:c.conn.put(r.value)
    c.on_publish=lambda c,u,m,r,p:c.pub.put(r.value)
    c.on_subscribe=lambda c,u,m,r,p:c.sub.put(r[0].value)
    c.on_message=lambda c,u,m:c.msg.put((m.topic,m.payload))
    c.connect('localhost',port)
    c.loop_start()
    clients.append(c)
    return c,c.conn.get(timeout=4)


def publish(c,topic,msg):
    c.publish(BASE+topic,msg,qos=1)
    return c.pub.get(timeout=4)


def subscribe(c,topic):
    c.subscribe(BASE+topic,qos=1)
    return c.sub.get(timeout=4)


with tempfile.TemporaryDirectory() as directory:
    tmp=Path(directory)
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    creds={u:secrets.token_hex(20) for u in ['edge_a','edge_b','fog']}
    (tmp/'passwords').write_text(''.join(f'{u}:{v}\n' for u,v in creds.items()))
    subprocess.run(['mosquitto_passwd','-U',str(tmp/'passwords')],check=True)
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                    '-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost',
                    '-keyout',str(tmp/'key'),'-out',str(tmp/'cert')],check=True,stderr=subprocess.DEVNULL)
    shutil.copy(HERE/'acl',tmp/'acl')
    (tmp/'conf').write_text(f'listener {port} 127.0.0.1\nallow_anonymous false\n'+
        ''.join(f'{k} {tmp/v}\n' for k,v in [('acl_file','acl'),('password_file','passwords'),('certfile','cert'),('keyfile','key')]))
    server=subprocess.Popen(['mosquitto','-c',str(tmp/'conf')],stderr=subprocess.DEVNULL)
    clients=[]
    try:
        for i in range(50):
            if server.poll() is not None: raise RuntimeError('broker startup failed')
            try:
                with socket.create_connection(('localhost',port),.2): break
            except OSError: time.sleep(.05)
        for label,ctx,host in [('untrusted CA',ssl.create_default_context(),'localhost'),
                               ('hostname mismatch',ssl.create_default_context(cafile=str(tmp/'cert')),'invalid.local')]:
            try:
                with socket.create_connection(('localhost',port)) as s, ctx.wrap_socket(s,server_hostname=host): pass
            except ssl.SSLCertVerificationError: check(label,True)
            else: raise AssertionError(label)
        for u,p,label in [(None,None,'anonymous denied'),('edge_a','invalid','invalid credentials denied')]:
            c,rc=client(u,p);check(label,rc in (134,135));c.disconnect();c.loop_stop()
        a,ra=client('edge_a',creds['edge_a']);b,rb=client('edge_b',creds['edge_b']);fog,rf=client('fog',creds['fog'])
        check('three authorized TLS identities',ra==rb==rf==0)
        own='fog/meter01/ack'; other='fog/meter02/ack'; tele='edge/meter01/mesures'
        check('authorized subscriptions',subscribe(a,own)==subscribe(b,other)==subscribe(fog,tele)==1)
        check('authorized telemetry delivered',publish(a,tele,b'x')<128 and fog.msg.get(timeout=3)==(BASE+tele,b'x'))
        check('forbidden direction PUBACK',publish(a,own,b'x')==135)
        check('cross-device PUBACK',publish(a,'edge/meter02/mesures',b'x')==135)
        check('unlisted topic PUBACK',publish(a,'unlisted/probe',b'x')==135)
        rc=subscribe(a,other)
        check('peer ACK delivered to authorized subscriber',publish(fog,other,b'b')<128 and b.msg.get(timeout=3)==(BASE+other,b'b'))
        check('denied peer ACK invisible before authorized barrier',publish(fog,own,b'a')<128 and a.msg.get(timeout=3)==(BASE+own,b'a'))
        # Exercise the same delivery client as the workstation, with a harness ACK.
        import json, sys
        from urllib.error import URLError
        sys.path.insert(0,str(HERE.parents[1]))
        from relay_parameters import deliver
        from model_registry import fetch
        (tmp/'params.json').write_text('{"model_rev":3,"power_limit_w":1800}')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); api_port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{api_port}/registry/parameters/meter01'
        http=subprocess.Popen([sys.executable,'-m','uvicorn','cloud:app','--port',str(api_port)],
            cwd=HERE.parents[1],env=dict(os.environ,WATTMIND_PARAMETER_FILE=str(tmp/'params.json')),
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        cmd='fog/meter01/commande/modele'
        assert subscribe(a,cmd)==1
        def respond(c,u,m):
            if m.topic==BASE+cmd:
                update=json.loads(m.payload)
                if update=={'model_rev':3,'power_limit_w':1800}:
                    c.publish(BASE+'edge/meter01/ack_modele',json.dumps(dict(device='meter01',applied=True,model_rev=3)),1)
        a.on_message=respond
        try:
            for i in range(80):
                try: fetch(url); break
                except URLError: time.sleep(.05)
            revision=deliver(url,'localhost','fog',creds['fog'],port,str(tmp/'cert'),4)
            check('HTTP parameter to TLS MQTT relay with harness application ACK',revision==3)
        finally:
            http.terminate();http.wait()
        print('cross-device SUBACK',rc,'(delivery enforcement checked)')
    finally:
        for c in clients: c.disconnect();c.loop_stop()
        server.terminate();server.wait()
