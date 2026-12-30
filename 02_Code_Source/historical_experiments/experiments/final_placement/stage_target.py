"""Stage private workstation projects from the canonical firmware; do not put credentials in git."""
import csv
import shutil
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
rows=list(csv.DictReader((root/'evidence/historical_21dec/S123_20261221_182524/live.csv').open()))
for mode in ('live','replay'):
    out=here/'workstation'/mode
    project=out/mode
    project.mkdir(parents=True,exist_ok=True)
    s=(root/'edge/sketch.ino').read_text()
    marker='    uint32_t before = micros();'
    if mode=='replay':
        (project/'inputs.h').write_text('static const float inputs[][4]={\n'+''.join('{'+','.join(float(row[k]).hex()+'f' for k in ('vrms_v','irms_a','power_w','temp_c'))+'},\n' for row in rows)+'};\n')
        s='#include "inputs.h"\n'+s
        s=s.replace(marker,'''    if (r.seq>932) continue;
    const float *v=inputs[r.seq-1];
    w.v=r.v=v[0]; w.i=r.i=v[1]; p=r.p=v[2]; t.c=r.t=v[3]; tv=r.tempValid=true; w.valid=r.valid=true;
'''+marker)
    s=s.replace('    r.infer_us = micros() - before;', '''    r.infer_us = micros() - before;
    if (r.ai>=0) Serial.printf("BENCH,%s,%lu,S3,%d,%llu,%lu\\n",boot,(unsigned long)r.seq,r.ai,(unsigned long long)(nowMs()-w.end),(unsigned long)w.duration);''')
    s=s.replace('  if (!strcmp(topic, ackTopic)) {','''  if (!strcmp(topic,"m2i2a/equipe13/fog/meter01/bench_result")) {
    if(strcmp(d["boot_id"]|"",boot)) return;
    const uint64_t start=d["uptime_ms"].as<uint64_t>();
    if(start>nowMs()) return;
    Serial.printf("BENCH,%s,%lu,%s,%d,%llu,%lu\\n",boot,(unsigned long)d["seq"].as<uint32_t>(),d["case"].as<const char*>(),d["decision"].as<int>(),(unsigned long long)(nowMs()-start),(unsigned long)d["window_ms"].as<uint32_t>());
    return;
  }
  if (!strcmp(topic, ackTopic)) {''')
    s=s.replace('mqtt.subscribe(modelTopic, 1);','mqtt.subscribe(modelTopic, 1) && mqtt.subscribe("m2i2a/equipe13/fog/meter01/bench_result",1);')
    (project/(mode+'.ino')).write_text(s)
    for file in ['model_data.h','libraries.txt']:shutil.copyfile(root/'edge'/file,project/file)
    shutil.copyfile(root/'edge/diagram.json',out/'diagram.json')
    (out/'wokwi.toml').write_text(f'[wokwi]\nversion = 1\nfirmware = "build/{mode}.ino.bin"\nelf = "build/{mode}.ino.elf"\n')
