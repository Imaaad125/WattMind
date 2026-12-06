# WattMind

Household electricity monitoring and anomaly detection using an Edge–Fog–Cloud architecture.

**NEXUS — Team 02 | UMBB, M2 I2A | 2026–2027**

## Project structure

- `edge/` — ESP32 firmware and Wokwi circuit.
- `fog/` — MQTT telemetry receiver and SQLite acknowledgements.

## Getting started

Open the [Wokwi project](https://wokwi.com/projects/482698573388560385), import the files from `edge/` and start the simulation. See [Edge setup](edge/README.md) for configuration and testing.

The voltage and current inputs represent simulated RMS values. The temperature input is provided by a DHT22. Electrical power is calculated using an assumed power factor of 0.9.

## Development status

Jalon 2: Edge prototype source and MQTT receiver. Post-fix Wokwi compilation, sensor tests and broker integration remain to be verified. The full Fog and Cloud infrastructure is planned for the next milestone.
