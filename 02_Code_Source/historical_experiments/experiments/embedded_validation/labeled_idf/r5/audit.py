"""Summarize saved predictions, linked ELF symbols, prior build and UART logs."""
import csv
import hashlib
import json
import re
import statistics
import subprocess
from pathlib import Path

out = Path(__file__).resolve().parent
target = out.parent
exp = target.parents[1] / 'EXP005'
elf = target / 'build/exp005_labeled.elf'
for line in (target/'artifact_hashes.txt').read_text().splitlines():
    expected, name = line.split()
    assert hashlib.sha256((target/name).read_bytes()).hexdigest() == expected

cutoff = json.loads((exp/'freeze.json').read_text())['selected']['threshold']
result = {}
for cohort in ['development','fresh_synthetic']:
    with (exp/(cohort+'_scores.csv')).open() as f:
        rows = list(csv.DictReader(f))
    assert len(set((r['home'],r['session'],r['ts_utc']) for r in rows)) == len(rows)
    truth = [int(r['anomaly']) for r in rows]
    scores = [[float(r[k]) for r in rows] for k in ['full_score','quantized_score']]
    pred = [[int(s >= cutoff) for s in v] for v in scores]
    summary = {}
    for label,p in zip(['pre_export','exported'],pred):
        tp = sum(y*i for y,i in zip(truth,p))
        summary[label] = dict(accuracy=sum(y==i for y,i in zip(truth,p))/len(p),
                              f1=2*tp/(sum(truth)+sum(p)))
    result[cohort] = dict(n=len(rows),metrics=summary,
        accuracy_loss_pp=100*(summary['pre_export']['accuracy']-summary['exported']['accuracy']),
        f1_loss_pp=100*(summary['pre_export']['f1']-summary['exported']['f1']),
        changed=sum(a!=b for a,b in zip(*pred)),max_score_error=max(abs(a-b) for a,b in zip(*scores)))
sections=subprocess.check_output(['readelf','-SW',elf],text=True)
symbols=subprocess.check_output(['readelf','-sW',elf],text=True)
mapping=[]
for name in ['nodes','roots','ends','records']:
    symbol='_ZL'+str(len(name))+name
    fields=next(s.split() for s in symbols.splitlines() if s.endswith(' '+symbol))
    addr,size,idx=fields[1],int(fields[2],0),int(fields[6])
    section=re.search(r'\[\s*'+str(idx)+r'\]\s+(\S+)',sections)[1]
    mapping.append(dict(name=name,address='0x'+addr,size=size,section=section))
assert all(m['section']=='.flash.rodata' for m in mapping)
result['linked_symbols']=mapping
result['minimum_free_8bit_heap_qemu']=int(re.search(r'EXP005_DONE,min_heap=(\d+)',(target/'target_capture.serial').read_text())[1])
result['model_file_bytes']=(exp/'model.bin').stat().st_size
result['host_joblib_file_bytes']=(exp/'frozen.joblib').stat().st_size
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
