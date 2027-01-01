# R2 — critical event onset to detection, PARTIAL

The frozen 14,116-byte EXP007 model has SHA-256 b31b9277395ef8feca8d1d1e5716bd0b299a971b08842948b2d271f0c6e8749a. A critical episode is a contiguous run of one label within a household/session. A hit is the first active decision **during** the episode. Alarm state already active at onset is identified in episodes.csv. Recovery predictions do not rescue a missed episode. The two paths are the EXP007 binary decision and the independent safety latch at the firmware default ≥1,800 W, release <1,620 W. Power is float32 V × I × 0.90. No test-driven model change.

| Synthetic cohort [I] | Episodes | AI within two windows / late / missed | Alarm within two windows / late / missed |
|---|---:|---:|---:|
| Archived overload | 270 | 267 / 1 / 2 | 264 / 4 / 2 |
| Archived spike | 259 | 255 / 0 / 4 | 238 / 0 / 21 |
| Fresh overload | 384 | 384 / 0 / 0 | 383 / 1 / 0 |
| Fresh spike | 384 | 384 / 0 / 0 | 352 / 0 / 32 |

The independent seeded replay used 48 new household IDs, 384 sessions and 46,080 valid 1 Hz windows. It shares the stable-load generator with the original study; it is synthetic, with grid-aligned starts and no physical acquisition jitter. Archived AI decisions come from the previously validated export. Fresh predictions run the frozen binary via its production Python reader. For both cohorts the alarm column replays firmware logic, resetting per session. Reported window indices measure label onset to first positive window on the nominal grid. They cannot identify physical sub-window onset, scheduler latency or radio latency.

**Diagnosis of all seven archived exceptions.** Four spikes lasted two or three windows (sessions 6057, 6058, 6087, 6091). The classifier stayed negative throughout. All were below the safety threshold. A 13-window overload in 6079 also stayed below threshold; both paths missed it. A 14-window overload in 6092 reached 1,857 W; the safety path activated in window one while AI missed every window. In 6078 the AI detected in window three, one window before power first exceeded the alarm threshold. Duration alone cannot explain the sustained misses. The observed AI failures are present at classifier input/output before transport; the labels describe injected events and need not coincide with a fixed wattage crossing. The files contain averaged inputs, so any additional effect of ADC phase, window averaging, or physical scheduling cannot be isolated.

**Timing context [I].** The existing 240-window-per-placement QEMU study found zero decision returns exceeding 2 s; it contained only four critical onsets. S1/S2/S3 maxima were 1020.239/1019.342/943.876 ms. The separate firmware stimulus recorded 900.289 ms for a spike and 900.422 ms for an overload. These measurements concern their specified inputs. MQTT acknowledgments are excluded. See ../Placement_Comparison/RESULTS.md and exp007/timed.json.

**Reproduce** from repository root with pandas, numpy and matplotlib. The original firmware files remain frozen. The probe injects averaged windows at the production processing queue, preloads earlier history, and paces each labeled window at one second from simulated onset. The measured endpoint is decision and alarm availability together at the output queue; this includes process logging. The probe does not simulate ADC sampling within those windows.
```sh
D=03_Simulation/EXP007/R2_Validation
MPLBACKEND=Agg python "$D/evaluate.py"
T=$(mktemp -d)
python "$D/prepare_probe.py" "$T/probe.h"
WM_BUILD_ROOT="$T" WM_RECOVERY=1 WM_RECOVERY_HEADER="$T/probe.h" bash phase1/compile.sh
bash "$D/run_qemu.sh" "$T/build" "$BOOT_APP0_BIN" "$QEMU_XTENSA" "$T/serial.log" R2_DONE
```
Use the Arduino ESP32 2.0.17 toolchain and libraries specified in the placement README. BOOT_APP0_BIN is its tools/partitions/boot_app0.bin and QEMU_XTENSA is Espressif's ESP32 QEMU executable. The QEMU launcher needs the esptool Python module.

Analyze the completed serial capture with `python "$D/analyze_qemu.py" "$T/serial.log"`. It checks every affected episode against the archived first-positive window and the independent alarm reconstruction. The UART extract preserves only measurement frames and the completion marker. The build-size summary includes the injected stimulus table.

**Targeted firmware result [I].** For session 6078 the first positive AI record was available at 3,012.017 ms and the first active safety-alarm record at 4,007.628 ms. In 6092 the safety-alarm record arrived at 1,006.029 ms; AI stayed negative. These are paced, queue-injected QEMU observations from simulated onset. Field scheduling and physical onset remain open.
