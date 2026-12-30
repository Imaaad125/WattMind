"""Deliver captured QEMU firmware telemetry through local MQTT after a Fog restart."""
import json,queue,socket,subprocess,sys,tempfile,time
from pathlib import Path
import paho.mqtt.client as mqtt
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'jalon3'))
import fog
trace=[]
for line in (root/'phase1/recovery_dio.serial').read_text().splitlines():
    if line.startswith('PUBLICATION,'):
        _,topic,body=line.split(',',2)
        if topic==fog.SOURCE:trace.append(body)
# Docker broker is reachable only on a dynamically allocated loopback port.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)
    conf=path/'mosquitto.conf'
    conf.write_text('listener 1883\nallow_anonymous true\npersistence false\n')
    container=subprocess.check_output(['docker','create','-p','127.0.0.1::1883','eclipse-mosquitto:2'],text=True).strip()
    try:
        subprocess.run(['docker','cp',str(conf),container+':/mosquitto/config/mosquitto.conf'],check=True)
        subprocess.check_call(['docker','start',container],stdout=subprocess.DEVNULL)
        port=int(subprocess.check_output(['docker','port',container,'1883/tcp'],text=True).strip().split(':')[-1])
        for _ in range(50):
            try:
                with socket.create_connection(('127.0.0.1',port),.5):break
            except OSError:time.sleep(.1)
        ack=queue.Queue()
        sender=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        sender.on_message=lambda c,u,m:ack.put(json.loads(m.payload)['ack_seq'])
        sender.connect('127.0.0.1',port)
        sender.subscribe(fog.ACK,1)
        for part in (trace[:31],trace[31:]):
            # Real receiver callback and SQLite connection execute on this thread.
            db=fog.connect_db(path/'fog.db')
            receiver=fog.client(db)
            receiver.connect('127.0.0.1',port)
            for _ in range(20):receiver.loop(.005);sender.loop(.005)
            sender.publish(fog.STATUS,json.dumps(dict(device='meter01',boot_id='0123456789abcdef',online=True)),qos=1)
            for _ in range(20):receiver.loop(.005);sender.loop(.005)
            assert db.execute('select online from device_state where device=?',('meter01',)).fetchone()==(1,)
            for body in part:
                assert sender.publish(fog.SOURCE,body,qos=0).rc==0
                deadline=time.monotonic()+2
                while ack.empty() and time.monotonic()<deadline:
                    receiver.loop(.001);sender.loop(.001)
                assert not ack.empty()
                latest=ack.get()
            receiver.disconnect();db.close()
        sender.disconnect()
        db=fog.connect_db(path/'fog.db')
        assert latest==480 and db.execute('select count(*) from readings').fetchone()[0]==430
        assert db.execute('select first,last from gaps').fetchall()==[(431,480)]
        print('PASS [M] 432 publications (431 telemetry + 1 gap), one duplicated reading, 430 unique persisted, reconnect after 30 unique, cumulative ACK 480')
        db.close()
    finally:subprocess.run(['docker','rm','-f',container],stdout=subprocess.DEVNULL,check=True)
