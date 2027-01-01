"""Emit a scratch-only firmware queue injector for the seven archived exceptions."""
from pathlib import Path
import sys
import pandas as pd
out=Path(__file__).resolve().parent
d=pd.read_csv(out.parents[2]/'jalon3/experiments/EXP007/held_out.csv.gz')
rows=[]
for e in pd.read_csv(out/'exceptions.csv').itertuples():
    g=d[(d.home==e.home)&(d.session==e.session)].reset_index(drop=True)
    for i,r in g.iloc[:e.start+e.duration].iterrows():
        rows.append('{%d,%d,%d,%.9ff,%.9ff,%.9ff},'%(e.session,i+1,i-e.start,r.vrms_v,r.irms_a,r.temp_c))
src="""struct Trial {int session,seq,offset;float v,i,t;};
static const Trial trials[] = {
"""+'\n'.join(rows)+"""
};
static void recoveryTest() {
  xTaskCreate(processTask,"proc",8192,nullptr,3,nullptr);
  int64_t onset=0;
  for(const Trial &s: trials){
    if(s.offset==0)onset=esp_timer_get_time();
    if(s.offset>=0){
      const int64_t due=onset+1000000LL*(s.offset+1);
      while(esp_timer_get_time()<due)vTaskDelay(1);
    }
    uint64_t now=nowMs();
    Temp t{s.t,now,true};
    Window w{now,(uint32_t)s.seq,1000,s.v,s.i,true};
    xQueueOverwrite(qTemp,&t);
    xQueueSend(qWindow,&w,portMAX_DELAY);
    Record r{};
    xQueueReceive(qRecord,&r,portMAX_DELAY);
    if(s.offset>=0)Serial.printf("R2ROW,%d,%d,%d,%d,%lld\\n",s.session,s.offset+1,r.temporal,r.alert,esp_timer_get_time()-onset);
  }
  Serial.println("R2_DONE");
}
"""
Path(sys.argv[1]).write_text(src)
