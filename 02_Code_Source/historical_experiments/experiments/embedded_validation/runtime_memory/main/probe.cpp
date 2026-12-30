#include <cstdio>
#include <cstdlib>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_heap_caps.h"
#include "features.h"
#include "inference.h"

static constexpr unsigned stack_bytes=8192, windows=96;
static TaskHandle_t volatile watched=nullptr;
static volatile unsigned allocations, bytes_requested, results;
static size_t free_before, free_after;
extern "C" void esp_heap_trace_alloc_hook(void*, size_t size, uint32_t) {
    if (watched && !xPortInIsrContext() && xTaskGetCurrentTaskHandle()==watched) {
        ++allocations;
        bytes_requested+=size;
    }
}
static __attribute__((noinline)) void workload(bool evaluate) {
    History history;
    float features[13];
    for(unsigned i=0;i<windows;i++) {
        float current=(i%12<4)?12.0f:2.0f;
        const float raw[]={230.0f,current,207.0f*current,25.0f};
        history.decode(1,i/48,raw,features);
        if(evaluate) results+=detect_anomaly(features);
        else results+=features[4]>0;
    }
}
static void worker(void *arg) {
    const int mode=*static_cast<int*>(arg);
    allocations=bytes_requested=results=0;
    free_before=heap_caps_get_free_size(MALLOC_CAP_8BIT);
    watched=xTaskGetCurrentTaskHandle();
    if(mode==1 || mode==2) workload(mode==2);
    if(mode==3) {
        void *p=heap_caps_malloc(128,MALLOC_CAP_8BIT);
        if(!p) abort();
        heap_caps_free(p);
    }
    watched=nullptr;
    free_after=heap_caps_get_free_size(MALLOC_CAP_8BIT);
    vTaskSuspend(nullptr);
}
extern "C" void app_main() {
    for(int trial=0;trial<3;trial++) for(int mode=0;mode<4;mode++) {
        TaskHandle_t task;
        if(xTaskCreatePinnedToCore(worker,"probe",stack_bytes,&mode,5,&task,0)!=pdPASS) abort();
        while(eTaskGetState(task)!=eSuspended) vTaskDelay(1);
        unsigned remaining=uxTaskGetStackHighWaterMark(task);
        std::printf("MEM,%d,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",trial,mode,
                    stack_bytes-remaining,remaining,(unsigned)allocations,(unsigned)bytes_requested,
                    (unsigned)free_before,(unsigned)free_after,(unsigned)sizeof(History),
                    (unsigned)(13*sizeof(float)),(unsigned)results);
        vTaskDelete(task);
    }
    std::puts("MEMORY_DONE");
}
