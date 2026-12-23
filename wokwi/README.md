# Wokwi ESP32 - Team 13

Import the files into a Wokwi ESP32 project:

- [sketch.ino](sketch.ino): acquisition, FreeRTOS tasks, alert, embedded AI, MQTT and acknowledgement logic.
- [diagram.json](diagram.json): simulated circuit.
- [libraries.txt](libraries.txt): Arduino dependencies.
- [model_data.h](model_data.h): compact embedded model.

The repository sketch defaults to offline mode. To connect to the team's private TLS MQTT broker, configure the password locally and set MQTT_ENABLED to true. The current topic namespace is m2i2a/equipe13; do not use the Jalon 2 Team 02 namespace. Do not commit the password. See [Jalon 3 evidence](../jalon3/evidence/) and [integrated runtime](../jalon3/).
