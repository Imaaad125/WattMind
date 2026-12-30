# EXP007 correction and reproduction

Base commit 6f63769. The original EXP006 artifacts, endpoint and prior evidence remain available. The firmware publishes EXP007 alongside the unchanged EXP002 fallback, and separately computes the safety alarm. No alarm flag, threshold decision, event type, household ID or session index enters the classifier.

**Cause.** The archived training generator used noisy voltage and brief injected events. Only 0.46% of adjacent voltage readings in the archived EXP002 training partition were identical, and its maximum labeled overload was 3,839.38 W. A stable, saturated ADC step is a different input regime. After 40 normal windows at the reported operating point, EXP006 first detects the 4,117.7 W step at overload window 17. Replacing only the three 16-window power features of window 16 with those from window 17 flips the frozen decision. Replacing the 1-, 4- or 32-window power block alone does not. A constant high load present from cold start is detected immediately. This isolates a learned dependence on history on this trace. No export disagreement was observed.

**Method.** EXP007 retains the causal feature calculation. Training adds independently seeded synthetic households with stable and noisy ADC-quantized voltage/current, clipping, step and ramp overloads, 1–3-window spikes, long holds, benign switching and recovery. Ground truth follows the simulated injection; during onset ramps the overloaded part begins at the generator's nominal overload level. Train, validation and test use disjoint household IDs and RNG streams. Gradient boosting configurations and cutoffs are compared on validation only; the exported forest is frozen before fresh test generation. No critical-event override runs at inference. Both fresh domains are synthetic. Transitions between whole 1-Hz windows do not cover arbitrary sub-window spikes or unseen physical installations.

**Evidence.** See jalon3/experiments/EXP007. freeze.json records candidates, selected validation scores, byte size and SHA-256. held_out.csv.gz contains raw fresh sequences, labels and exported decisions. held_out.json compares full/exported predictions. episode_delay.csv and audit.json include every episode/miss. A first positive on window one means detection by the end of the first affected 1-Hz window. Six legacy-generator episodes were missed and one detected in window three; unconditional two-second detection is unproved. All 384 stable-generator critical episodes triggered in their first window; all 384 first recovery windows were normal. Cold-start high loads are included separately from rising edges. The new synthetic evidence does not establish generalization on live hardware.

**Resources.** Full network-enabled ESP32 image: 954,717 B flash, 79,496 B static RAM. Integrated process replay: 2,920/2,920 expected outcomes, 59.81 µs mean, sample SD 155.76 µs [I]. With 2,220 B free of the 4,096 B process stack, observed stack use was 1,876 B. Static history is 520 B. Sampled free heap stayed at 332,784 B. Traversal/features use fixed storage; adding the entire stack reservation and history gives a conservative 4,616 B working-storage budget [E] excluding immutable model and unrelated firmware buffers. See full_build.log, replay_build.log and target.serial. A separate timed stimulus test instruments the original task boundaries with deterministic ADC/DHT inputs; stimulus.serial contains independent AI and alarm fields.

**Reproduce from 02_Code_Source.** Python dependencies for services are in jalon3/requirements.txt. For ML also use NumPy, scikit-learn and pandas (phase1/ml_versions.txt). The following commands write outputs, so run in a disposable checkout. Skip training to inspect existing frozen evidence.

```sh
o=jalon3/experiments/EXP007
python "$o/run.py"                   # optional complete regeneration
python "$o/audit.py"                 # frozen model diagnostic and episode metrics
python exp007/parity.py              # g++ required
python exp007/integration.py          # SQLite, Fog REST, Streamlit render
docker build -t wattmind-exp007:verified jalon3
python exp007/cloud_test.py
WM_BUILD_ROOT=/tmp/net WM_NETWORK=1 phase1/compile.sh
WM_BUILD_ROOT=/tmp/replay WM_REPLAY=1 phase1/compile.sh
WM_BUILD_ROOT=/tmp/stim WM_LIVE_STIMULUS=1 phase1/compile.sh
# core is the Arduino ESP32 2.0.17 installation directory
phase1/qemu.sh /tmp/replay/build "$core/tools/partitions/boot_app0.bin" /tmp/replay.serial 'PROBE,n='
phase1/qemu.sh /tmp/stim/build "$core/tools/partitions/boot_app0.bin" /tmp/stimulus.serial 'TRANS,19,'
```

For the graphical demonstration import the files under exp007/Wokwi into a private ESP32 Wokwi project. Network credentials are blank and offline mode is the default. Start at the reported normal settings, apply a one-window spike and a sustained current step, then restore normal current. Observe the EXP007 serial decision separately from the alarm LED. Browser normal, overload and recovery trials were subsequently observed; numerical evidence is retained in the submission. Full distributed EXP007 detection latency and browser restart persistence remain limitations. The archival Phase 1 handover describes EXP006.
