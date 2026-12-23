import sqlite3,json,datetime,statistics as st,pathlib,csv,sys
p=pathlib.Path(sys.argv[1])
a=json.loads((p/'api.json').read_text())
db=sqlite3.connect('file:wattmind.db?mode=ro',uri=True)
boot=a[0]['boot']
source='m2i2a/equipe02/edge/meter01/mesures'
ack='m2i2a/equipe02/fog/meter01/ack'
def size(topic,n,q):
 r=2+len(topic.encode())+2*q+n
 return 1+(1 if r<128 else 2)+r
rows=[]
for seq,body,received in db.execute('select seq,body,received from readings where boot=? and seq<=? order by seq',(boot,a[-1]['seq'])):
 d=json.loads(body)
 n=len(json.dumps(d,separators=(',',':')).encode())
 b=len(json.dumps(dict(device=d['device'],boot_id=boot,ack_seq=seq)).encode())
 delta=None if not d['ts_utc'] else (datetime.datetime.fromisoformat(received)-datetime.datetime.fromisoformat(d['ts_utc'].rstrip('Z'))).total_seconds()
 rows.append([seq,received,d['ts_utc'],delta,n,size(source,n,0),size(ack,b,1)])
with (p/'mqtt_estimate.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['seq','pc_utc','device_utc','clock_difference_s','compact_json_E','publish_E','ack_publish_E']);w.writerows(rows)
v=[x['api_ms'] for x in a]
dur=(datetime.datetime.fromisoformat(rows[-1][1])-datetime.datetime.fromisoformat(rows[0][1])).total_seconds()
m=dict(boot=boot,count=len(rows),first=rows[0],last=rows[-1],first_timestamped=next(x for x in rows if x[3]!=None),elapsed_s=dur,unique=len(set(x[0] for x in rows)),publish=sum(x[5] for x in rows),ack=sum(x[6] for x in rows),api_n=len(v),matches=sum(x['matched'] for x in a),api_mean_ms=st.mean(v),api_sd_ms=st.stdev(v),api_max_ms=max(v),api_mean_bytes=st.mean(x['bytes'] for x in a))
print(m)
(p/'summary.json').write_text(json.dumps(m,indent=2))
