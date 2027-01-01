# WattMind - NEXUS13

Residential electricity monitoring and anomaly detection using simulated ESP32, Fog and Cloud services. UMBB, M2 I2A, 2026-2027.

[Wokwi simulation](https://wokwi.com/projects/484840493362604033) (anonymous access and credential safety confirmed by the team).

## Milestones

- [Jalon 1](jalon1/) - project sheet and initial Gantt.
- [Jalon 2](jalon2/) - architecture and initial prototype.
- [Jalon 3](jalon3/) - integrated implementation, updated to EXP007.
- [Milestone reports](reports/) - historical reports, not the final report.
- [Wokwi source](wokwi/) and [model snapshots](models/).
- [Cloud service](cloud/) and [Docker deployment](docker/).

The canonical reproduction tree is 02_Code_Source. The root edge/ and fog/ folders are historical prototypes. The final report is a separate deliverable.

## Run locally

Python 3.11 and Docker Desktop are required for the full service setup.

```powershell
cd 02_Code_Source/jalon3
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_fog.py
docker compose up --build -d
.\.venv\Scripts\python.exe run13.py
```

Dashboard: http://localhost:8513; Fog API: http://localhost:8773/docs; Cloud: http://localhost:8877.
The local demo replays historical EXP002 input records, not physical sensors. For private MQTT setup see the [installation guide](02_Code_Source/README_FINAL.md).

## Source layout

| Component | Location |
|---|---|
| ESP32 / FreeRTOS | 02_Code_Source/jalon3/edge |
| Fog / SQLite / MQTT | 02_Code_Source/jalon3/fog.py |
| REST / Dashboard | 02_Code_Source/jalon3/api.py, dashboard13.py |
| Cloud / Docker | 02_Code_Source/jalon3/cloud.py, compose.yaml |
| AI / model export | 02_Code_Source/jalon3/experiments/EXP007 |
| Notebooks | 02_Code_Source/jalon3/notebooks |
| Validation | 02_Code_Source/exp007, phase1, historical_experiments |
| Datasets | 04_Donnees |
| Figures | 03_Simulation/Scientific_Graphs |

## Results and limitations

EXP007: 43,040 independent synthetic test windows; F1 97.71%, precision 97.62%, recall 97.80%, overload recall 99.32%, spike recall 97.23%. Model export: 14,116 bytes.
The historical placement study is distinct from EXP007. The controlled EXP007 placement comparison is complete: 240 matched windows, mean S1 960.17 ms, S2 959.13 ms and S3 906.92 ms [I], F1 99.40% per placement. See [placement evidence](03_Simulation/EXP007/Placement_Comparison/RESULTS.md). Unconditional R2 and complete monthly billing accuracy remain partial. MQTT recovery passed the tested access-denial and bounded-buffer trials; browser restart persistence failed. Simulation only.

See [EXP007 reproduction](02_Code_Source/exp007/README.md) and [dataset attribution](04_Donnees/README.md). No new software license is asserted. AI assistance was used during development and documentation; the team retains responsibility for validation and interpretation.

### Final R2 and R4 validation

- [R2](03_Simulation/EXP007/R2_Validation/README.md): 522/529 archived episodes within two nominal windows; 768/768 fresh stable-load episodes in the first window. PARTIAL.
- [R4](03_Simulation/EXP007/R4_Validation/README.md): original UCI archive reproduced 32,783 hourly rows; monthly-equivalent charge error 5.68% mean, 11.64% maximum, zero complete truth months. PARTIAL.
