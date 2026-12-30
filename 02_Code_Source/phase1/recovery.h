// Scratch-only QEMU harness. MQTT publish is captured on UART; the peer supplies
// cumulative ACKs. The processing task, queues, NVS and ring are production code.
static void must(bool ok,const char *name){
  if(!ok){Serial.printf("CHECK_FAILED,%s\n",name);for(;;)delay(100);}
}
static void command(uint32_t rev,float limit){
  char data[150];
  snprintf(data,sizeof(data),"{\"device\":\"meter01\",\"model_rev\":%u,\"power_limit_w\":%.1f}",rev,limit);
  callback(modelTopic,(byte*)data,strlen(data));
}
static void confirm(uint32_t n){
  char data[150];
  snprintf(data,sizeof(data),"{\"device\":\"meter01\",\"boot_id\":\"%s\",\"ack_seq\":%u}",boot,n);
  callback(ackTopic,(byte*)data,strlen(data));
}
static uint32_t tickForTest=0;
static Record processOne(uint32_t seq){
  Temp t{25,nowMs(),true};xQueueOverwrite(qTemp,&t);
  Window w{nowMs(),seq,1000,230,11,true};
  must(xQueueSend(qWindow,&w,pdMS_TO_TICKS(500))==pdPASS,"queue window");
  Record r;must(xQueueReceive(qRecord,&r,pdMS_TO_TICKS(500))==pdPASS,"process record");
  must(r.valid && r.tempValid && r.temporal>=0 && r.alert,"local alarm and decision");
  acceptRecord(r);return r;
}
static void sendNext(){
  // Use production send cadence; keep synthetic timeout clock aligned to the
  // last ACK in this accelerated trace except at the explicit retry below.
  tickForTest+=201;lastProgress=tickForTest;
  serviceBacklog(tickForTest);
}
static void recoveryTest(){
  must(xTaskCreate(processTask,"process",4096,nullptr,2,nullptr)==pdPASS,"process task");
  if(initialConfig.rev==2){
    must(initialConfig.limit==INITIAL_LIMIT,"persisted rollback value");
    command(1,1000);must(processOne(1).rev==2,"reject stale after restart");
    Serial.println("RECOVERY_DONE,reboot_persistence=PASS");return;
  }
  command(1,1500);must(processOne(1).rev==1,"apply first update");
  command(1,1600);must(processOne(2).rev==1,"conflicting revision");
  command(2,99);must(processOne(3).rev==1,"out of range");
  command(2,INITIAL_LIMIT);must(processOne(4).rev==2,"higher revision restores initial limit");
  for(unsigned i=5;i<=30;++i)processOne(i);
  must(count==30 && dropTotal==0,"within capacity");
  sendNext();
  lastProgress=tickForTest;tickForTest+=5100;serviceBacklog(tickForTest);
  for(unsigned i=2;i<=30;++i)sendNext();
  confirm(31);must(count==30,"reject unsent ACK");
  confirm(30);must(!count && acked==30,"recover 30");
  command(2,INITIAL_LIMIT);
  for(unsigned i=31;i<=480;++i)processOne(i);
  must(count==400 && gapFirst==431 && gapLast==480 && dropTotal==50,"overflow");
  for(unsigned i=31;i<=431;++i)sendNext();
  confirm(480);must(!count && !gapFirst && acked==480,"recover 400 and gap");
  Serial.println("RECOVERY_FIRST,generated=480,retained=430,lost=50,local_alerts=480");
  Serial.flush();delay(100);ESP.restart();
}
