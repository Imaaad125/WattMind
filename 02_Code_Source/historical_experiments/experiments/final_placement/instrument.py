import hashlib
import resource
import time
from pathlib import Path
from fastapi import FastAPI
from ai import predict
from cloud import Meter

app=FastAPI()
@app.post('/predict')
def evaluate(m:Meter):
    d=m.model_dump()
    start=time.perf_counter_ns()
    decision=predict(d)
    end=time.perf_counter_ns()
    return {'anomaly':decision,'inference_ns':end-start}

@app.get('/info')
def info():
    usage=resource.getrusage(resource.RUSAGE_SELF)
    return dict(sha256=hashlib.sha256(Path('/service/model_data.h').read_bytes()).hexdigest(),
                peak_rss_kib=usage.ru_maxrss,cpu_seconds=usage.ru_utime+usage.ru_stime)
