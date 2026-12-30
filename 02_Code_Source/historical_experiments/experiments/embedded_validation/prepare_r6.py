"""Stage two isolated production-firmware copies; private settings stay local."""
from pathlib import Path
import shutil
import json
here = Path(__file__).resolve().parent
source = here.parents[1]/'edge'
for seconds in (30,450):
    project = here/f'r6_{seconds}'
    sketch = project/f'r6_{seconds}'
    sketch.mkdir(parents=True,exist_ok=True)
    text=(source/'sketch.ino').read_text()
    marker='    uint32_t now = millis();\n    if (MQTT_ENABLED)'
    assert text.count(marker)==1
    hook='''
    static bool startedCut=false, endedCut=false;
    static uint32_t cutStart=0;
    if (!startedCut && mqtt.connected() && acked>=10 && count==0) {
      startedCut=true;
      cutStart=now;
      Serial.printf("[CUT] begin ack=%lu ms=%lu\\n",(unsigned long)acked,(unsigned long)now);
      if (USE_TLS) secure.stop(); else plain.stop();
      subscribed=false;
    }
    if (startedCut && !endedCut) {
      if (now-cutStart < DURATION_MS) {
        vTaskDelay(pdMS_TO_TICKS(20));
        continue;
      }
      endedCut=true;
      Serial.printf("[CUT] end pending=%lu ms=%lu\\n",(unsigned long)count,(unsigned long)now);
    }
'''
    text=text.replace(marker,'    uint32_t now = millis();\n'+hook.replace('DURATION_MS',str(seconds*1000)+'UL')+'    if (MQTT_ENABLED)')
    text=text.replace('  count++;','  count++;\n  Serial.printf("[BUFFER] seq=%lu pending=%lu\\n",(unsigned long)r.seq,(unsigned long)count);',1)
    text=text.replace('    extendGap(r.seq, r.seq);','    Serial.printf("[RING_DROP] seq=%lu\\n",(unsigned long)r.seq);\n    extendGap(r.seq, r.seq);')
    (sketch/(sketch.name+'.ino')).write_text(text)
    for name in ['libraries.txt','model_data.h']: shutil.copyfile(source/name,sketch/name)
    shutil.copyfile(source/'diagram.json',project/'diagram.json')
    (project/'wokwi.toml').write_text((here/'wokwi.toml').read_text().replace('exp005_replay',sketch.name))
