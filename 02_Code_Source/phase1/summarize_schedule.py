"""Summarize the production-task trace with deterministic sensor stimuli under QEMU."""
import csv,json,statistics
from pathlib import Path
p=Path(__file__).parent
raw=(p/'schedule_final.serial').read_text(errors='replace').splitlines()
def samples(prefix):
    return [list(map(int,r.split(',')[1:])) for r in raw if r.startswith(prefix+',') and all(i.isdigit() for i in r.split(',')[1:])]
lat=[r for r in samples('LAT') if len(r)==3]
assert len({r[0] for r in lat})==len(lat)>=100
w=[r for r in samples('WINDOW') if len(r)==6]
s=[r for r in samples('SCHED') if len(r)==9]
assert len(s)>0 and len(w)>=200
us=[r[1] for r in lat]
with (p/'alert_latency.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(['window','first_high_sample_to_LED_us','acquisition_window_ms']);writer.writerows(lat)
summary=dict(scope='[I] ESP32 QEMU 9, DIO/40 MHz; deterministic alternating sensor readings, four actual RTOS tasks; local threshold alarm only',observations=len(us),mean_ms=statistics.mean(us)/1000,sample_sd_ms=statistics.stdev(us)/1000,max_ms=max(us)/1000,over_2s=sum(x>2000000 for x in us),windows=len(w),samples_per_window_range=[min(r[2] for r in w),max(r[2] for r in w)],duration_ms_range=[min(r[1] for r in w),max(r[1] for r in w)],task_order=['acquire','process','temperature','comm'],priorities=s[-1][1:5],minimum_observed_stack_free_bytes=[min(r[i] for r in s) for i in range(5,9)],task_stack_reservations=[3072,4096,3072,8192])
(p/'schedule_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
