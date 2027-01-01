# Frozen EXP007 placement comparison

**Question.** For the same acquired samples, when does the metering application have a binary decision available locally if the chosen evaluator is the Cloud service (S1), Fog service logic (S2), or ESP32 firmware (S3)? This is a controlled end-to-end replay. The Docker service, broker and Fog run on one Linux host. The Edge runs genuine Xtensa ESP32 code under Espressif QEMU. The UART adapter stands in for the radio. End-to-end times in all three columns therefore carry **[I]**. This is not a hosted Wokwi, remote EMQX, WAN or physical-device result.

## Workload and identity

- Base: exp007-live-correction at cbbd6e6. Frozen payload SHA-256: b31b9277395ef8feca8d1d1e5716bd0b299a971b08842948b2d271f0c6e8749a. The driver checks the model inside the running container and preparation checks the local bytes. The ESP32 build uses the paired frozen header, without retraining.
- Fixed selection ahead of execution: full sessions 1 and 2 of synthetic household 5000 from jalon3/experiments/EXP007/held_out.csv.gz, in saved order. 240 windows: 157 normal (including recovery), 81 overload and two one-window spikes. Recovery means the first normal window after a critical episode; independent labels originate in the generator. Two spikes are too few for a general spike-recall estimate.
- Voltages and currents are decoded back to their 12-bit ADC codes. For a recorded one-second window the ADC stimulus holds the same codes for ten readings spaced 100 ms apart, using the emulator clock. The real processing task computes power and maintains causal history. Remote evaluators receive the resulting four float values, serialized with nine significant digits. Verification checks transmitted readings against the original dataset, bounded only by float round-off.
- The benchmark forces a sequence gap at each session start to clear the actual Edge history; Fog and Cloud windows restart at the same boundary. Both remote workers receive the same ordered history of up to 33 windows. No truth labels drive the inference paths. The firmware packet also carries an independent Edge result as normal telemetry; neither remote evaluator consumes that result as a feature.

## Measurement

1. The Edge reads its monotonic microsecond clock immediately before taking the first ADC sample of the window. Acquisition spans nine nominal 100-ms intervals. The benchmark uses one outstanding acquisition at a time and waits for both remote returns before releasing the next window; this is not a throughput or exactly-1-Hz publishing test.
2. S3 stops the same clock after dequeueing the processed record with its decision. The production processing task, feature generator, frozen forest, EXP002 fallback and independent threshold alarm are compiled intact. Only the acquisition source, communications adapter and test entry point are staged. The returned microsecond field separately times EXP007 features plus scoring.
3. After Edge processing, the probe emits telemetry through UART. A loopback Mosquitto broker delivers it to a Fog callback (MQTT QoS 1). The actual Fog ingestion function validates the packet and commits to temporary SQLite, then the workers evaluate the matching history locally or POST it to the production Docker endpoint /predict/EXP007/window. They return the version-selected binary decisions through MQTT and the UART adapter. S1 and S2 stop the same Edge clock once the matching return has been decoded at the meter. No subtraction between computer clocks is used.
4. The common end is **decision available at the meter**. Remote wall time when a Cloud/Fog model internally finishes is a different boundary. In the integrated system the remote legs include the existing Edge processing preceding publication; removing this from the numbers would describe a different implementation. S1 and S2 run concurrently with alternating dispatch order; queueing, serial reporting, local TCP behavior and host contention affect the return timing.
5. The target runs 32 warm-up windows, then resets history. Host workers each receive 32 warm-up calls; the first measured transmission still includes first-use broker/Fog database effects. Summary includes all IDs without trimming. Sample SD uses n−1; P95 is the linear empirical quantile. A missed detection is a labeled positive with a negative decision; events with no positive before recovery are counted separately. Ground-truth classification is distinct from matching the frozen reference or matching each other.

## Evidence

inputs.csv gives labels, sequence IDs and ADC stimuli. uart.log gives source readings, local decisions, acquisition durations, S3 call times and both returned decisions. host_calls.csv contains S1 HTTP request-to-decoded-response and S2 local function durations [M]; these two call boundaries differ. matched.csv retains those separately from each end-to-end observation. summary.csv, summary.json, events.csv, placement.png and environment.txt accompany the analysis. Use analyze.py on the saved files to regenerate summaries without running another experiment.

The original EXP002 design used matched sequence IDs, separate HTTP/function/firmware boundaries, warm-up and loopback MQTT. Its historical 932-observation means (5.635 / 0.0863 / 0.0631 ms) mixed boundaries and concern another model. Corresponding implementation and raw summaries were inspected in jalon3/experiments/final_placement in the prior workspace and jalon3/evidence/historical_21dec. The Windows submission aliases under 02_Code_Source and 03_Simulation/Historical_Placement_Analysis were unavailable here. The canonical EXP007 code is under jalon3 and exp007.

## Reproduce from the repository root

Use a fresh checkout to retain the original evidence. Install Python 3.12 dependencies from jalon3/requirements.txt plus requests, NumPy and matplotlib. Install Mosquitto 2.x, Docker, Arduino CLI with ESP32 core 2.0.17, ArduinoJson 6.21.5, PubSubClient 2.8, DHTesp 1.19, Espressif QEMU Xtensa and esptool 4.x. The commands below assume Bash.

```bash
set -eu
D=03_Simulation/EXP007/Placement_Comparison
python "$D/prepare.py" /tmp/wm-placement-probe.h
WM_BUILD_ROOT=/tmp/wm-placement-build WM_RECOVERY=1 \
 WM_RECOVERY_HEADER=/tmp/wm-placement-probe.h phase1/compile.sh
b=/tmp/wm-placement-build/build
core="$HOME/.arduino15/packages/esp32/hardware/esp32/2.0.17"
python -m esptool --chip esp32 merge_bin --fill-flash-size 4MB \
 -o /tmp/wm-placement-build/flash.bin 0x1000 "$b/sketch.ino.bootloader.bin" \
 0x8000 "$b/sketch.ino.partitions.bin" 0xe000 "$core/tools/partitions/boot_app0.bin" \
 0x10000 "$b/sketch.ino.bin"
docker build -t wattmind-exp007:verified jalon3
python "$D/run.py" "$(command -v qemu-system-xtensa)" /tmp/wm-placement-build/flash.bin
python "$D/analyze.py"
```

For distributed validation, replay inputs.csv on a private instrumented Wokwi/ESP32 build. Preserve source IDs and per-boot histories; record the first acquisition timestamp and each returned decision timestamp at the meter. Replace the UART adapter and loopback broker with the actual MQTT/TLS path, place the REST endpoint on the intended remote Cloud and Fog on the workstation, and repeat the same deadline/quality analysis. Keep credentials out of source, traces and binaries shared for review.

## Secondary metrics and limits

resources.csv reuses earlier evidence at its original layer and scope. The size of the scratch replay image in build.log includes the test fixture and differs from the integrated network-enabled firmware size. Whole-process Cloud RSS includes the service runtime. Fog shares a host process with the bench and has no isolated memory measurement here. No new power measurement or placement-specific energy saving is inferred.

Run `python "$D/volumes.py"` with the project's Python runtime to reproduce message_bytes.csv and message_bytes.json from the UART trace. Counts are reconstructed [E] for the exact JSON serializers in run.py, one shared uplink and one result per remote location. The S1 HTTP request includes a full ordered history, up to 33 readings; its body grows during warm-up of the temporal state. This experiment does not capture HTTP response bytes, TCP/IP headers, MQTT control messages or TLS. The local broker is loopback-only and plaintext. Shared telemetry is counted once. No saving in production wire traffic is implied for S3. Auxiliary energy, timestamp and threshold fields in the transport envelope are fixture metadata; the four measurements, source IDs, history length and Edge decisions come from the target.

Robustness comes from separate interruption tests. The team's PC summary records 1,843/1,843 recovered within capacity; on overflow 400/400 retained records recovered, 308 incoming discarded and gap 2284–2591 reported. These are team-reported [I] outcomes under the specified conditions, not a new outage experiment or a claim of unconditional lossless recovery. See preflight/live_evidence.md. The browser-restart persistence limitation remains open.

For table/graph-only regeneration with the Python dependencies installed:
```sh
D=03_Simulation/EXP007/Placement_Comparison
python "$D/analyze.py"
python "$D/volumes.py"
python "$D/report.py"
```

Raw timing columns: DATA stores ID, actual history length, V, A, W, °C, Edge decision, S3 end-to-end µs, ADC span µs, feature+inference µs. RETURN stores ID, site (1/2), decision and end-to-end µs. The supplied RTC/Unix date does not participate in elapsed-time arithmetic. The driver uses a temporary copy of the flash image and isolated SQLite and broker state. No firmware image or private broker configuration is distributed.
