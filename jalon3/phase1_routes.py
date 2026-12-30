"""Stateless EXP006 evaluator shared by Fog and Cloud."""
from fastapi import APIRouter
from pydantic import BaseModel, Field, FiniteFloat
from phase1_inference import predict_history

router=APIRouter()
class Sample(BaseModel):
    vrms_v:FiniteFloat=Field(ge=0,le=260)
    irms_a:FiniteFloat=Field(ge=0,le=20)
    power_w:FiniteFloat=Field(ge=0,le=4680)
    temp_c:FiniteFloat=Field(ge=-40,le=80)

class Window(BaseModel):
    readings:list[Sample]=Field(min_length=1,max_length=33)

@router.post('/predict/EXP006/window')
def exp006(data:Window):
    """Supply consecutive valid windows from one boot after the last reset, oldest first."""
    return dict(model='EXP006',anomaly=predict_history([s.model_dump() for s in data.readings]))

@router.post('/predict/EXP007/window')
def exp007(data:Window):
    from exp007_inference import predict_history as score
    return dict(model='EXP007',anomaly=score([s.model_dump() for s in data.readings]))
