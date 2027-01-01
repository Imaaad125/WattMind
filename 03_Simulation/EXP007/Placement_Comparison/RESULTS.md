# Placement results

240 paired one-second windows in two held-out synthetic sessions. Latencies span the first sampled ADC value to a decision available at the metering application; identical QEMU clock for all [I].

| Placement | Mean ms | Sample SD | P95 | Maximum | Decisions over 2 s | Missed positive windows | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S1 | 960.168 | 6.124 | 965.947 | 1020.239 | 0 | 0 | 98.81% | 100.00% | 99.40% |
| S2 | 959.127 | 5.833 | 965.183 | 1019.342 | 0 | 0 | 98.81% | 100.00% | 99.40% |
| S3 | 906.918 | 2.618 | 908.906 | 943.876 | 0 | 0 | 98.81% | 100.00% | 99.40% |

## Interpretation

- S1: acquisition averaged 904.300 ms, leaving 55.868 ms from acquisition completion to decision availability. Onsets detected in the first window: 4/4; wholly missed episodes: 0. Correct first recovery decisions: 4/4.
- S2: acquisition averaged 904.300 ms, leaving 54.827 ms from acquisition completion to decision availability. Onsets detected in the first window: 4/4; wholly missed episodes: 0. Correct first recovery decisions: 4/4.
- S3: acquisition averaged 904.300 ms, leaving 2.618 ms from acquisition completion to decision availability. Onsets detected in the first window: 4/4; wholly missed episodes: 0. Correct first recovery decisions: 4/4.

The same frozen classifier yielded 240/240 three-way agreements. The two spike windows and single household limit statistical generalization. The wider independent validation remains the 43,040-window EXP007 quality evaluation.

S3 can decide locally before the uplink, database commit and network return. S2 and S1 both depend on that path. With a co-located Cloud and Fog, their ordering is sensitive to worker scheduling and shared transport. These results support keeping immediate alarms and compact detection at the Edge, Fog for local analysis/persistence and Cloud for deferred work. They do not establish a WAN speedup, energy advantage or hardware ranking.

Reconstructed application bytes [E]: 88,289 shared telemetry, 589,899 S1 HTTP request bodies, 2,532 S1 and 2,532 S2 MQTT return bodies. Historical Wokwi frame rates and energy/cost assumptions are in resources.csv.

R2 remains PARTIAL. Compare the controlled values here with the broader frozen evaluation, which included missed events, and the separate targeted local alarm timing in exp007/timed.json. Live distributed RTT, real Wi-Fi/TLS, remote Cloud and actual acquisition noise remain unmeasured by this test.
