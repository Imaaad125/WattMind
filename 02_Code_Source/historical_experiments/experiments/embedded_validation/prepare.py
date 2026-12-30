"""Prepare the isolated Arduino replay and portable host feature check."""
from pathlib import Path
import shutil
import pandas as pd
import numpy as np
import json
import hashlib

out = Path(__file__).resolve().parent / 'exp005_replay'
root = out.parents[2]
model = root/'experiments/EXP005'
for filename in ['model.h','inference.h']:
    shutil.copyfile(model/filename,out/filename)
d = pd.read_csv(root/'models/EXP002/validation.csv')
scores = pd.read_csv(model/'development_scores.csv')
keys = ['home','session','ts_utc']
rows = d.merge(scores[keys+['quantized_score','cpp_score']],on=keys,validate='one_to_one')
# Two complete sessions, in saved order. Exact raw decimal inputs round to ESP32 floats.
rows = rows[rows.session.isin([71,76])].copy()
assert len(rows)==400 and rows.home.nunique()==2
cols = ['vrms_v','irms_a','power_w','temp_c']
x = rows[cols].copy()
for col in ['power_w','temp_c','vrms_v']:
    for n in (1,5,30):
        prev=rows.groupby(keys[:2])[col].transform(lambda s:s.shift().rolling(n,min_periods=1).mean())
        x[f'{col}_{n}']=(rows[col]-prev).fillna(0)
def floats(vals):
    return '{'+','.join(float(v).hex()+'f' for v in np.float32(vals))+'}'
lines=[]
for idx,(_,row) in enumerate(rows.iterrows()):
    lines.append('{%d,%d,%s,%s,%d,%d},' % (row.home,row.session,floats(row[cols]),floats(x.iloc[idx]),
        row.quantized_score>=.375,row.cpp_score>=.375))
(out/'fixture.h').write_text('struct Sample {int home,session;float raw[4],ref[13];int python,cpp;};\nconstexpr Sample samples[]={\n'+'\n'.join(lines)+'\n};\n')
rows[keys+['event','quantized_score','cpp_score']].to_csv(out.parent/'manifest.csv',index=False)
print('Model SHA256',hashlib.sha256((out/'model.h').read_bytes()).hexdigest())
