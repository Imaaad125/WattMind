"""Run with python run.py; outputs are local to EXP004."""
import hashlib
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix

OUT = Path(__file__).resolve().parent
DATA = OUT.parents[1] / 'models/EXP002'
PARAM = dict(n_estimators=48, max_depth=8, min_samples_leaf=4, random_state=2303, n_jobs=1)


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2) + '\n')


def load(split):
    path = DATA / (split + '.csv')
    d = pd.read_csv(path)
    assert d.split.eq(split).all()
    groups = d.groupby(['home', 'session'], sort=False)
    assert groups.ts_utc.apply(lambda t: pd.to_datetime(t).is_monotonic_increasing and t.is_unique).all()
    x = d[['vrms_v', 'irms_a', 'power_w', 'temp_c']].copy()
    for col in ['power_w', 'temp_c', 'vrms_v']:
        for window in [1, 5, 30]:
            past = groups[col].transform(lambda s: s.shift().rolling(window, min_periods=1).mean())
            x[f'{col}_delta{window}'] = (d[col] - past).fillna(0)
    return d, x, hashlib.sha256(path.read_bytes()).hexdigest()


def fit(x, d, weight):
    weights = np.where(d.event.isin(['spike', 'overload']), weight, 1)
    return RandomForestClassifier(**PARAM).fit(x, d.anomaly, sample_weight=weights)


def metrics(d, score, cutoff):
    p = score >= cutoff
    tn, fp, fn, tp = confusion_matrix(d.anomaly, p, labels=[0, 1]).ravel().tolist()
    result = dict(tn=tn, fp=fp, fn=fn, tp=tp, precision=tp/max(1,tp+fp),
                  recall=tp/max(1,tp+fn), f1=2*tp/max(1,2*tp+fp+fn))
    for event in ['overload', 'spike']:
        mask = d.event.eq(event).to_numpy()
        result[event] = float(p[mask].mean()) if mask.any() else None
        result[event+'_n'] = int(mask.sum())
    return result


def households(d, scores, cutoff):
    return {str(h): metrics(d.iloc[idx], scores[idx], cutoff)
            for h, idx in d.groupby('home').indices.items()}


def rank(m):
    critical = min(m['overload'], m['spike'])
    return critical >= .95, m['f1'] - 2*max(0, .95-critical)


train, x, digest = load('train')
scores = {}
grid = []
best = {}
by_home = {}
for weight in [1, 2]:
    pred = np.full(len(train), np.nan)
    for home in train.home.unique():
        held = train.home.eq(home)
        model = fit(x[~held], train[~held], weight)
        pred[held] = model.predict_proba(x[held])[:, 1]
    assert np.isfinite(pred).all()
    scores[weight] = pred
    trials = []
    for step in range(29):
        cutoff = (4+step)/40
        trials.append(dict(weight=weight, cutoff=cutoff, **metrics(train, pred, cutoff)))
    grid.extend(trials)
    best[weight] = max(trials, key=rank)
    by_home[f'oof_weight_{weight}'] = households(train, pred, best[weight]['cutoff'])

chosen = max(best.values(), key=rank)
weight, cutoff = chosen['weight'], chosen['cutoff']
save('frozen.json', dict(weight=weight, cutoff=cutoff, forest=PARAM, features=list(x),
                         train_sha256=digest, python=platform.python_version(),
                         sklearn=sklearn.__version__, pandas=pd.__version__, numpy=np.__version__))
pd.DataFrame(grid).to_csv(OUT/'thresholds.csv', index=False)
model = fit(x, train, weight)
joblib.dump(model, OUT/'frozen.joblib', compress=3)
valid, v, valid_digest = load('validation')
assert set(valid.home).isdisjoint(train.home)
pred = model.predict_proba(v)[:, 1]
result = metrics(valid, pred, cutoff)
by_home['validation'] = households(valid, pred, cutoff)
for split, d, columns in [('oof', train, scores), ('validation', valid, {weight:pred})]:
    rows = d[['home','session','ts_utc','anomaly','event']].copy()
    for w, s in columns.items():
        rows[f'score_w{w}'] = s
        rows[f'decision_w{w}'] = (s >= best[w]['cutoff']).astype(int)
    rows.to_csv(OUT/(split+'.csv'), index=False)
save('per_household.json', by_home)
save('metrics.json', dict(oof=best, validation=result, validation_sha256=valid_digest))
print(json.dumps(dict(oof=best, validation=result), indent=2))
