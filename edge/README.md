# Edge node

## Wokwi setup

1. Open https://wokwi.com/projects/482698573388560385.
2. Copy `sketch.ino` and `diagram.json` into the corresponding editor tabs.
3. Add PubSubClient, ArduinoJson and DHT sensor library for ESPx in Library Manager. Use `libraries.txt` to pin versions.
4. Start the simulation and open the serial monitor (115200 baud).

## Wiring

| Component | GPIO | Function |
|---|---|---|
| Voltage potentiometer | 34 | Virtual RMS voltage, 0–260 V |
| Current potentiometer | 35 | Virtual RMS current, 0–20 A |
| DHT22 | 27 | Ambient temperature |
| LED | 25 | Anomaly indication |

The electrical inputs are simulated, not physical mains measurements.

## Processing

Four FreeRTOS tasks handle acquisition (100 ms), processing (approximately 1 s), temperature (2.5 s) and communication. Queues isolate the sampling and network paths.

Power: P = V × I × 0.90. Energy in Wh: sum of P × window_ms / 3600000. The anomaly flag turns on at 1800 W and clears below 1620 W. Invalid windows are excluded from integration.

## MQTT

MQTT is disabled by default for offline testing. To connect to a private broker, configure the host, port, credentials and CA certificate in a private copy of the sketch, then enable MQTT. Do not commit credentials.

Namespace: `m2i2a/equipe02`; device: `meter01`.

| Topic suffix | Purpose |
|---|---|
| edge/meter01/mesures | Telemetry |
| edge/meter01/alert | Anomaly event |
| edge/meter01/status | Availability |
| fog/meter01/ack | Cumulative acknowledgement |
| fog/meter01/commande/modele | Threshold configuration |
| edge/meter01/ack_modele | Applied configuration |

The Edge retains up to 400 records in RAM for retransmission. The Fog acknowledges committed sequence numbers. The buffer is not persistent across reboot; overflow is reported as sequence gaps.

## Test procedure

- Nominal input: approximately 230 V, 2 A and 24 °C; check valid windows and LED off.
- Increase current until calculated power exceeds 1800 W; check LED on.
- Reduce current below the release threshold; check LED off.
- Change DHT22 temperature and inspect the serial output.
- With a configured broker, check JSON telemetry, ACKs, disconnection and replay.

These are acceptance tests, not recorded results. The initial compilation error in the DHTesp call was corrected; the subsequent build and runtime tests remain pending.
