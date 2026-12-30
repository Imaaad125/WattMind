"""Validate integrated replay and actual process-task decisions from the saved UART."""
import json
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'jalon3/experiments/EXP007'
assert 'PROBE,n=2920,wrong=0' in (out/'target.serial').read_text()
trace={}
for line in (out/'stimulus.serial').read_text().splitlines():
    if line.startswith('TRANS,'):
        _,seq,p,ai,alarm,us=line.split(',')
        trace[int(seq)]=(float(p),int(ai),int(alarm),int(us))
for n in range(3,20):
    high=n==7 or 12<=n<18
    assert trace[n][1]==int(high) and trace[n][2]==int(high),(n,trace[n])
for n in [7,12]:assert 0<trace[n][3]<=2_000_000
print(json.dumps({'scope':'[I] QEMU, first high ADC sample to completed EXP007 decision','spike_delay_ms':trace[7][3]/1000,'overload_delay_ms':trace[12][3]/1000,'normal_w':trace[6][0],'critical_w':trace[7][0],'correct_recovery_windows':[8,18]},indent=2))
