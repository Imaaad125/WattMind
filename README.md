# WattMind - NEXUS 13

**UMBB | Master 2 I2A | Embedded Systems and IoT | 2026-2027**

WattMind monitors simulated household electricity consumption, detects anomalies at the Edge and Fog, and forecasts hourly consumption.

## Final submission navigation

| Folder | Contents |
|---|---|
| [jalon2/](jalon2/) | Architecture report, historical source and original Wokwi archive |
| [jalon3/](jalon3/) | Integrated Team 13 implementation, experiments and validation evidence |
| [models/](models/) | Training notebooks, Python pipeline, model artifacts and inference code |
| [wokwi/](wokwi/) | Current ESP32 firmware, circuit, libraries and embedded model |
| [reports/](reports/) | Both milestone PDF reports |

The separate model and Wokwi folders are submission snapshots of the corresponding Jalon 3 files; the integrated runtime remains in jalon3.

## Jalon 3 : pipeline IA fonctionnel et communication MQTT operationnelle

The Team 13 implementation and validated evidence are in [jalon3/](jalon3/README.md). ESP32/Wokwi publishes MQTT telemetry through remote EMQX; the Fog stores readings in SQLite, acknowledges sequences and performs inference; the Docker-hosted Cloud AI service returns REST predictions to the Fog. Streamlit visualizes readings, anomalies and forecasts.

| Deliverable | Location |
|---|---|
| Jalon 3 report (final revision 11) | [PDF](reports/WattMind_Jalon3_NEXUS13_v11.pdf) |
| Jalon 2 architecture report | [PDF](reports/WattMind_Jalon2_Architecture_Report_v5.pdf) |
| Team 13 ESP32 / Wokwi | [jalon3/edge](jalon3/edge/) |
| Python Fog, Cloud, API and dashboard | [jalon3](jalon3/) |
| Training notebooks | [notebooks](jalon3/notebooks/) |
| Models, datasets and evaluation | [EXP002](jalon3/models/EXP002/) |
| Screenshots and test logs | [evidence](jalon3/evidence/) |
| Historical experiments and source variants | [experiments](jalon3/experiments/) |

## Validated results

On 22 December 2026, ten new Wokwi readings were forwarded from Fog to Cloud: 10 HTTP 200 responses and 10 matching Edge/Fog/Cloud decisions (under-voltage scenario). Normal operation, overload and recovery, model parity, and forecast replay are documented in the report and evidence directories. The Cloud inference service is deployed in a local Docker container; EMQX is a real remote broker. Cloud predictions return to the Fog, while the MQTT ACK returns to Wokwi. Firmware Wi-Fi outage recovery and restrictive production ACL enforcement remain separate limitations.

The original root `edge/` and `fog/` directories are **historical Jalon 2** source (Team 02 namespace). Use `jalon3/` for the current Team 13 implementation.

## Security

Live credentials are not committed. The repository firmware starts offline. Configure the private broker password locally before enabling MQTT. Do not publish credentials, raw runtime databases or unrelated screenshots.
