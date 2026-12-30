"""Scratch-only scheduling trace; replace sensors with deterministic stimuli."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'sketch.ino';s=p.read_text()
s=s.replace('static TaskHandle_t acquireHandle;', 'static TaskHandle_t acquireHandle,processHandle,tempHandle,commHandle;\nstatic volatile int64_t stimulusStart;')
s=s.replace('dht.setup(PIN_T, DHTesp::DHT22);','/* deterministic temperature stimulus */')
s=s.replace('float c = dht.getTemperature();','float c = 25;')
s=s.replace('int v = analogRead(PIN_V), i = analogRead(PIN_I);','''int v = 3610, i = (interval % 2 == 0 ? 3200 : 450);
    if (n==0 && interval%2==0) stimulusStart=esp_timer_get_time();''')
s=s.replace('digitalWrite(PIN_LED, alert ? HIGH : LOW);','''digitalWrite(PIN_LED, alert ? HIGH : LOW);
    if (alert && w.valid && (w.interval%2)==1)
      Serial.printf("LAT,%u,%lld,%u\\n",w.interval,(long long)(esp_timer_get_time()-stimulusStart),w.duration);
    if(w.interval%20==0)Serial.printf("SCHED,%u,%u,%u,%u,%u,%u,%u,%u,%u\\n",w.interval,
        uxTaskPriorityGet(acquireHandle),uxTaskPriorityGet(processHandle),
        uxTaskPriorityGet(tempHandle),uxTaskPriorityGet(commHandle),
        uxTaskGetStackHighWaterMark(acquireHandle),uxTaskGetStackHighWaterMark(processHandle),
        uxTaskGetStackHighWaterMark(tempHandle),uxTaskGetStackHighWaterMark(commHandle));''')
for name,handle in [('process','processHandle'),('temperature','tempHandle'),('comm','commHandle')]:
    import re
    s=re.sub(r'(xTaskCreate\('+name+r'Task,[^)]*), nullptr\)',r'\1, &'+handle+')',s)
s=s.replace('      if (xQueueSend(qWindow', '      Serial.printf("WINDOW,%u,%u,%u,%u,%d,%u\\n",w.interval,w.duration,n,notices,ok,unsigned(xTaskGetTickCount()));\n      if (xQueueSend(qWindow')
p.write_text(s)
