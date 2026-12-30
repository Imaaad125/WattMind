"""Runtime reader for the frozen EXP006 lossless indices and float32 payloads."""
from pathlib import Path
import struct
from functools import lru_cache
from phase1_features import FIELDS,vector

@lru_cache(maxsize=1)
def model():
    raw=(Path(__file__).resolve().parent/'edge/exp006.bin').read_bytes()
    count,trees,bias=struct.unpack_from('<HHd',raw)
    roots=struct.unpack_from('<'+'H'*trees,raw,12)
    nodes=list(struct.iter_unpack('<fHBx',raw[12+2*trees:]))
    if len(nodes)!=count:raise ValueError('Invalid node count')
    return bias,roots,nodes

def decision(features):
    bias,roots,nodes=model()
    for idx in roots:
        while True:
            value,right,column=nodes[idx]
            if column==255:
                bias+=value
                break
            idx+=1 if features[column]<=value else right
    return bias>=0

def float32(n):return struct.unpack('<f',struct.pack('<f',n))[0]

def predict_history(records):
    window=[[float32(row[key]) for key in FIELDS] for row in records[-33:]]
    return int(decision([float32(v) for v in vector(window)]))

def matching_window(by_seq, current):
    """Require the history actually seen by the Edge when its length was transmitted."""
    required=current.get('ai_history')
    if required is not None and (type(required) is not int or not 1 <= required <= 33):
        return []
    window=[]
    seq=current['seq']
    for k in range(seq,max(0,seq-(required or 33)),-1):
        row=by_seq.get(k)
        if not row or row['quality']!='ok':break
        window.append(row)
    return window[::-1] if required is None or len(window)==required else []
