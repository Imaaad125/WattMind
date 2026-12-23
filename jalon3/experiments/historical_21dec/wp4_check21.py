import ssl,socket,subprocess,sys,json,datetime,pathlib
from fog import HOST
p=pathlib.Path('evidence/wp4_checks')
p.mkdir(exist_ok=True)
pem=pathlib.Path('../RTT21/READY/sketch.ino').read_text(encoding='utf8').split('R"PEM(')[1].split(')PEM"')[0]
results={}
for label,ctx in [('fog',ssl.create_default_context()),('edge_CA_on_PC',ssl.create_default_context(cadata=pem))]:
 try:
  with socket.create_connection((HOST,8883),timeout=8) as sock,ctx.wrap_socket(sock,server_hostname=HOST) as tls:
   c=tls.getpeercert()
   results[label]=dict(utc=str(datetime.datetime.utcnow()),version=tls.version(),issuer=str(c['issuer']),expires=c['notAfter'],hostname_verified=ctx.check_hostname,verified=ctx.verify_mode==ssl.CERT_REQUIRED)
 except Exception as ex:results[label]=str(ex)
print(results,flush=True)
(p/'tls.json').write_text(json.dumps(results,indent=2))
r=subprocess.run([sys.executable,'broker_test.py'],capture_output=True,text=True,timeout=100)
print('ACL return code',r.returncode,r.stdout[-280:])
(p/'local_acl.txt').write_text('Docker Mosquitto network none. Exit '+str(r.returncode)+'\n'+r.stdout)

