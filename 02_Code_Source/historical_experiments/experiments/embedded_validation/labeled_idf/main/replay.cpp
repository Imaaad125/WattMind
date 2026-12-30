#include <cstdio>
#include "esp_timer.h"
#include "esp_heap_caps.h"
#include "features.h"
#include "inference.h"
struct Sample {int home,session;float values[4];};
static const Sample records[]={
#include "inputs.inc"
};
extern "C" void app_main() {
    History state;
    for(unsigned i=0;i<sizeof(records)/sizeof(records[0]);i++) {
        const auto &r=records[i];
        float x[13];
        state.decode(r.home,r.session,r.values,x);
        if(i==0) for(int n=0;n<32;n++){volatile bool warm=detect_anomaly(x);(void)warm;}
        auto t=esp_timer_get_time();
        volatile bool decision=detect_anomaly(x);
        auto elapsed=esp_timer_get_time()-t;
        std::printf("EXP005,%u,%d,%d,%d,%lld\n",i,r.home,r.session,int(decision),(long long)elapsed);
    }
    std::printf("EXP005_DONE,min_heap=%u\n",(unsigned)heap_caps_get_minimum_free_size(MALLOC_CAP_8BIT));
}
