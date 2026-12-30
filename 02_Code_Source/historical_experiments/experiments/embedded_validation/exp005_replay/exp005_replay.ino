#include <Arduino.h>
#include <esp_timer.h>
#include "runner.h"
void setup() {
    Serial.begin(115200);
    delay(500);
    Serial.printf("heap_before=%u\n", ESP.getFreeHeap());
    replay([](){return esp_timer_get_time();},true);
    Serial.printf("heap_after=%u\n", ESP.getFreeHeap());
}
void loop(){ delay(1000); }
