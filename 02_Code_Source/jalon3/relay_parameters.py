"""Deliver the Cloud release to meter01 through authenticated MQTT over TLS."""
import argparse
import getpass
import json
import queue
import ssl
import threading
import paho.mqtt.client as mqtt
from model_registry import fetch, parameters

CMD='m2i2a/equipe13/fog/meter01/commande/modele'
ACK='m2i2a/equipe13/edge/meter01/ack_modele'


def deliver(url,host,user,password,port=8883,cafile=None,timeout=30):
    update=dict(device="meter01", **parameters(fetch(url)))
    ready=queue.Queue()
    applied=threading.Event()
    def connected(c,u,f,rc,props):
        if rc.is_failure: ready.put(False)
        else: c.subscribe(ACK,1)
    def message(c,u,msg):
        try: doc=json.loads(msg.payload)
        except (ValueError,UnicodeError): return
        if isinstance(doc,dict) and not msg.retain and doc.get('device')=='meter01' and doc.get('applied') is True and type(doc.get('model_rev')) is int and doc['model_rev']==update['model_rev']:
            applied.set()
    c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.username_pw_set(user,password)
    c.tls_set_context(ssl.create_default_context(cafile=cafile))
    c.on_connect=connected
    c.on_subscribe=lambda c,u,m,rc,p:ready.put(all(not r.is_failure for r in rc))
    c.on_message=message
    c.connect(host,port)
    c.loop_start()
    try:
        if not ready.get(timeout=timeout): raise RuntimeError('broker denied connection or subscription')
        sent=c.publish(CMD,json.dumps(update),qos=1,retain=False)
        sent.wait_for_publish(timeout)
        if not sent.is_published() or not applied.wait(timeout): raise RuntimeError('application ACK unconfirmed')
        return update['model_rev']
    finally:
        c.disconnect();c.loop_stop()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('url','host','user'): p.add_argument(arg)
    p.add_argument('--cafile')
    args=p.parse_args()
    print('Applied revision',deliver(args.url,args.host,args.user,getpass.getpass(),cafile=args.cafile))
