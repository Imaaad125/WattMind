#include <cstdio>
#include <cmath>
#include <cstdlib>
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_heap_caps.h"
#include "exp006.h"
struct Row { float raw[4]; bool reset,expected; };
constexpr Row rows[]={
#include "inputs.h"
};
static TaskHandle_t volatile watched;
static unsigned allocations;
extern "C" void esp_heap_trace_alloc_hook(void*, size_t, uint32_t){
  if(watched && !xPortInIsrContext() && xTaskGetCurrentTaskHandle()==watched) ++allocations;
}
static void probe(void*){
  static exp006::History h;
  float features[40];unsigned n=0,wrong=0;double mean=0,m2=0;
  h.features(rows[0].raw,features);
  for(int i=0;i<32;++i){volatile bool p=exp006::decision(features);(void)p;}
  watched=xTaskGetCurrentTaskHandle();
  void *control=heap_caps_malloc(64,MALLOC_CAP_8BIT);
  if(!control || allocations==0)abort();
  heap_caps_free(control);allocations=0;
  auto before=heap_caps_get_free_size(MALLOC_CAP_8BIT);
  for(auto &r:rows){
    if(r.reset)h.reset();
    auto start=esp_timer_get_time();
    h.features(r.raw,features);volatile bool p=exp006::decision(features);
    auto us=esp_timer_get_time()-start;
    wrong+=(p!=r.expected);++n;
    double delta=us-mean;mean+=delta/n;m2+=delta*(us-mean);
    if(n%1000==0)vTaskDelay(1);
  }
  watched=nullptr;
  printf("TARGET,n=%u,wrong=%u,mean_us=%.4f,sd_us=%.4f,heap_before=%u,heap_after=%u,allocations=%u,history=%u,features=%u,stack_free_min=%u,stack_reserved=4096\n",n,wrong,mean,sqrt(m2/(n-1)),unsigned(before),unsigned(heap_caps_get_free_size(MALLOC_CAP_8BIT)),allocations,unsigned(sizeof(h)),unsigned(sizeof(features)),unsigned(uxTaskGetStackHighWaterMark(nullptr)));
  if(wrong || allocations)abort();
  puts("TARGET_DONE");vTaskDelete(nullptr);
}
extern "C" void app_main(){if(xTaskCreate(probe,"replay",4096,nullptr,3,nullptr)!=pdPASS)abort();}
