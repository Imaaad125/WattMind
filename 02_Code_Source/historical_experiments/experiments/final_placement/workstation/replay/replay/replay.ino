#include "inputs.h"
// WattMind / NEXUS 13 / Jalon 3 / virtual RMS proxies only.
#include "model_data.h"
#include <Arduino.h>
#include <ArduinoJson.h>
#include <DHTesp.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <esp_system.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include <freertos/timers.h>
#include <math.h>
#include <time.h>

// Default OFFLINE: safe local demo. Set MQTT_ENABLED=false after configuration.
static constexpr bool MQTT_ENABLED = false, USE_TLS = true;
static const char MQTT_HOST[] = "broker.example.invalid";
static constexpr uint16_t MQTT_PORT = 8883;
static const char MQTT_USER[] = "wm23-edge", MQTT_PASS[] = "",
                  ROOT_CA[] = R"PEM(-----BEGIN CERTIFICATE-----
MIIDjjCCAnagAwIBAgIQAzrx5qcRqaC7KGSxHQn65TANBgkqhkiG9w0BAQsFADBh
MQswCQYDVQQGEwJVUzEVMBMGA1UEChMMRGlnaUNlcnQgSW5jMRkwFwYDVQQLExB3
d3cuZGlnaWNlcnQuY29tMSAwHgYDVQQDExdEaWdpQ2VydCBHbG9iYWwgUm9vdCBH
MjAeFw0xMzA4MDExMjAwMDBaFw0zODAxMTUxMjAwMDBaMGExCzAJBgNVBAYTAlVT
MRUwEwYDVQQKEwxEaWdpQ2VydCBJbmMxGTAXBgNVBAsTEHd3dy5kaWdpY2VydC5j
b20xIDAeBgNVBAMTF0RpZ2lDZXJ0IEdsb2JhbCBSb290IEcyMIIBIjANBgkqhkiG
9w0BAQEFAAOCAQ8AMIIBCgKCAQEAuzfNNNx7a8myaJCtSnX/RrohCgiN9RlUyfuI
2/Ou8jqJkTx65qsGGmvPrC3oXgkkRLpimn7Wo6h+4FR1IAWsULecYxpsMNzaHxmx
1x7e/dfgy5SDN67sH0NO3Xss0r0upS/kqbitOtSZpLYl6ZtrAGCSYP9PIUkY92eQ
q2EGnI/yuum06ZIya7XzV+hdG82MHauVBJVJ8zUtluNJbd134/tJS7SsVQepj5Wz
tCO7TG1F8PapspUwtP1MVYwnSlcUfIKdzXOS0xZKBgyMUNGPHgm+F6HmIcr9g+UQ
vIOlCsRnKPZzFBQ9RnbDhxSJITRNrw9FDKZJobq7nMWxM4MphQIDAQABo0IwQDAP
BgNVHRMBAf8EBTADAQH/MA4GA1UdDwEB/wQEAwIBhjAdBgNVHQ4EFgQUTiJUIBiV
5uNu5g/6+rkS7QYXjzkwDQYJKoZIhvcNAQELBQADggEBAGBnKJRvDkhj6zHd6mcY
1Yl9PMWLSn/pvtsrF9+wX3N3KjITOYFnQoQj8kVnNeyIv/iPsGEMNKSuIEyExtv4
NeF22d+mQrvHRAiGfzZ0JFrabA0UWTW98kndth/Jsw1HKj2ZL7tcu7XUIOGZX1NG
Fdtom/DzMNU+MeKNhJ7jitralj41E6Vf8PlwUHBHQRFXGU7Aj64GxJUTFy8bJZ91
8rGOmaFvE7FBcf6IKshPECBV1/MUReXgRPTqh5Uykw7+U0b6LJ3/iyK5S9kJRaTe
pLiaWN0bfVKfjllDiIGknibVb63dDcY3fe0Dkhvld1927jyNxF1WW6LZZm6zNTfl
MrY=
-----END CERTIFICATE-----
)PEM";
static const char DEVICE[] = "meter01";
static const char BASE[] = "m2i2a/equipe13";
static constexpr int PIN_V = 34, PIN_I = 35, PIN_T = 27, PIN_LED = 25;
static constexpr float PF = 0.90f, INITIAL_LIMIT = 1800.0f;
static constexpr uint32_t CAP = 400, SAMPLE_MS = 100;
struct Temp {
  float c;
  uint64_t ms;
  bool valid;
};
struct Window {
  uint64_t end;
  uint32_t duration;
  float v, i;
  bool valid;
};
struct Config {
  uint32_t rev;
  float limit;
};
struct Record {
  uint64_t uptime;
  int64_t epoch;
  uint32_t seq, window, age, rev;
  float v, i, p, e, t;
  bool valid, tempValid, alert;
  int8_t ai;
  uint32_t infer_us;
};
static QueueHandle_t qTemp, qWindow, qRecord, qConfig;
static TaskHandle_t acquireHandle;
static TimerHandle_t sampleTimer;
static DHTesp dht;
static WiFiClient plain;
static WiFiClientSecure secure;
static PubSubClient mqtt;
static char boot[24], clientId[64], telemetry[100], alerts[100],
    statusTopic[100], ackTopic[100], modelTopic[100], modelAck[100];
static Record ring[CAP];
static uint32_t head = 0, count = 0, acked = 0, highestSent = 0, cursor = 0;
// Drop-new policy when full. A single contiguous pending gap is kept until ACK.
static uint32_t gapFirst = 0, gapLast = 0, dropTotal = 0;
static uint32_t lastSend = 0, lastProgress = 0;
static void acceptRecord(const Record &r);
static bool sendRecord(const Record &r);
static bool publishDoc(const char *topic, JsonDocument &doc,
                       bool retained = false);
static void identity(JsonDocument &d);
static bool subscribed = false;
static uint64_t nowMs() { return esp_timer_get_time() / 1000ULL; }
static void fatal(const char *message) {
  Serial.println(message);
  for (;;)
    delay(1000);
}
static void timerTick(TimerHandle_t) { xTaskNotifyGive(acquireHandle); }
static void temperatureTask(void *) {
  dht.setup(PIN_T, DHTesp::DHT22);
  TickType_t tick = xTaskGetTickCount();
  for (;;) {
    float c = dht.getTemperature();
    Temp t{c, nowMs(), isfinite(c) && c >= -40 && c <= 80};
    xQueueOverwrite(qTemp, &t);
    vTaskDelayUntil(&tick, pdMS_TO_TICKS(2500));
  }
}
static void acquireTask(void *) {
  uint64_t start = nowMs();
  uint32_t n = 0;
  float sv = 0, si = 0;
  bool ok = true;
  for (;;) {
    uint32_t notices = ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    int v = analogRead(PIN_V), i = analogRead(PIN_I);
    uint64_t end = nowMs();
    if (notices != 1 || v < 0 || v > 4095 || i < 0 || i > 4095)
      ok = false;
    sv += v;
    si += i;
    n++;
    if (end - start >= 1000) {
      Window w{end, (uint32_t)(end - start), sv / n * 260.0f / 4095.0f,
               si / n * 20.0f / 4095.0f,
               ok && n >= 9 && n <= 11 && end - start <= 1200};
      if (xQueueSend(qWindow, &w, 0) != pdPASS)
        Serial.println("[ACQ] window queue full; acquisition interval missing");
      start = end;
      n = 0;
      sv = si = 0;
      ok = true;
    }
  }
}
static void processTask(void *) {
  Window w;
  Config cfg{0, INITIAL_LIMIT};
  float energy = 0;
  uint32_t seq = 0;
  bool alert = false;
  for (;;) {
    if (xQueueReceive(qWindow, &w, portMAX_DELAY) != pdPASS)
      continue;
    Config incoming;
    if (xQueueReceive(qConfig, &incoming, 0) == pdPASS &&
        incoming.rev > cfg.rev)
      cfg = incoming;
    Temp t{};
    bool have = xQueuePeek(qTemp, &t, 0) == pdPASS;
    uint64_t age = have && w.end >= t.ms ? w.end - t.ms : 0;
    bool tv = have && t.valid && t.ms <= w.end && age <= 6000;
    float p = w.v * w.i * PF;
    if (w.valid) {
      energy += p * w.duration / 3600000.0f;
      if (!alert && p >= cfg.limit)
        alert = true;
      else if (alert && p < cfg.limit * 0.90f)
        alert = false;
    }
    digitalWrite(PIN_LED, alert ? HIGH : LOW);
    time_t epoch = time(nullptr);
    uint64_t lag = nowMs() - w.end;
    Record r{w.end,
             epoch >= 1700000000 ? int64_t(epoch) - int64_t(lag / 1000) : 0,
             ++seq,
             w.duration,
             have ? (uint32_t)(age > UINT32_MAX ? UINT32_MAX : age)
                  : UINT32_MAX,
             cfg.rev,
             w.v,
             w.i,
             p,
             energy,
             t.c,
             w.valid,
             tv,
             alert};
    if (r.seq>932) continue;
    const float *v=inputs[r.seq-1];
    w.v=r.v=v[0]; w.i=r.i=v[1]; p=r.p=v[2]; t.c=r.t=v[3]; tv=r.tempValid=true; w.valid=r.valid=true;
    uint32_t before = micros();
    r.ai = (w.valid && tv) ? wattmind::predict(w.v, w.i, p, t.c) : -1;
    r.infer_us = micros() - before;
    if (r.ai>=0) Serial.printf("BENCH,%s,%lu,S3,%d,%llu,%lu\n",boot,(unsigned long)r.seq,r.ai,(unsigned long long)(nowMs()-w.end),(unsigned long)w.duration);
    Serial.printf("[AI] EXP002 predicted=%d us=%lu heap=%lu\n", r.ai,
                  (unsigned long)r.infer_us, (unsigned long)ESP.getFreeHeap());
    Serial.printf("[EDGE] seq=%lu V=%.1f I=%.2f P=%.1f E=%.4f T=%.1f valid=%d "
                  "tempValid=%d alert=%d rev=%lu\n",
                  (unsigned long)r.seq, r.v, r.i, r.p, r.e, r.t, r.valid,
                  r.tempValid, r.alert, (unsigned long)r.rev);
    if (xQueueSend(qRecord, &r, 0) != pdPASS)
      Serial.printf("[DROP] record queue full seq=%lu\n", (unsigned long)r.seq);
  }
}
static void extendGap(uint32_t first, uint32_t last) {
  if (!gapFirst)
    gapFirst = first;
  gapLast = last;
  dropTotal += last - first + 1;
}
static void acceptRecord(const Record &r) {
  // Sequence discontinuities from the task queue become explicit gaps too.
  static uint32_t lastSeen = 0;
  if (r.seq > lastSeen + 1)
    extendGap(lastSeen + 1, r.seq - 1);
  lastSeen = r.seq;
  // While a gap is pending, drop all newer records to keep the gap contiguous.
  if (gapFirst || count == CAP) {
    extendGap(r.seq, r.seq);
    return;
  }
  ring[(head + count) % CAP] = r;
  count++;
}
static bool publishDoc(const char *topic, JsonDocument &doc, bool retained) {
  char buf[1024];
  size_t n = measureJson(doc);
  if (n >= sizeof(buf)) {
    Serial.println("[MQTT] JSON too large");
    return false;
  }
  serializeJson(doc, buf, sizeof(buf));
  bool ok = mqtt.publish(topic, (const uint8_t *)buf, n, retained);
  if (ok)
    Serial.printf("[TX] %s %s\n", topic, buf);
  return ok;
}
static void identity(JsonDocument &d) {
  d["device"] = DEVICE;
  d["boot_id"] = boot;
}
// Track first successful publication per record, including retry delays.
static uint32_t rttSeq[CAP] = {};
static int64_t rttStart[CAP] = {};
static uint32_t rttN = 0;
static double rttMean = 0, rttM2 = 0;
static bool sendRecord(const Record &r) {
  StaticJsonDocument<1024> d;
  identity(d);
  d["schema"] = 1;
  d["seq"] = r.seq;
  d["uptime_ms"] = r.uptime;
  d["window_ms"] = r.window;
  if (r.epoch) {
    time_t e = r.epoch;
    struct tm tm{};
    char iso[25];
    gmtime_r(&e, &tm);
    strftime(iso, sizeof(iso), "%Y-%m-%dT%H:%M:%SZ", &tm);
    d["ts_utc"] = iso;
  } else
    d["ts_utc"] = nullptr;
  if (r.valid) {
    d["vrms_v"] = r.v;
    d["irms_a"] = r.i;
    d["power_w"] = r.p;
  } else {
    d["vrms_v"] = nullptr;
    d["irms_a"] = nullptr;
    d["power_w"] = nullptr;
  }
  d["pf_assumed"] = PF;
  d["energy_wh_boot"] = r.e;
  if (r.tempValid)
    d["temp_c"] = r.t;
  else
    d["temp_c"] = nullptr;
  if (r.age == UINT32_MAX)
    d["temp_age_ms"] = nullptr;
  else
    d["temp_age_ms"] = r.age;
  d["quality"] =
      !r.valid ? "invalid_window" : (!r.tempValid ? "temp_invalid" : "ok");
  d["alert"] = r.alert;
  d["edge_ai"] = r.ai;
  d["inference_us"] = r.infer_us;
  d["ai_version"] = "EXP002";
  d["model_rev"] = r.rev;
  d["dropped"] = dropTotal;
  const int64_t startUs = esp_timer_get_time();
  const bool ok = publishDoc(telemetry, d);
  const uint32_t slot = r.seq % CAP;
  if (ok && rttSeq[slot] != r.seq) {
    rttSeq[slot] = r.seq;
    rttStart[slot] = startUs;
  }
  if (!ok)
    return false;
  if (r.alert)
    publishDoc(alerts, d); // best effort; durable alert is in telemetry
  return true;
}
static bool sendGap() {
  StaticJsonDocument<384> d;
  identity(d);
  d["schema"] = 1;
  d["kind"] = "gap";
  d["lost_from"] = gapFirst;
  d["lost_to"] = gapLast;
  d["dropped"] = dropTotal;
  return publishDoc(telemetry, d);
}
static void callback(char *topic, byte *payload, unsigned int len) {
  StaticJsonDocument<512> d;
  if (deserializeJson(d, payload, len) || d.overflowed())
    return;
  if (strcmp(d["device"] | "", DEVICE))
    return;
  if (!strcmp(topic,"m2i2a/equipe13/fog/meter01/bench_result")) {
    if(strcmp(d["boot_id"]|"",boot)) return;
    const uint64_t start=d["uptime_ms"].as<uint64_t>();
    if(start>nowMs()) return;
    Serial.printf("BENCH,%s,%lu,%s,%d,%llu,%lu\n",boot,(unsigned long)d["seq"].as<uint32_t>(),d["case"].as<const char*>(),d["decision"].as<int>(),(unsigned long long)(nowMs()-start),(unsigned long)d["window_ms"].as<uint32_t>());
    return;
  }
  if (!strcmp(topic, ackTopic)) {
    if (strcmp(d["boot_id"] | "", boot) || !d["ack_seq"].is<uint32_t>())
      return;
    uint32_t a = d["ack_seq"];
    if (a <= acked || a > highestSent)
      return;
    const uint32_t slot = a % CAP;
    if (rttSeq[slot] == a) {
      const double ms = (esp_timer_get_time() - rttStart[slot]) / 1000.0;
      rttSeq[slot] = 0;
      ++rttN;
      const double delta = ms - rttMean;
      rttMean += delta / rttN;
      rttM2 += delta * (ms - rttMean);
      Serial.printf("[RTT] seq=%lu n=%lu ms=%.3f mean=%.3f sd=%.3f\n",
        (unsigned long)a, (unsigned long)rttN, ms, rttMean,
        rttN > 1 ? sqrt(rttM2 / (rttN - 1)) : 0.0);
    }
    acked = a;
    lastProgress = millis();
    while (count && ring[head].seq <= a) {
      head = (head + 1) % CAP;
      count--;
    }
    if (gapFirst && a >= gapFirst) {
      if (a >= gapLast)
        gapFirst = gapLast = 0;
      else
        gapFirst = a + 1;
    }
    if (cursor < a)
      cursor = a;
    Serial.printf("[ACK] %lu pending=%lu\n", (unsigned long)a,
                  (unsigned long)count);
  } else if (!strcmp(topic, modelTopic)) {
    // Authorized private broker only. Parameter update, not firmware OTA.
    if (!USE_TLS || !d["model_rev"].is<uint32_t>() ||
        !d["power_limit_w"].is<float>())
      return;
    Config c{d["model_rev"], d["power_limit_w"]};
    static uint32_t accepted = 0;
    if (c.rev <= accepted || !isfinite(c.limit) || c.limit < 100 ||
        c.limit > 4680)
      return;
    accepted = c.rev;
    xQueueOverwrite(qConfig, &c); // telemetry confirms actual applied revision
  }
}
static void commTask(void *) {
  uint32_t wifiAttempt = 0, mqttAttempt = 0;
  bool started = false, ntp = false;
  uint32_t announcedRev = 0;
  Record r;
  if (MQTT_ENABLED) {
    WiFi.mode(WIFI_STA);
    if (USE_TLS) {
      secure.setCACert(ROOT_CA);
      secure.setHandshakeTimeout(5);
      mqtt.setClient(secure);
    } else
      mqtt.setClient(plain);
    mqtt.setServer(MQTT_HOST, MQTT_PORT);
    mqtt.setCallback(callback);
    mqtt.setSocketTimeout(3);
    mqtt.setKeepAlive(20);
    if (!mqtt.setBufferSize(2048))
      fatal("MQTT buffer allocation failed");
  }
  for (;;) {
    while (xQueueReceive(qRecord, &r, 0) == pdPASS)
      acceptRecord(r);
    uint32_t now = millis();
    if (MQTT_ENABLED) {
      if (WiFi.status() != WL_CONNECTED) {
        subscribed = false;
        if (mqtt.connected()) {
          if (USE_TLS)
            secure.stop();
          else
            plain.stop();
        }
        if (!started || now - wifiAttempt >= 30000) {
          started = true;
          wifiAttempt = now;
          WiFi.begin("Wokwi-GUEST", "", 6);
          Serial.println("[WIFI] connecting");
        }
      } else {
        if (!ntp) {
          configTime(0, 0, "pool.ntp.org", "time.nist.gov");
          ntp = true;
        }
        if (!mqtt.connected()) {
          subscribed = false;
          if ((!USE_TLS || (ROOT_CA[0] && time(nullptr) >= 1700000000)) &&
              (!mqttAttempt || now - mqttAttempt >= 5000)) {
            mqttAttempt = now ? now : 1;
            char will[128];
            snprintf(will, sizeof(will),
                     "{\"device\":\"%s\",\"boot_id\":\"%s\",\"online\":false}",
                     DEVICE, boot);
            bool connected = mqtt.connect(
                clientId, MQTT_USER[0] ? MQTT_USER : nullptr,
                MQTT_USER[0] ? MQTT_PASS : nullptr, statusTopic, 1, true, will);
            if (connected) {
              subscribed =
                  mqtt.subscribe(ackTopic, 1) && mqtt.subscribe(modelTopic, 1) && mqtt.subscribe("m2i2a/equipe13/fog/meter01/bench_result",1);
              if (!subscribed) {
                mqtt.disconnect();
              } else {
                StaticJsonDocument<192> d;
                identity(d);
                d["online"] = true;
                publishDoc(statusTopic, d, true);
                cursor = acked;
                lastProgress = millis();
                Serial.println("[MQTT] connected");
              }
            } else
              Serial.printf("[MQTT] connect failed rc=%d\n", mqtt.state());
          }
        }
        if (mqtt.connected() && subscribed) {
          mqtt.loop();
          now = millis();
          if (now - lastProgress >= 5000) {
            cursor = acked;
            lastProgress = now;
          }
          if (now - lastSend >= 200) {
            lastSend = now;
            bool found = false;
            for (uint32_t j = 0; j < count; j++) {
              const Record &x = ring[(head + j) % CAP];
              if (x.seq > cursor) {
                found = true;
                if (sendRecord(x)) {
                  cursor = x.seq;
                  if (cursor > highestSent)
                    highestSent = cursor;
                  if (x.rev > announcedRev) {
                    StaticJsonDocument<192> d;
                    identity(d);
                    d["model_rev"] = x.rev;
                    d["applied"] = true;
                    if (publishDoc(modelAck, d))
                      announcedRev = x.rev;
                  }
                }
                break;
              }
            }
            if (!found && gapFirst && cursor < gapLast && sendGap()) {
              cursor = gapLast;
              if (cursor > highestSent)
                highestSent = cursor;
            }
          }
        }
      }
    }
    vTaskDelay(pdMS_TO_TICKS(20));
  }
}
void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  analogReadResolution(12);
  snprintf(boot, sizeof(boot), "%08lx%08lx", (unsigned long)esp_random(),
           (unsigned long)esp_random());
  snprintf(clientId, sizeof(clientId), "wm13-%s-%s", DEVICE, boot);
  snprintf(telemetry, sizeof(telemetry), "%s/edge/%s/mesures", BASE, DEVICE);
  snprintf(alerts, sizeof(alerts), "%s/edge/%s/alert", BASE, DEVICE);
  snprintf(statusTopic, sizeof(statusTopic), "%s/edge/%s/status", BASE, DEVICE);
  snprintf(ackTopic, sizeof(ackTopic), "%s/fog/%s/ack", BASE, DEVICE);
  snprintf(modelTopic, sizeof(modelTopic), "%s/fog/%s/commande/modele", BASE,
           DEVICE);
  snprintf(modelAck, sizeof(modelAck), "%s/edge/%s/ack_modele", BASE, DEVICE);
  qTemp = xQueueCreate(1, sizeof(Temp));
  qWindow = xQueueCreate(8, sizeof(Window));
  qRecord = xQueueCreate(32, sizeof(Record));
  qConfig = xQueueCreate(1, sizeof(Config));
  if (!qTemp || !qWindow || !qRecord || !qConfig)
    fatal("Queue allocation failed");
  if (xTaskCreate(acquireTask, "acquire", 3072, nullptr, 3, &acquireHandle) !=
          pdPASS ||
      xTaskCreate(processTask, "process", 4096, nullptr, 2, nullptr) !=
          pdPASS ||
      xTaskCreate(temperatureTask, "temperature", 3072, nullptr, 1, nullptr) !=
          pdPASS ||
      xTaskCreate(commTask, "comm", 8192, nullptr, 1, nullptr) != pdPASS)
    fatal("Task creation failed");
  sampleTimer = xTimerCreate("sample100ms", pdMS_TO_TICKS(SAMPLE_MS), pdTRUE,
                             nullptr, timerTick);
  if (!sampleTimer || xTimerStart(sampleTimer, pdMS_TO_TICKS(100)) != pdPASS)
    fatal("Timer creation failed");
  Serial.printf("[BOOT] %s ring=%u bytes MQTT=%d\n", boot,
                (unsigned)sizeof(ring), MQTT_ENABLED);
}
void loop() { vTaskDelay(pdMS_TO_TICKS(1000)); }
