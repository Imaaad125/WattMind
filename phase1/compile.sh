#!/bin/bash
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=${WM_BUILD_ROOT:-$(mktemp -d)}
mkdir -p "$tmp/sketch"
cp "$repo"/jalon3/edge/{sketch.ino,model_data.h,exp007.h,exp007_model.h} "$tmp/sketch/"
if [ "${WM_REPLAY:-0}" = 1 ]; then
    python3 "$repo/phase1/prepare_probe.py" "$tmp/sketch"
    # Suppress per-record logging outside the timing boundary for the accelerated replay.
    # Only the isolated build receives the deterministic fixture and hook.
    sed -i '/^void setup() {/i #include "phase1_probe.h"' "$tmp/sketch/sketch.ino"
    sed -i '/if (xTaskCreate(acquireTask/i\  run_probe(); return;' "$tmp/sketch/sketch.ino"
fi
if [ "${WM_RECOVERY:-0}" = 1 ]; then
    python3 "$repo/phase1/prepare_recovery.py" "$tmp/sketch" "${WM_RECOVERY_HEADER:-$repo/phase1/recovery.h}"
fi
if [ "${WM_SCHEDULE:-0}" = 1 ]; then python3 "$repo/phase1/schedule.py" "$tmp/sketch"; fi
if [ "${WM_LIVE_STIMULUS:-0}" = 1 ]; then python3 "$repo/exp007/timed_stimulus.py" "$tmp/sketch"; fi
arduino-cli compile -j 3 --fqbn "${WM_BOARD:-esp32:esp32:esp32:FlashMode=dio,FlashFreq=40}" --build-path "$tmp/build" --build-property "build.extra_flags=-DWM_ENABLE_MQTT=${WM_NETWORK:-0} -DARDUINO_HOST_OS=linux -DARDUINO_FQBN=esp32" "$@" "$tmp/sketch"
