# WattMind — public EXP007 placement benchmark

[Results](03_Simulation/EXP007/Placement_Comparison/RESULTS.md) · [Method and reproduction](03_Simulation/EXP007/Placement_Comparison/README.md) · [Requirements matrix](preflight/requirements.csv)

This standalone publication retains the 240-window controlled experiment from source commit 1d04048456439e02b93285669f7246a334389063. All three acquisition-to-decision times are ESP32-QEMU simulator indications [I]. R2 remains PARTIAL. The copied measurements and recorded build hashes refer to the original run. The public replay sources default the deployment broker to localhost and omit an operator account name. These configuration edits do not change the forest or the loopback replay path. The original model payload and both generated EXP007 headers are byte-identical to the measured revision.

The tree includes the model assets required by the existing service image, historical summaries cited in resources.csv and a synthetic, compressed held-out dataset. Host loopback ports, simulated boot IDs and synthetic household IDs are part of the reproducible test protocol. No authenticated firmware image, private configuration header, academic PDF, environment cache or full project backup is included.

The scope of this publication audit is the commit reachable from this branch. Other public branches, older archives and cached copies have separate histories.
