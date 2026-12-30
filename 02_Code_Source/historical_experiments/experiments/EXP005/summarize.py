"""Summarize saved EXP005 evidence without retraining or selecting a new model."""
import json
from pathlib import Path

import joblib
import pandas as pd

out = Path(__file__).resolve().parent
config = json.loads((out/'freeze.json').read_text())
selected = config['selected']['name']
groups = joblib.load(out/'frozen.joblib')
stats = {}
for name in ['development', 'fresh_synthetic']:
    rows = pd.read_csv(out/(name+'_scores.csv'))
    by_home = {}
    for home, part in rows.groupby('home'):
        pos = part.quantized_score >= config['selected']['threshold']
        y = part.anomaly.astype(bool)
        tp = int((pos & y).sum())
        fp = int((pos & ~y).sum())
        fn = int((~pos & y).sum())
        by_home[str(home)] = {'f1':2*tp/(2*tp+fp+fn)}
        for event in ['spike','overload']:
            mask = part.event == event
            by_home[str(home)][event] = [int(pos[mask].sum()), int(mask.sum())]
    stats[name] = by_home
# Three 30-window histories (P,T,V). Variation/specialist also use five
# prior currents and two prior increments for each of P and I.
extra = 9 if selected in ('variation','specialist') else 0
stats['resource_estimates'] = dict(float32_history_bytes=(90+extra)*4,
    extra_history_vs_exp003_bytes=extra*4,feature_vector_bytes=(17 if extra else 13)*4,
    worst_case_tree_comparisons=sum(t.tree_.max_depth for group in groups for t in group),
    scope='[E] history and features only; excludes indices, sums, stack, allocator and runtime')
(out/'households_and_resources.json').write_text(json.dumps(stats,indent=2)+'\n')
