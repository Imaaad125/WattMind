"""Summarize the saved QEMU trace, without running firmware."""
import csv
import json
from pathlib import Path

here=Path(__file__).resolve().parent
log=(here/'raw.serial').read_text()
assert 'MEMORY_DONE' in log
names='trial mode stack_used stack_free allocations requested_bytes heap_before heap_after history_bytes feature_bytes checksum'.split()
rows=[dict(zip(names,map(int,line.split(',')[1:]),strict=True)) for line in log.splitlines() if line.startswith('MEM,')]
assert [(r['trial'],r['mode']) for r in rows]==[(t,m) for t in range(3) for m in range(4)]
with (here/'measurements.csv').open('w') as f:
    writer=csv.DictWriter(f,names);writer.writeheader();writer.writerows(rows)
trials=[]
for trial in range(3):
    control,features,full,positive=rows[trial*4:trial*4+4]
    assert all(r['stack_used']+r['stack_free']==8192 for r in [control,features,full,positive])
    assert positive['allocations']==1 and positive['requested_bytes']==128
    assert full['allocations']==0 and full['heap_before']==full['heap_after']
    trials.append(dict(control_stack=control['stack_used'],feature_stack=features['stack_used'],
        full_stack=full['stack_used'],peak_incremental_heap=0,
        full_minus_control_stack=full['stack_used']-control['stack_used'],
        full_minus_features_stack=full['stack_used']-features['stack_used']))
summary=dict(trials=trials,history_bytes=full['history_bytes'],feature_vector_bytes=full['feature_bytes'],
    full_task_stack_reservation=8192,guideline_bytes=60000,
    max_observed_full_task_stack=max(t['full_stack'] for t in trials))
(here/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary))
