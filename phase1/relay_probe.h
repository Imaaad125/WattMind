// MQTT transport adapter for a private loopback TLS test. All revision checks,
// application, NVS writes and ACK construction remain in the firmware.
static void recoveryTest(){
  if(xTaskCreate(processTask,"process",4096,nullptr,2,nullptr)!=pdPASS)abort();
  Serial.println("BRIDGE_READY");
  uint32_t seq=0;
  for(;;){
    if(!Serial.available()){delay(1);continue;}
    char body[256];size_t n=Serial.readBytesUntil('\n',body,sizeof(body)-1);
    if(!n)continue;
    callback(modelTopic,(byte*)body,n);
    uint64_t now=nowMs(); Temp t{25,now,true};xQueueOverwrite(qTemp,&t);
    Window w{now,++seq,1000,230,11,true};Record r;
    if(xQueueSend(qWindow,&w,100)!=pdPASS || xQueueReceive(qRecord,&r,100)!=pdPASS)abort();
    serviceBacklog(millis());
    Serial.printf("BRIDGE_REV,%u\n",r.rev);Serial.flush();
  }
}
