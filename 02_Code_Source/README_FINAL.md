# WattMind - NEXUS13 - reproduction guide

Frozen technical candidate: EXP007, implementation ba0ee0f, packaged commit cbbd6e6fb7f9c6b8e040842782ef01cb6bf2c247. Simulation-only project. The historical EXP002, EXP005 and EXP006 evidence is retained and must not be presented as EXP007 measurements.

## Setup (Windows PowerShell, Python 3.11, Docker Desktop)
From 02_Code_Source/jalon3:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_fog.py
docker compose up --build -d
Invoke-RestMethod http://127.0.0.1:8877/health
.\.venv\Scripts\python.exe run13.py --live
```
The health endpoint names the legacy default model EXP002. Use POST /predict/EXP007/window for EXP007; body contains readings, each with vrms_v, irms_a, power_w, temp_c. Cloud port 8877 maps to container port 8080. Fog API 8773, dashboard 8513. For private live mode set WM_MQTT_HOST and WM_MQTT_USER in your shell; supply the password interactively. For a local replay use run13.py without --live. Never commit credentials.

## Wokwi
Use the six browser files in 03_Simulation/EXP007/sketch (wokwi.toml is for CLI). Public offline copy must keep MQTT disabled. For a private authorized live copy only, use wm_private.h with WM_ENABLE_MQTT, WM_MQTT_HOST, WM_MQTT_USER and WM_MQTT_PASS. Do not submit that header or authenticated firmware. Public Wokwi: https://wokwi.com/projects/484840493362604033 (team-confirmed anonymous access and credential safety). After tests, rotate exposed credentials if applicable.

## Evidence and reproduction
See exp007/README.md for training, parity and QEMU commands; do not retrain the frozen model just to demonstrate it. Python ML versions in phase1/ml_versions.txt. See 03_Simulation/EXP007/Live_Evidence for browser and connected measurements, Consolidation for corrected requirements matrix and audits, Scientific_Graphs for plots, Historical_Placement_Analysis for version-specific S1/S2/S3 results. UCI preprocessing in 04_Donnees/preprocess_uci.py; use original source archive, DOI 10.24432/C58K54. Check digest against the archived audit before preprocessing. Historical hourly predictions are supplied. Run scripts that write outputs in a disposable copy.

## Interpretation
[M] measured; [I] simulated timing; [E] estimated. EXP007 synthetic F1 97.71%, critical recall 99.32% overload and 97.23% spike. 100/100 live cross-layer decisions agree; not independent accuracy. R2 partial (six missed episodes and one late); R4 partial (no complete monthly bills); R6 PASS scoped: Fog interruption 409/409; remote EMQX client-ID access interruption 1843/1843; overflow retained 400/400, discarded 308 with explicit gap 2284-2591. Not physical Wi-Fi loss. Browser stop/start reset revision to zero. Parameter updates are not full model replacement. Archived regressions passed. Codex reports clean Python 3.12 staging regression PASS; Windows verification and visual credential review remain separate. See technical freeze manifest. Do not publish the working evidence directory.

## Windows clean-environment validation (30 Dec 2026)
Fresh Python 3.11 environment: dependency install, pip check (zero broken requirements), isolated API/dashboard regression and forecast PASS. Exact versions and outputs: 03_Simulation/EXP007/Consolidation/windows_clean_install.log. Live runtime was not modified. Public Wokwi access and credential safety confirmed by the team. Technical preflight excludes academic documents, private/error screenshots and compiled executables; original evidence remains on PC.
