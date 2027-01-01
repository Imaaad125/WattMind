from pathlib import Path
import sys,shutil
dest=Path(sys.argv[1])
shutil.copy(sys.argv[2],dest/'recovery.h')
p=dest/'sketch.ino'
s=p.read_text().replace('void setup() {','#include "recovery.h"\nvoid setup() {')
a=s.index('  char buf[1024];');b=s.index('\n}',a)
s=s[:a]+'''  Serial.print("PUBLICATION,");Serial.print(topic);Serial.print(",");
  serializeJson(doc,Serial);Serial.println();return true;'''+s[b:]
s=s.replace('  if (xTaskCreate(acquireTask','  recoveryTest();return;\n  if (xTaskCreate(acquireTask')
p.write_text(s)
