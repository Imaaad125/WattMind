"""Prepare a scratch-only UART replay; original production sources stay separate."""
import csv,gzip,sys
from pathlib import Path
dest=Path(sys.argv[1])
root=Path(__file__).resolve().parent
with gzip.open(root.parent/'jalon3/experiments/EXP007/held_out.csv.gz','rt') as src,(dest/'inputs.h').open('w') as out:
    previous=None
    for r in csv.DictReader(src):
        if int(r['home']) not in (1300,5000,5001):continue
        key=r['home'],r['session']
        values=','.join(format(float(r[k]),'.15e')+'F' for k in ('vrms_v','irms_a','power_w','temp_c'))
        print('{{'+values+'},'+str(int(key!=previous))+','+r['expected']+'},',file=out)
        previous=key
(dest/'phase1_probe.h').write_bytes((root/'probe.h').read_bytes())

source=dest/'sketch.ino'
if source.exists():
    text=source.read_text()
    start=text.index('    Serial.printf("[AI]')
    end=text.index('    if (xQueueSend(qRecord',start)
    source.write_text(text[:start]+text[end:])
