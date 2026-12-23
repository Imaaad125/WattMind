import sqlite3,time,requests,json,datetime,statistics,pathlib
p=pathlib.Path('evidence')/datetime.datetime.now().strftime('delivery_%Y%m%d_%H%M%S')
p.mkdir()
print(p,flush=True)
db=sqlite3.connect('file:wattmind.db?mode=ro',uri=True)
s=requests.Session()
s.trust_env=False
last=db.execute('select max(rowid) from readings').fetchone()[0]
end=time.monotonic()+55
a=[]
while len(a)<25 and time.monotonic()<end:
 row=db.execute('select rowid,boot,seq,received from readings where rowid>? order by rowid limit 1',(last,)).fetchone()
 if not row:
  time.sleep(.04)
  continue
 last,boot,seq,received=row
 t=time.perf_counter()
 resp=s.get('http://127.0.0.1:8765/measurements',timeout=4)
 resp.raise_for_status()
 data=resp.json()
 ms=(time.perf_counter()-t)*1000
 hit=any(x['boot_id']==boot and x['seq']==seq for x in data)
 a.append(dict(boot=boot,seq=seq,received=received,matched=hit,api_ms=ms,bytes=len(resp.content)))
 (p/'api.json').write_text(json.dumps(a,indent=2))
print(len(a),sum(x['matched'] for x in a),flush=True)
