# WattMind NEXUS13 — Phase 1 technical handover

Development branch `phase1-technical-development`. Implementation and initial evidence commit `79bfd81`. Canonical runtime is `jalon3/`. Preserve the historical deployment and its archived recordings when demonstrating the branch. [M] denotes observed host/build results, [I] denotes simulated ESP32 performance, [E] denotes a calculated bound or estimate.

## Quality and export

All four rows use the same 20,000 held-out windows from 20 fresh synthetic households. Percentages are sample-level, including the critical-event recalls. Confusion matrices are recorded as [[TN,FP],[FN,TP]] in `paired_models.json`. This is a model comparison; the historical EXP002 placement results concern a different experiment.

| Model | Precision | Recall | F1 | Overload detections / 1,648 | Spike detections / 140 |
|---|---:|---:|---:|---:|---:|
| EXP002 |95.79%|85.39%|90.29%|1,299|103|
| EXP003 |87.62%|97.24%|92.18%|1,614|136|
| EXP005 |89.59%|96.29%|92.82%|1,600|134|
| EXP006 |97.49%|97.51%|97.50%|1,625 (98.60%)|133 (95.00%)|

EXP006 selected a depth-4, 60-tree boosted classifier using 12,000 distinct validation windows. The feature generator uses only current and previous valid windows in the session. Fresh test data were generated after freezing the configuration. Validation F1 97.19%, overload recall 97.59%, spike recall 100%. Frozen-model test matrix [[14807,127],[126,4940]]. The spike target was met exactly on 140 labeled spike windows. No real-home anomaly detection claim follows from this synthetic cohort.

The selected float32-node export occupies 14,196 bytes; original and exported test decisions match. The alternative 7,492-byte int8 encoding calibrated on training data changed 57 decisions. Accuracy fell from 98.735% to 98.670% (0.065 percentage points); F1 was 97.38%. The deployed branch uses the frozen float32 export. See `jalon3/experiments/EXP006/{freeze,held_out,int8}.json`.

## System evidence

| Scope | Observed result | Raw evidence under phase1/ |
|---|---|---|
| Network-enabled full ESP32 build [M] | 954,797 B program storage; 79,496 B static dynamic-memory allocation; 248,184 B available before runtime allocations. Ring 25,600 B. | network_build.log, linked_symbols.txt |
| Integrated processing replay [I] | 20,000/20,000 matching ESP32 decisions, including production power calculation, session resets and temporal features. Mean 212.6771 µs, sample SD 85.3955 µs from features through decision, 32 warm-up windows excluded. Sampled heap stayed at 332,784 B in this replay configuration. Final UART stack field was truncated. | full_replay.serial, replay_build.log, probe.h |
| Isolated model working memory [I] | Zero task heap allocations under a positive-control hook; 776 B observed task stack use; 520 B static history. The 160 B temporary features are already on the stack. The full 4,096 B reserved stack plus history gives a conservative 4,616 B budget [E], below 60,000 B. | idf.serial, idf/main/replay.cpp |
| Feature and prediction parity | 800,000/800,000 host feature values, 20,000/20,000 decisions [M]. Docker scored 200/200 varied held-out windows correctly against the exported decisions. Actual QEMU Edge publications forwarded through Fog and Cloud yielded 35/35 HTTP 200 and 35/35 matching decisions on a high-load trace covering history saturation. | parity.log, docker_check.log, forward_trace.jsonl |
| Parameter updates | Cloud release → Fog relay → authenticated local MQTT/TLS → ESP32 callback and applied ACK confirmed for revision 7, retry 7, and revision 8 restoring an earlier limit. QEMU adapter replaces radio transport. Separate reboot test recovered revision 2 and rejected stale revision 1. This updates the power threshold; model weights are firmware assets. | relay_check.log, recovery.json, recovery_dio.serial |
| Recovery | QEMU processed all 480 local alerts. After 30 windows, all 30 recovered. After 450 more, 400 recovered and 50 were explicitly lost. A real local MQTT/SQLite replay across a Fog restart committed 430 unique records, tolerated one duplicate and ACKed 480 including the loss interval. | recovery.json, mqtt_replay.log |
| Dashboard and API | Actual Streamlit render, forecast, voltage and model version; temporary SQLite and local HTTP validation of missing/invalid windows, history, sequence gaps and unknown device status. Broker status is the last observed status; freshness is based on arrival time. | integration.py, integration.log |
| Energy charges | All 11 test months have incomplete hourly coverage. August has 455/744 hours. Previously supplied energy-charge estimate: 5.68% mean error, 10/11 below 10%, 11.64% maximum in August; taxes and fixed charges excluded. | billing_coverage.csv, billing_coverage.py |

## Engineering checklist

| Original task IDs | Status | Acceptance scope |
|---|---|---|
| 1–7 | PASS | Historical models compared; disjoint synthetic cohorts; validation selection, frozen held-out evaluation, compact export. |
| 8–14 | PASS | Production FreeRTOS temporal inference, gap resets, EXP002 and threshold fallback, Fog/Cloud support, compiled resource totals and scoped working-memory evidence. |
| 15–16 | PASS (local integration) | Versioned parameter relay and firmware ACK, NVS reboot and higher-revision restoration. Radio path on this firmware still requires workstation validation. |
| 17–18 | PARTIAL | Sequence losses reported; overflow and duplicate recovery tested. Volatile ring limits zero-loss operation. |
| 19 | PASS (configuration) | Existing TLS certificate verification and ACL retained. Team reports prior EMQX 13/13 and local security 12/12; these counts were not rerun. |
| 20–23, 25 | PASS (local) | Live schema, measurement display, active model, status and freshness, historical forecast and CSV export. |
| 24 | PARTIAL | Coverage quantified; complete billed months and actual comparable invoices missing. |
| 26–27, 29–30 | PASS (local) | Full network build, service integration, local MQTT, matched inference and container evidence. |
| 28 | PARTIAL | Task scheduling and stack sampled under emulation. Target hardware and radio scheduling under load remain open. |
| 31 | PASS (source); hosted demo BLOCKED | Credential-free graphical project generated from the canonical firmware; workstation Wokwi replay and private live broker test remain. |

## Reproduction

Commands executed from repository root include `python phase1/forward_check.py`, `python phase1/integration.py`, `python phase1/mqtt_replay.py`, `python phase1/verify_recovery.py`, `python phase1/billing_coverage.py`, and `python phase1/graphical.py NEW_DIRECTORY`. The forward check uses the image from `docker build -t wattmind-phase1:tested jalon3`. For a proxy with a private CA, add `--secret id=pip_ca,src=/etc/ssl/certs/ca-certificates.crt`. Existing training and parity evidence can be inspected without executing training.

Firmware commands: `WM_NETWORK=1 phase1/compile.sh`; `WM_REPLAY=1 phase1/compile.sh`; `WM_RECOVERY=1 phase1/compile.sh`; `WM_SCHEDULE=1 phase1/compile.sh`. Set WM_BUILD_ROOT to a different scratch directory for each. For the end-to-end parameter bridge use `WM_RECOVERY=1 WM_RECOVERY_HEADER="$PWD/phase1/relay_probe.h" phase1/compile.sh`, merge its flash as in PC.md and run `python phase1/relay_check.py /path/to/qemu-system-xtensa merged.bin` with Mosquitto, mosquitto_passwd and OpenSSL on PATH. Disposable test identities are generated at execution. ESP32 core 2.0.17, DIO/40 MHz, ArduinoJson 6.21.5, PubSubClient 2.8 and DHTesp 1.19. Native ESP-IDF replay uses Docker espressif/idf:v5.3.2. The network build enables MQTT with blank credentials for measurement. Graphical setup, OTA limitations, manual tests and exact PC commands are in PC.md.

Historical team-supplied milestones (EXP005 Wokwi 10,000; EXP002 normal 214 and varied 688 matching; remaining 244 quota-blocked; historical Fog recovery 238/238) retain their original model and test scopes. No authenticated live result for EXP006 is inferred from them.
