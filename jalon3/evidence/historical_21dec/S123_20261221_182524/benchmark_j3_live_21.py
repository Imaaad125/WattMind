import csv,sqlite3,json,statistics as st,time,requests,subprocess,datetime,os
from pathlib import Path
from ai import predict
os.chdir(Path(__file__).resolve().parent)
p=Path('evidence')/datetime.datetime.now().strftime('S123_%Y%m%d_%H%M%S')
p.mkdir()
print(p,os.getpid(),flush=True)
db=sqlite3.connect('file:wattmind.db?mode=ro',uri=True)
boot='2a7590dde476976a'
live=[json.loads(b) for b, in db.execute('select body from readings where boot=? and seq<=932 order by seq',(boot,))]
db.close()
test=list(csv.DictReader(open('test_predictions.csv')))
s=requests.Session()
s.trust_env=False
url='http://127.0.0.1:8877/predict'
fields='vrms_v irms_a power_w temp_c'.split()
def stats(a):return [len(a),st.mean(a),st.stdev(a)]
def resources():
 out=subprocess.check_output(['docker','stats','--no-stream','--format','{{.CPUPerc}} {{.MemUsage}} {{.NetIO}}','app-inference-1'],text=True)
 return out.strip()
summary={'boot':boot,'live_total':len(live),'model_header_bytes':Path('model_data.h').stat().st_size,'before':resources()}
for name,data in [('live',live),('test',test)]:
 rows=[]
 with (p/(name+'.csv')).open('w',newline='') as f:
  w=csv.writer(f)
  w.writerow(['id',*fields,'reference','docker','fog','docker_ms','fog_ms','wokwi_ms','request_bytes','response_bytes'])
  for i,d in enumerate(data):
   if name=='live' and (d.get('quality')!='ok' or d.get('temp_c')==None):continue
   x={k:float(d[k]) for k in fields}
   a=time.perf_counter_ns()
   fog=predict(x)
   b=time.perf_counter_ns()
   res=s.post(url,json=x,timeout=5)
   res.raise_for_status()
   y=res.json()
   c=time.perf_counter_ns()
   assert y['model']=='EXP-002'
   ref=int(d['edge_ai'] if name=='live' else d['anomaly'])
   row=[ref,y['anomaly'],fog,(c-b)/1e6,(b-a)/1e6,d['inference_us']/1000 if name=='live' else None,len(res.request.body),len(res.content)]
   rows.append(row)
   w.writerow([d.get('seq',i+1),*x.values(),*row])
   if i==500 and name=='test':summary['during']=resources()
 cols=list(zip(*rows))
 m={'docker_ms':stats(cols[3]),'fog_ms':stats(cols[4]),'request_bytes':sum(cols[6]),'response_bytes':sum(cols[7]),'docker_fog_differences':sum(a!=b for a,b in zip(cols[1],cols[2]))}
 if name=='live':
  m.update(wokwi_ms=stats(cols[5]),edge_differences=sum(a!=b for a,b in zip(cols[0],cols[2])),edge_positive=sum(cols[0]))
 else:
  for j in (1,2):
   tn,fp,fn,tp=[sum(a==u and b==v for a,b in zip(cols[0],cols[j])) for u,v in [(0,0),(0,1),(1,0),(1,1)]]
   m[['','docker','fog'][j]]=[tn,fp,fn,tp,(tp+tn)/len(rows),tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn)]
 summary[name]=m
 print(m,flush=True)
 (p/'summary.json').write_text(json.dumps(summary,indent=2))

