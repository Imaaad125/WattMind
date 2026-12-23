# MQTT receiver

Install dependencies with `pip install -r requirements.txt`. Set the environment variables `MQTT_HOST`, `MQTT_PORT` (default 8883), `MQTT_USER`, `MQTT_PASS` and `MQTT_CA` as applicable. TLS is enabled by default. Run `python fog_ack.py`.

Telemetry and gap records are persisted to SQLite before sending cumulative acknowledgements. This service is a preliminary receiver; the full Docker-based Fog infrastructure is not included yet.
