import json,re,struct
from pathlib import Path
base=Path(__file__).resolve().parent
src=(base/'model_data.h').read_text()
nodes=[list(map(int,x.split(','))) for x in re.findall(r'^  \{([0-9,-]+)\}',src,re.M)]
roots=list(map(int,re.search(r'roots\[\]=\{([^}]+)',src)[1].split(',')))
limit=int(re.search(r'sum>=(\d+)',src)[1])
bias,trees=json.loads((base/'forecast.json').read_text())
def fl(x):return struct.unpack('f',struct.pack('f',x))[0]
def encode(x,a,b):
    return int(fl(min(255,max(0,fl(fl(fl(fl(x)-a)*255)/(b-a))))+.5))-128
def predict(d):
    keys=['vrms_v','irms_a','power_w','temp_c']
    if any(d.get(k) is None for k in keys):return None
    x=[encode(d[k],a,b) for k,(a,b) in zip(keys,[(0,260),(0,20),(0,4680),(-40,80)])]
    score=0
    for n in roots:
        while nodes[n][2]>=0:
            l,r,f,t,_=nodes[n]
            n=l if x[f]<=t else r
        score+=nodes[n][4]
    return int(score>=limit)
def forecast(x):
    y=bias
    for tree in trees:
        i=0
        while tree[i][2]:
            f,t,l,r,_=tree[i]
            i=l if x[f]<=t else r
        y+=tree[i][4]
    return y
