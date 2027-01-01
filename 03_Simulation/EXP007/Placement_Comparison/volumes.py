"""Reconstruct application message-body bytes [E]; never estimate link-layer bytes."""
import csv,json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[2]/'jalon3'))
from test_fog import packet
fields=('vrms_v','irms_a','power_w','temp_c')
inputs=list(csv.DictReader((here/'inputs.csv').open()))
size=lambda value:len(json.dumps(value).encode())
history=[];records={}
for line in (here/'uart.log').read_text().splitlines():
    if line.startswith('DATA,'):
        _,idx,h,*tail=line.split(',');i=int(idx);n=(i-1)%120+1
        r=packet(n);r.update(zip(fields,map(float,tail[:4])))
        r.update(boot_id=f"{int(inputs[i-1]['session']):016x}",ai_version='EXP007',ai_history=int(h),edge_ai=int(tail[4]))
        if n==1:history.clear()
        history.append({k:r[k] for k in fields});del history[:-33]
        assert len(history)==int(h)
        records[i]={'id':i,'shared_mqtt_telemetry':size([i,r]),'s1_http_request':size({'readings':history})}
    if line.startswith('RETURN,'):
        _,idx,site,decision,_=line.split(',');i=int(idx)
        records[i]['s'+site+'_mqtt_reply']=size([i,int(site),int(decision)])
with (here/'message_bytes.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(records[1]));w.writeheader();w.writerows(records.values())
json.dump({k:sum(r[k] for r in records.values()) for k in records[1] if k!='id'},(here/'message_bytes.json').open('w'),indent=2)
