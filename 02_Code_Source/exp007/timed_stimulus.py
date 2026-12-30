"""Scratch-build hook. Only ADC and DHT inputs and UART observations are instrumented."""
import sys
from pathlib import Path
p=Path(sys.argv[1])/'sketch.ino'
s=p.read_text().replace('static TaskHandle_t acquireHandle;', 'static TaskHandle_t acquireHandle;\nstatic volatile int64_t transitionUs;')
s=s.replace('dht.setup(PIN_T, DHTesp::DHT22);','/* modeled DHT input */').replace('float c = dht.getTemperature();','float c = 24;')
s=s.replace('int v = analogRead(PIN_V), i = analogRead(PIN_I);','''// 12-bit potentiometer inputs; six normal windows, one spike, recovery, sustained overload.
    bool high = interval==6 || (interval>=11 && interval<17);
    int v=3604, i=high?4095:408;
    if(n==0 && (interval==6 || interval==11)) transitionUs=esp_timer_get_time();''')
s=s.replace('    r.infer_us = micros() - before;', '''    r.infer_us = micros() - before;
    Serial.printf("TRANS,%u,%.3f,%d,%d,%lld\\n",r.seq,r.p,r.temporal,int(r.alert),(long long)(esp_timer_get_time()-transitionUs));''')
p.write_text(s)
