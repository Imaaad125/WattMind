# AI models and training - WattMind

- [Training notebooks](notebooks/): original and Team 13 EXP002 notebooks, WP6 baseline and revision.
- [EXP002 trained artifacts and evaluation](EXP002/): model data, metrics, predictions, and supporting files.
- [Baseline WP6 training code](baseline/): original Python pipeline, notebook, data and evaluation outputs from the starter archive, kept for reproducibility and comparison.
- [Inference code and model files](runtime/): Python inference, temporal model, forecast parameters, compact C++ model header and Cloud service.

Training is performed manually by the team, not automatic retraining. Forecasting uses historical UCI household electricity consumption; anomaly evaluation uses simulated labeled samples. These are distinct from live Wokwi telemetry. The integrated application and evidence remain in [Jalon 3](../jalon3/). This folder is a submission snapshot, not a second deployed application.
