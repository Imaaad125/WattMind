"""Create an isolated ESP32 sketch with durable parameter revision + value."""
import shutil
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parents[1]/'edge'
out=here/'persistent_edge'
out.mkdir(exist_ok=True)
s=(src/'sketch.ino').read_text()
def replace(before,after):
    global s
    assert s.count(before)==1
    s=s.replace(before,after)
replace('#include <PubSubClient.h>','#include <PubSubClient.h>\n#include <Preferences.h>')
replace('struct Record {','''// Initialized before task creation. The MQTT task alone writes NVS.
static Preferences cfgStore;
static Config bootConfig{0, INITIAL_LIMIT};
static uint32_t acceptedRevision=0;
static bool configWritable=false;
struct Record {''')
replace('Config cfg{0, INITIAL_LIMIT};','Config cfg=bootConfig;')
replace('    static uint32_t accepted = 0;','')
replace('c.rev <= accepted','!configWritable || c.rev <= acceptedRevision')
replace('    accepted = c.rev;','''    if (cfgStore.putBytes("active",&c,sizeof(c)) != sizeof(c)) return;
    acceptedRevision = c.rev;''')
replace('  qTemp = xQueueCreate','''  configWritable=cfgStore.begin("wm13cfg",false);
  if (configWritable && cfgStore.isKey("active")) {
    Config saved{};
    if (cfgStore.getBytes("active",&saved,sizeof(saved))==sizeof(saved) &&
        saved.rev && isfinite(saved.limit) && saved.limit>=100 && saved.limit<=4680) {
      bootConfig=saved;
      acceptedRevision=saved.rev;
    } else fatal("Invalid persisted parameter record");
  }
  qTemp = xQueueCreate''')
(out/'persistent_edge.ino').write_text(s)
for f in ('libraries.txt','model_data.h','diagram.json'):shutil.copyfile(src/f,out/f)
