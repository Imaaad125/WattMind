# PC validation and graphical demonstration

Use Python 3.11 or 3.12, Git, Docker, Arduino CLI and ESP32 core 2.0.17. The commands below assume Bash (WSL for the build helpers). From the repository root install the runtime in a virtual environment with `python -m pip install -r jalon3/requirements.txt requests`. Frozen evaluation requires no retraining. The original training environment versions are in phase1/ml_versions.txt.

1. Run `python phase1/graphical.py /tmp/wattmind-demo/sketch`. For Wokwi Web upload the seven generated source/configuration files to a private project with the existing diagram. The firmware defaults to offline. Vary the voltage/current controls; set the DHT22 temperature; observe serial [EDGE] and [AI] and the independent alarm LED. Return power below 90% of the active limit to clear it.
2. For Wokwi for VS Code install the ESP32 board and libraries:
   ```bash
   url=https://espressif.github.io/arduino-esp32/package_esp32_index.json
   arduino-cli core update-index --additional-urls "$url"
   arduino-cli core install esp32:esp32@2.0.17 --additional-urls "$url"
   arduino-cli lib install "ArduinoJson@6.21.5" "PubSubClient@2.8" "DHT sensor library for ESPx@1.19"
   project=/tmp/wattmind-demo/sketch
   arduino-cli compile --fqbn esp32:esp32:esp32:FlashMode=dio,FlashFreq=40 --build-path "$project/build" "$project"
   python -m pip install esptool==4.8.1
   b="$project/build"
   core="$HOME/.arduino15/packages/esp32/hardware/esp32/2.0.17"
   python -m esptool --chip esp32 merge_bin --fill-flash-size 4MB -o "$b/wattmind-merged.bin" 0x1000 "$b/sketch.ino.bootloader.bin" 0x8000 "$b/sketch.ino.partitions.bin" 0xe000 "$core/tools/partitions/boot_app0.bin" 0x10000 "$b/sketch.ino.bin"
   ```
   Open the generated sketch folder and start the Wokwi simulator. For private live tests only, provide WM_ENABLE_MQTT, WM_MQTT_USER and WM_MQTT_PASS in a local wm_private.h and recompile privately. Keep the header, build directory and authenticated binaries outside any export.
3. From jalon3 run `docker compose up --build -d`, then `python run13.py --live`; enter the Fog password interactively. Dashboard http://localhost:8513. Run `python fog_forward.py 100` in another terminal and vary inputs. Archive the generated JSONL with model identity, boot and sequence. Compare the returned EXP006 decisions with Edge telemetry. Test the stale indicator by stopping arrivals.
4. For a parameter release use the validated device, revision and threshold schema in model_registry.py. Start the Cloud service with WATTMIND_PARAMETER_FILE pointing to the privately mounted release JSON. Run `python relay_parameters.py http://127.0.0.1:8877/registry/parameters/meter01 BROKER_HOST FOG_USER`; enter password at prompt. Verify applied ACK, updated telemetry revision and the same revision after resetting the device. Restore the prior threshold with a higher revision.
5. For R2 capture at least 100 comparable local rising-stimulus-to-LED delays and separately capture MQTT round trips identified by boot and sequence. For R6 stop the Fog or broker for 30 then 450 valid 1-Hz records on separate fresh boots; keep acquisition running. Restore connection, reconcile generated/committed/duplicates/explicit loss intervals and alert continuity. Retain serial and SQLite output. An outage beyond the volatile 400-record capacity cannot satisfy unconditional zero loss.

For EXP006 host parity use the archived training environment (Python, scikit-learn, pandas, NumPy versions listed in ml_versions.txt) and g++17. To replay the acquired scheduling trace under QEMU 9, compile with WM_SCHEDULE=1, then run `phase1/qemu.sh "$WM_BUILD_ROOT/build" "$core/tools/partitions/boot_app0.bin" phase1/schedule_final.serial 'LAT,205,'` followed by `python phase1/summarize_schedule.py`. Write fresh traces to a separate directory when preserving the archived measurements.
