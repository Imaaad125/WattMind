from fastapi import FastAPI,Query,HTTPException
from pydantic import BaseModel,Field,FiniteFloat
from contextlib import closing
import os,sqlite3,json
from ai import predict,forecast
from fog import DB,connect_db
demo=os.getenv('WM_MODE','demo')=='demo'
path=DB.with_name('demo.db') if demo else DB
path=os.environ.get('WATTMIND_DB',path)
connect_db(path).close()
app=FastAPI(title='WattMind • NEXUS 13',version='2.0')
def rows(sql,*args):
    with closing(sqlite3.connect(path)) as db:return db.execute(sql,args).fetchall()
@app.get('/health')
def health():
    status=rows('SELECT online,observed FROM device_state WHERE device=?','meter01')
    return dict(device_status=('Online' if status[0][0] else 'Offline') if status else 'Unknown',
                status_observed=status[0][1] if status else None,mode='Simulation' if demo else 'EMQX database',model='EXP-002',records=rows('select count(*) from readings')[0][0],gap_reports=rows('select count(*) from gaps')[0][0])
@app.get('/measurements')
def measurements(limit:int=Query(120,ge=1,le=1000)):
    data=[]
    for body,received in rows('select body,received from readings order by rowid desc limit ?',limit):
        d=json.loads(body)
        d['temporal_prediction']=None
        d.update(fog_prediction=predict(d),received=received)
        data.append(d)
    # Reconstruct recent records by acquisition sequence even after out-of-order arrival.
    from phase1_inference import predict_history,matching_window
    from exp007_inference import predict_history as predict007
    for boot in {item['boot_id'] for item in data}:
        items=[item for item in data if item['boot_id']==boot]
        by_seq={}
        # Bound each indexed query to the model history, including sparse replays.
        for item in items:
            seq=item['seq']
            if any(k not in by_seq for k in range(max(1,seq-32),seq+1)):
                for body, in rows('select body from readings where device=? and boot=? and seq between ? and ?',item['device'],boot,max(1,seq-32),seq):
                    record=json.loads(body)
                    by_seq[record['seq']]=record
            window=matching_window(by_seq,item)
            item['fog_exp007']=predict007(window) if window else None
            item['fog_exp006']=predict_history(window) if window else None
    history=[]
    previous=None
    for item in reversed(data):
        if previous!=(item['boot_id'],item['seq']-1):history=[]
        if item['quality']=='ok':
            history.append(item)
            history=history[-31:]
            if len(history)==31 or len(history)==item['seq']:
                item['temporal_prediction']=predict_window(history)['anomaly']
        else:history=[]
        previous=(item['boot_id'],item['seq'])
    return data
@app.get('/measurements/latest')
def latest():
    data=measurements(1)
    if not data:raise HTTPException(404,'Waiting for telemetry')
    return data[0]
@app.get('/alerts')
def alerts():
    return [json.loads(b) for b, in rows("select body from readings where json_extract(body,'$.alert')=1 order by rowid desc limit 100")]
@app.get('/progress')
def progress():
    return [dict(boot_id=b,committed=n) for b,n in rows('select boot,upto from progress order by rowid desc limit 20')]
class Meter(BaseModel):
    vrms_v:FiniteFloat=Field(ge=0,le=260)
    irms_a:FiniteFloat=Field(ge=0,le=20)
    power_w:FiniteFloat=Field(ge=0,le=4680)
    temp_c:FiniteFloat=Field(ge=-40,le=80)
@app.post('/predict')
def infer(m:Meter):
    return dict(anomaly=predict(m.model_dump()),model='EXP-002')
class Hour(BaseModel):
    hour:int=Field(ge=0,le=23)
    weekday:int=Field(ge=0,le=6)
    month:int=Field(ge=1,le=12)
    past_wh:list[FiniteFloat]=Field(min_length=6,max_length=6,description='Wh at lags 1, 2, 3, 24, 48 and 168 hours')
@app.post('/forecast')
def hourly(h:Hour):
    if min(h.past_wh)<0:raise HTTPException(422,'Energy must be nonnegative')
    return dict(wh=forecast([h.hour,h.weekday,h.month,*h.past_wh]))

from temporal import predict_window
class Sequence(BaseModel):
    readings:list[Meter]=Field(min_length=1,max_length=31)
@app.post('/predict/window')
def sequence(data:Sequence):
    """Ordered consecutive valid readings of a single boot, oldest first."""
    return predict_window([r.model_dump() for r in data.readings])

from phase1_routes import router as exp006_router
app.include_router(exp006_router)
