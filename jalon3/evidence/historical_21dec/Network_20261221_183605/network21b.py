import subprocess as sp, time, json, csv, statistics as st, datetime, pathlib, uuid, struct, socket, contextlib, sys
import fog
from test_fog import packet
from ai import predict
import paho.mqtt.client as mqtt
P=pathlib.Path('evidence')/datetime.datetime.now().strftime('Network_%Y%m%d_%H%M%S')
P.mkdir()
print(P,flush=True)
def docker(*a):
 return sp.check_output(['docker',*a],text=True,timeout=35).strip()
tag='wmbench'+uuid.uuid4().hex[:8]
capture="""import socket,struct,time,signal,sys
s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(3))
s.bind(('eth0',0))
f=open('/tmp/test.pcap','wb',buffering=0)
f.write(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1))
print('ready',flush=True)
while True:
 b=s.recv(65535)
 if b[12:14]!=b'\\x08\\x00' or b[23]!=6:continue
 pos=14+4*(b[14]&15)
 if 1883 not in struct.unpack('!HH',b[pos:pos+4]):continue
 t=time.time_ns()//1000
 f.write(struct.pack('<IIII',t//1000000,t%1000000,len(b),len(b))+b)
"""
db=fog.connect_db(P/'isolated.db')
f=fog.client(db)
e=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id=tag)
ready=set()
acks=[]
def connected(c,u,flags,reason,props):
 c.subscribe(fog.ACK if c==e else fog.SOURCE,1)
def sub(c,u,mid,codes,props):
 assert codes[0].value==1
 ready.add(c)
def ack(c,u,msg):
 now=time.perf_counter_ns()
 d=json.loads(msg.payload)
 if d['boot_id']==packet(1)['boot_id']:acks.append((d['ack_seq'],now))
e.on_message=ack
clients=[f,e]
for c in clients:
 c.on_connect=connected
 c.on_subscribe=sub
def wait(condition):
 stop=time.monotonic()+8
 while not condition():
  if time.monotonic()>stop:raise TimeoutError(str(acks[-2:]))
  for c in clients:c.loop(.001)
def connect():
 ready.clear()
 for c in clients:
  for i in range(30):
   try:c.connect('127.0.0.1',port);break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('connect')
 wait(lambda:len(ready)==2)
def send(d,expected):
 prev=len(acks)
 data=json.dumps(d)
 t=time.perf_counter_ns()
 assert e.publish(fog.SOURCE,data,qos=0).rc==0
 wait(lambda:len(acks)>prev)
 n,end=acks[-1]
 assert n==expected,(n,expected)
 return (end-t)/1e6
owned=[]
try:
 owned.append(docker('run','-d','--name',tag,'--user','0','-p','127.0.0.1::1883','app-inference','python','-u','-c',capture))
 port=int(docker('port',tag,'1883/tcp').split(':')[-1])
 for _ in range(10):
  if 'ready' in docker('logs',tag):break
  time.sleep(.2)
 else:raise RuntimeError('capture')
 broker=tag+'broker'
 owned.append(docker('run','-d','--name',broker,'--network','container:'+tag,'--entrypoint','sh','eclipse-mosquitto:2.1.4-alpine','-c','echo "listener 1883" >/tmp/b.conf; echo "allow_anonymous true" >>/tmp/b.conf; exec mosquitto -v -c /tmp/b.conf'))
 time.sleep(1.5)
 print(docker('inspect','-f','{{.State.Status}}',broker),flush=True)
 connect()
 times=[]
 with (P/'rtt.csv').open('w',newline='') as out:
  w=csv.writer(out);w.writerow(['seq','ack_seq','publish_to_ack_ms'])
  for i in range(1,121):
   ms=send(packet(i),i);times.append(ms);w.writerow([i,acks[-1][0],ms])
 print('RTT',len(times),st.mean(times),st.stdev(times),flush=True)
 docker('stop','-t','2',broker)
 for _ in range(10):
  for c in clients:c.loop(.05)
 assert not any(c.is_connected() for c in clients)
 buf=[]
 start=time.monotonic()
 for n in range(121,131):
  d=packet(n)
  if n>=126:d.update(irms_a=20.0,power_w=4117.68,alert=True)
  d['edge_ai']=predict(d)
  buf.append(d)
  time.sleep(1)
 outage=time.monotonic()-start
 (P/'buffer.json').write_text(json.dumps(buf,indent=2))
 assert db.execute('select count(*) from readings').fetchone()[0]==120
 docker('start',broker)
 time.sleep(1.5)
 print(docker('inspect','-f','{{.State.Status}}',broker),flush=True)
 connect()
 for d in [packet(120),buf[1],buf[0]]+buf:
  send(d,120 if d['seq']==120 or (d['seq']==122 and acks[-1][0]==120) else max(122,d['seq']))
 result=db.execute('select count(*),count(distinct seq),min(seq),max(seq) from readings').fetchone()
 assert result==(130,130,1,130) and acks[-1][0]==130
 for c in clients:c.disconnect()
 time.sleep(.3)
 with (P/'broker.log').open('w') as out:sp.run(['docker','logs',broker],stdout=out,stderr=sp.STDOUT,check=True)
 docker('cp',tag+':/tmp/test.pcap',str(P/'test.pcap'))
 data=(P/'test.pcap').read_bytes()
 pos=24;frames=0
 while pos<len(data):
  size=struct.unpack_from('<I',data,pos+8)[0];pos+=16+size;frames+=1
 assert frames>100 and pos==len(data)
 summary=dict(mean_ms=st.mean(times),sd_ms=st.stdev(times),median_ms=st.median(times),n=len(times),outage_s=outage,ack_after=[x[0] for x in acks[120:]],audit=result,frames=frames,bytes=len(data),predictions=[d['edge_ai'] for d in buf])
 print(summary,flush=True)
 (P/'summary.json').write_text(json.dumps(summary,indent=2))
finally:
 if len(owned)==2:
  with (P/'diagnostic.log').open('w') as out:sp.run(['docker','logs',broker],stdout=out,stderr=sp.STDOUT)
 db.close()
 for name in reversed(owned):docker('rm','-f',name)

