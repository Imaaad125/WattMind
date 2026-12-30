"""Prepare a credential-free graphical Wokwi source project under a new directory."""
from pathlib import Path
import argparse,shutil,json
p=argparse.ArgumentParser()
p.add_argument('destination',type=Path)
args=p.parse_args()
root=Path(__file__).resolve().parents[1]/'jalon3/edge'
dst=args.destination
dst.mkdir(parents=True,exist_ok=False)
for name in ('sketch.ino','model_data.h','exp007.h','exp007_model.h','diagram.json','libraries.txt','wokwi.toml'):
    shutil.copyfile(root/name,dst/name)
source=(dst/'sketch.ino').read_text()
assert '#define WM_ENABLE_MQTT 0' in source and '#define WM_MQTT_PASS ""' in source
ids={p['id'] for p in json.loads((dst/'diagram.json').read_text())['parts']}
assert {'esp','voltage','current','temp','alert'}<=ids
print('PASS seven source/configuration files; offline default, no private header or binaries')
