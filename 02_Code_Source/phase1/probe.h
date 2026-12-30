#pragma once
struct ProbeRow {float row[4];bool reset,expected;};
static const ProbeRow records[]={
#include "inputs.h"
};
static void run_probe(){
  TaskHandle_t processor;
  if(xTaskCreate(processTask,"process",4096,nullptr,2,&processor)!=pdPASS)abort();
  Record result{};
  uint32_t seq=0;
  auto inject=[&](const ProbeRow& r){
    uint64_t now=nowMs();Temp t{r.row[3],now,true};
    xQueueOverwrite(qTemp,&t);
    Window w{now,++seq,1000,r.row[0],r.row[1],true};
    if(xQueueSend(qWindow,&w,100)!=pdPASS || xQueueReceive(qRecord,&result,100)!=pdPASS)abort();
  };
  for(unsigned i=0;i<32;++i)inject(records[i]);
  unsigned n=0,wrong=0;double mean=0,m2=0;
  const unsigned heap=ESP.getFreeHeap();unsigned minimum=heap;
  for(auto &r:records){
    if(r.reset)++seq; // skipped acquisition interval resets the production history
    inject(r);
    wrong+=result.temporal!=int(r.expected);
    ++n;double delta=result.infer_us-mean;
    mean+=delta/n;m2+=delta*(result.infer_us-mean);
    minimum=std::min(minimum,(unsigned)ESP.getFreeHeap());
    if(n%1000==0){Serial.printf("BATCH,%u,%u\n",n,wrong);delay(1);}
  }
  Serial.printf("TIMING,n=%u,mean_us=%.4f,sd_us=%.4f\n",n,mean,sqrt(m2/(n-1)));
  Serial.printf("MEM,heap=%u,min=%u,stack_free=%u,reserved=4096,history=%u\n",heap,minimum,unsigned(uxTaskGetStackHighWaterMark(processor)),unsigned(sizeof(exp007::History)));
  Serial.printf("PROBE,n=%u,wrong=%u\n",n,wrong); Serial.flush();
}
