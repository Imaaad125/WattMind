"""Stage a scratch-only ESP32 probe from the frozen held-out CSV."""
import csv,gzip,hashlib,sys
from pathlib import Path
here=Path(__file__).resolve().parent;root=here.parents[2]
model=root/'jalon3/edge/exp007.bin'
assert hashlib.sha256(model.read_bytes()).hexdigest()=='b31b9277395ef8feca8d1d1e5716bd0b299a971b08842948b2d271f0c6e8749a'
with gzip.open(root/'jalon3/experiments/EXP007/held_out.csv.gz','rt') as f:
    rows=[r for r in csv.DictReader(f) if r['home']=='5000' and r['session'] in ('1','2')]
assert len(rows)==240
with (here/'inputs.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(['id','home','session','event','label','recovery','adc_v','adc_i','temp'])
    items=[];previous=None
    for i,r in enumerate(rows,1):
        v=round(float(r['vrms_v'])*4095/260);a=round(float(r['irms_a'])*4095/20)
        event=r['event'];sess=int(r['session']);reset=sess!=previous
        recovery=int(not reset and last_event!='normal' and event=='normal')
        writer.writerow([i,5000,sess,event,r['anomaly'],recovery,v,a,r['temp_c']])
        items.append('{%d,%d,%.12ef,%d},'%(v,a,float(r['temp_c']),reset))
        previous=sess;last_event=event
Path(sys.argv[1]).write_text((here/'probe.template').read_text().replace('INPUT_ROWS','\n'.join(items)))
