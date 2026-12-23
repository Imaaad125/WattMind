"""Stateless inference for isolated S1 deployment."""
from fastapi import FastAPI,HTTPException
from ai import predict,forecast
from pydantic import BaseModel,Field,FiniteFloat
app=FastAPI(title='WattMind inference',version='2.0')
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
@app.get('/health')
def health():return {'model':'EXP002','status':'ready'}
