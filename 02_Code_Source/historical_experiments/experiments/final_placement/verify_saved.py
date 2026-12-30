"""Verify saved results and regenerate paced_bytes_per_min.csv without running services."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
root = here.parents[1]
hist = root / 'evidence/historical_21dec'
live = pd.read_csv(hist/'S123_20261221_182524/live.csv')
edge = pd.read_csv(hist/'wp4_checks/validation932.csv')
fields = ['vrms_v', 'irms_a', 'power_w', 'temp_c']
assert np.array_equal(live[fields], edge[fields])
assert np.array_equal(live.id, edge.seq)
metadata = json.loads((here/'metadata.json').read_text())
for filename in ['edge/model_data.h','model_data.h']:
    assert hashlib.sha256((root/filename).read_bytes()).hexdigest() == metadata['model_sha256']
assert hashlib.sha256((hist/'S123_20261221_182524/live.csv').read_bytes()).hexdigest() == metadata['input_sha256']
for filename,n in [('raw.csv',932),('paced.csv',100)]:
    data = pd.read_csv(here/filename)
    assert set(data.case) == {'S1','S2'}
    for case,g in data.groupby('case'):
        assert np.array_equal(g.seq,edge.seq.iloc[:n])
        assert np.array_equal(g.decision,edge.edge_ai.iloc[:n])
        assert (g.roundtrip_ms >= g.decision_ready_ms).all()
        assert (g.decision_ready_ms >= g.pure_ms).all()
    print(filename, 2*n, 'aligned decisions verified')
timing=json.loads((here/'paced_metadata.json').read_text())
assert all(9.9 <= timing[c+'_last_completion_s'] < 10 for c in ['S1','S2'])
traffic=data.groupby('case')[['mqtt_up','mqtt_down','http_up','http_down']].sum()*6
traffic.to_csv(here/'paced_bytes_per_min.csv')
print(traffic.to_string())
