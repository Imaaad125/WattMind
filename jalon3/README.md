# WattMind - Jalon 3 / Team 13

Namespace: `m2i2a/equipe13`, device `meter01`. The electrical signals are simulated; power factor is assumed to be 0.90.

## Local demo (Windows PowerShell)

From the repository root:

```powershell
cd jalon3
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run13.py
```

The local demo publishes test data through a loopback broker (port 18884), stores readings and displays them at http://127.0.0.1:8513. It is separate from the live Wokwi/EMQX validation. API docs: http://127.0.0.1:8773/docs.

## Live Wokwi and EMQX

1. Import the four files in `edge/` into a private Wokwi ESP32 project.
2. In your private Wokwi copy, enter the MQTT credentials locally and set `MQTT_ENABLED=true`. Keep TLS enabled; do not commit the password. Confirm the correct Team 13 topic prefix.
3. Configure the private EMQX user permissions: Edge publishes `m2i2a/equipe13/edge/#` and subscribes to `m2i2a/equipe13/fog/#`; Fog uses the inverse. Review broker-wide ACL enforcement separately.
4. Run `.venv\Scripts\python.exe run13.py --live` and enter the Fog password at the local prompt; keep the terminal open.
5. Start Wokwi. Verify increasing sequence numbers, acknowledgements and the dashboard.

## Docker Cloud inference

With Docker running, from `jalon3/`:

```powershell
docker compose up -d --build
curl.exe http://127.0.0.1:8877/health
.venv\Scripts\python.exe fog_forward.py 10
```

Start or restart Wokwi while the forwarder is waiting for fresh readings. The verified result was `Delivered 10 requested 10 agreement 10` (22 December 2026). The forwarder writes JSONL with row IDs, inputs, HTTP status and decisions to `evidence/`. To stop Docker: `docker compose down`. The service is local Docker (port 8877), not claimed to be deployed on an external public VM.

## AI and datasets

- `notebooks/WattMind_EXP002_Team13.ipynb`: reviewed manually run training notebook; synthetic anomaly data uses disjoint household partitions; UCI household electric power consumption is used for hourly forecasting (UCI 235, DOI 10.24432/C58K54, CC BY 4.0). The original EXP002 notebook and earlier WP6 baseline notebooks are retained for reproducibility.
- `models/EXP002/`: exported C++ header, serialized models, CSV splits, predictions and metrics.
- `model_data.h` and `edge/model_data.h`: compact deployed model. `forecast.json` and `temporal.json` support the forecast and Fog temporal model. Runtime does not automatically retrain.
- `ai.py`, `temporal.py`, `cloud.py`, `api.py`, `fog.py`, `dashboard13.py`: runtime sources.

## Tests and evidence

```powershell
.venv\Scripts\python.exe test_fog.py
.venv\Scripts\python.exe test_local13.py
```

See `evidence/team13_22dec/fog_cloud_20261222_173854.jsonl` for fresh live Cloud inference, `evidence/screenshots/` for the reviewed screenshots, `evidence/historical_21dec/` for prior scenario/RTT/benchmark logs, and `evidence/review/` for the validation audits. Historical data and scripts use the original namespace and should not be treated as fresh Team 13 tests. The Wokwi screenshots with visible editors were cropped to the simulation/serial panel to protect configuration credentials. Network capture summaries and derived statistics are included; unrestricted raw packet captures and runtime DBs stay on the local PC.

The `experiments/historical_21dec/` scripts are archived research artefacts and may need their original working directory or separate dependencies. For current execution use `run13.py` and the instructions above.
