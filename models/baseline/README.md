# WattMind | WP6 experiment 01
Open WattMind_WP6.ipynb in Google Colab and run all cells, or install requirements.txt and run python pipeline.py on a CPU. The notebook and Python script implement the same pipeline. A C++11 compiler named g++ enables the desktop parity check. Results are under WattMind_WP6/. Colab also creates WattMind_results.zip. Save executed cloud outputs separately. This archive contains a local run only.

## Reading the results
20,000 synthetic one-second readings from 100 short sessions across 20 simulated homes. Split by household and date before fitting. The test set covers only 3 simulated homes and 15 sessions. The holdout is drawn from the same generator as training. No real data or UK-DALE validation has been used. Each split has a separate CSV. The event column is the injected state and anomaly is its binary label. Only the four features listed in metadata.json are model inputs.

The 1,800 W rule detects every overload and spike in this test but misses heat and voltage sag by design. The forest was trained for the broader task. Compact F1 of 0.998 fell to 0.716 on a sensitivity test using perturbed test inputs. Do not claim field performance. Collect benign high loads and weaker faults, then evaluate a revised generator on fresh sessions before selecting a final model.

The forecast uses a separate 6,720-row synthetic hourly series. At the beginning of hour t use UTC hour, Friday/Saturday indicator, and measured Wh at t−1, t−2, t−24 and t−48. MAPE excludes no rows after warm-up. The generator has a positive energy floor. Compute real hourly Wh from valid intervals in deployment, with a missing-history flag before 48 hours.

## ESP32 integration candidate
Copy model_data.h into a private Wokwi copy next to sketch.ino. Include it with #include "model_data.h". In processTask after computing p, use:
    
    int prediction = (w.valid && tv) ? wattmind::predict(w.v, w.i, p, t.c) : -1;

0 means ordinary, 1 means possible anomaly, −1 means unavailable. Store the value with its own Record before buffering. Keep the LED hysteresis rule and durable ACK protocol unchanged. The current command changes a threshold only. Installing this header requires a firmware rebuild. No broker credentials are included. Desktop output agreement does not demonstrate an ESP32 build. Test board resource use, 100 repeated latency trials, traffic and decision agreement across Cloud, Fog and Edge. Keep placement inputs identical. Monitor per-event recall on new labeled windows and review retraining if F1 < 0.90 or overload/spike recall < 0.95. These targets come from the team's project sheet.

Source basis: UMBB project brief V2 sections 4.2–4.3, WattMind Jalon 1 targets R1–R6 and Jalon 2 architecture v5 section 9. Cloud training, deployment and the placement study are outstanding.
