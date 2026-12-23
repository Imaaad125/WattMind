# WattMind Edge — NEXUS 02 | Jalon 2
UMBB, M2 I2A, 2026–2027. Cheriet Noureddine (lead), Bekouche Imad. Simulation only.

## Status
Complete source files supplied; target compilation and Wokwi execution have not been performed. No screenshots or experimental outcomes are supplied. The default is OFFLINE to permit immediate local testing without sending data to a public broker. MQTT must be explicitly enabled and configured. The Fog/Cloud production stack is outside this Edge package.

## 1. Start in Wokwi
1. Open https://wokwi.com/projects/new/esp32 and sign in if you want to save.
2. Replace the entire `sketch.ino` and `diagram.json` tabs with the corresponding files in this folder. Create `libraries.txt` using Library Manager (add the three libraries), then replace its contents with the supplied version pins. No other firmware file is required.
3. Press Start Simulation. Open the serial monitor (115200). Save your own project link. Do not publish credentials. ZIP is a source bundle, not a guaranteed one-click browser import; use these tabs to import it.
4. Expected nominal input: voltage knob 900/1023 (~229 V), current 102/1023 (~2 A), temperature 24 °C. Actual simulator ADC readings may differ. Check `valid=1`, `tempValid=1` after startup, and LED off. Rotate current to maximum; LED should turn on after a valid one-second window. Lower it below the release threshold; LED should turn off. Click DHT22 to change temperature. These are expected outcomes, not observations.

## 2. Circuit and tasks
| Part | ESP32 pin | Function |
|---|---|---|
| Voltage potentiometer SIG | 34 (ADC1) | 0–260 V virtual RMS |
| Current potentiometer SIG | 35 (ADC1) | 0–20 A virtual RMS |
| DHT22 SDA | 27 | ambient temperature; 10 kΩ pull-up |
| Red LED | 25 via 330 Ω | local anomaly flag |
All sensors use 3V3 and GND. No mains or physical current measurement.

* Acquire P3: 100 ms FreeRTOS software timer notification, averages ADC readings into ~1 s windows, nonblocking queue (8 windows). Invalid if coalesced notifications, sample count outside 9–11, or duration >1200 ms. This deliberately tolerates modest simulator jitter. Lost acquisition windows are logged, not reconstructed.
* Process P2: consumes windows, peeks latest temperature mailbox, applies configuration at window boundary, accumulates energy, updates LED, pushes record to 32-entry queue. Window loss means missing energy coverage. Invalid electrical window freezes alert state and skips integration. Temperature invalidity does not prevent electrical processing.
* Temperature P1: DHTesp read every 2.5 s, mailbox length 1. Read is valid only within [-40,80] °C; cached value must be no older than 6 s and not newer than window end.
* Communicate P1: sole MQTT and replay owner, ~20 ms yield, retries Wi-Fi every 10 s and MQTT every 5 s; socket timeout 3 s, TLS handshake timeout 5 s. DNS/TCP may take longer; network work is isolated from acquisition. FreeRTOS task stack values are starting allocations, not measured requirements.

## 3. Electrical baseline
12-bit ADC values are scaled linearly, with no physical calibration. P = V × I × 0.90 (fixed synthetic PF); energy += P × window_ms / 3,600,000 Wh. At 230 V, 2 A, expected calculation is 414 W and 0.115 Wh per second. Threshold raises alert at P >= 1800 W, releases below 1620 W (10% hysteresis). At 230 V this means ~8.70 A to trigger. Threshold is a baseline, NOT a trained TinyML model. Forecasting and int8 model evaluation are future milestones. Energy counter resets on reboot, and omitted intervals are not inferred. NTP UTC is null until synchronized; monotonic uptime and boot ID are always supplied.

## 4. Connect MQTT (required for Jalon 2)
### Recommended: private hosted broker (Annex F option B)
Create a private broker with TLS MQTT endpoint (usually 8883), device credentials, CA certificate and ACL. In a PRIVATE copy of sketch.ino set `MQTT_ENABLED=false`, `USE_TLS=true`, `MQTT_HOST`, `MQTT_PORT`, `MQTT_USER`, `MQTT_PASS`, `ROOT_CA` (PEM string, use C++ raw string R"PEM(... )PEM" without extra spaces). Only enable after values are filled. TLS requires NTP time and a valid CA; no insecure fallback. If NTP is unavailable, TLS stays disconnected; check UDP gateway availability. Do not commit credentials or include them in a public Wokwi project. Save a sanitized public link and keep private configuration separately.
Configure your local Mosquitto bridge to subscribe to edge topics on the hosted broker and publish fog topics back; do not mirror both directions indiscriminately (loop risk). Use distinct bridge credentials and correct remote CA. The local receiver below can connect directly to the hosted broker for initial testing or to your local Mosquitto once the bridge is configured.

### Optional: public synthetic smoke test (Annex F option A)
Set MQTT_ENABLED=false, USE_TLS=false, MQTT_HOST="broker.emqx.io", MQTT_PORT=1883, empty credentials. Change BASE to a unique subnamespace beginning `m2i2a/equipe02/` (and use the same base in subscriber). No personal data, secrets, or trust in ACKs; public topics are writable by strangers. This does not meet private security proof or durable delivery requirements. Do not use real household data. Model updates are disabled without TLS. Broker availability is not verified.

### MQTT contract (V5 p.6)
Base `m2i2a/equipe02`; device `meter01`.
| Relative topic | Direction | QoS / retain |
|---|---|---|
| edge/meter01/mesures | up | 0 / no |
| edge/meter01/alert | up | 0 / no |
| edge/meter01/status | up | 0 / yes, LWT QoS 1 |
| fog/meter01/ack | down | 1 / no |
| fog/meter01/commande/modele | down | 1 / yes |
| edge/meter01/ack_modele | up | 0 / no |
Telemetry: schema, device, boot_id, seq, ts_utc, uptime_ms, window_ms, vrms_v, irms_a, pf_assumed, power_w, energy_wh_boot, temp_c, temp_age_ms, quality, alert, model_rev, dropped. Example (illustrative):
```json
{"schema":1,"device":"meter01","boot_id":"example","seq":1,"ts_utc":null,"uptime_ms":1000,"window_ms":1000,"vrms_v":230,"irms_a":2,"pf_assumed":0.9,"power_w":414,"energy_wh_boot":0.115,"temp_c":24,"temp_age_ms":500,"quality":"ok","alert":false,"model_rev":0,"dropped":0}
```
ACK: `{"device":"meter01","boot_id":"<actual boot>","ack_seq":1}`. ACK only after durable commit of all prior sequences or explicit gaps. Edge rejects ACK beyond highest sent, wrong boot or device. TLS does not authenticate individual publisher beyond broker ACL; configure device write on its own edge topics, read own fog topics; Fog reversed. Unique broker identities per role. Never retain ACK.
Gap extension: same mesures topic with `kind:"gap"`, `lost_from`, `lost_to`, `dropped` and schema/device/boot_id. Fog must distinguish from regular records. `dropped` is a cumulative count observed at send time, not immutable measurement data. The included receiver uses idempotent keys and ignores duplicate content. The alert topic is best-effort; durable alert state is in telemetry. Model command (private TLS broker only): `{"device":"meter01","model_rev":1,"power_limit_w":2000}`; valid increasing revision, range 100–4680 W, applied at window boundary, acknowledged by ack_modele and telemetry. No OTA, no persistent model revision across reboot; retained latest revision is reapplied. Cloud artifact validation belongs to Fog. 

## 5. Run the minimal durable ACK receiver
Install Python 3 and `python -m pip install paho-mqtt==2.1.0`. On Windows PowerShell:
```powershell
$env:MQTT_HOST="your-broker-host"
$env:MQTT_PORT="8883"
$env:MQTT_TLS="1"
$env:MQTT_CA="C:\path\to\ca.pem"
$env:MQTT_USER="fog02"
$env:MQTT_PASS=""
python fog_ack.py
```
For local authenticated Mosquitto use localhost, port 1883 and MQTT_TLS=0 (loopback only). For public smoke use matching MQTT_BASE, public host, port 1883, TLS=0 and omit user/password. Start receiver before Wokwi. It stores records/gap ranges in wattmind_edge.db, commits before publishing cumulative ACK, and logs status. This is a minimal test harness, not full Fog/Cloud implementation. With a hosted relay and local bridge, run it against the local broker to prove the actual Edge-to-Fog route. Use a separate observer (`mosquitto_sub -h HOST -p PORT -t 'm2i2a/equipe02/#' -v` plus private TLS/auth options) or MQTTX to inspect traffic.

## 6. Outage tests and limitations
1. Run with receiver and MQTT configured. Verify [TX] and [ACK] lines and DB rows.
2. Stop receiver (broker remains available); change current; LED must remain autonomous. Restore receiver; pending sequences should replay and duplicate rows should be prevented. For broker outage, stop private broker/bridge and repeat. No test was run here.
3. The 400-record RAM ring is nominally ~400 s at 1 Hz when empty, less with backlog. Queue of 32 records cushions communication stalls; not an extra guaranteed outage capacity. Drop-new after full, contiguous gaps reported after older records; while gap pending all newer records are dropped until acknowledged, to avoid ambiguous gap ranges. Reboot loses RAM and energy counter. A final record queue overflow may be detected only when a subsequent sequence arrives; acquisition-window loss is logged separately. Never claim unlimited zero-loss.
4. Test invalid credentials, ACL denial, TLS CA mismatch and wrong boot ACK. Save serial logs, broker logs, database evidence, capture and video. Report simulator timing [I], network observations [M], analytical estimates [E]. See Annex F.2/F.7/F.8. Real hardware power and mains accuracy are not demonstrated.

## 7. Build validation
Recommended reproducible local core: Arduino ESP32 2.0.17, board esp32:esp32:esp32, libraries pinned in libraries.txt. In Arduino IDE use ESP32 Dev Module and library manager; alternatively install Arduino CLI and ESP32 core via Espressif package index, then run `arduino-cli compile --fqbn esp32:esp32:esp32 /path/to/sketch` with folder and .ino both named sketch (copy the .ino into a folder named sketch). Browser Wokwi controls its own core version. No Arduino CLI, ESP32 toolchain or live Wokwi runtime available in the generation environment; actual compilation and execution must still be checked. Static checks are in VALIDATION.txt.

## References
- WattMind architecture V5 §§3–6, 10; Dr. Djerbi Cahier des charges V2 E2/E3/E5 and Annex F.2/F.4/F.5.
- https://docs.wokwi.com/parts/wokwi-potentiometer
- https://docs.wokwi.com/parts/wokwi-dht22 (recommends DHTesp)
- https://docs.wokwi.com/guides/esp32-wifi
- https://docs.wokwi.com/guides/libraries
- https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html
- https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/freertos_idf.html
- https://pubsubclient.knolleary.net/api (2.8, QoS 0 publishing)
