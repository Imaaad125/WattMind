#!/bin/bash
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=${WM_BUILD_ROOT:-$(mktemp -d)}
mkdir -p "$tmp/sketch"
cp "$repo"/jalon3/edge/{sketch.ino,model_data.h,exp007.h,exp007_model.h} "$tmp/sketch/"
if [ "${WM_RECOVERY:-0}" = 1 ]; then
    python3 "$repo/phase1/prepare_recovery.py" "$tmp/sketch" "${WM_RECOVERY_HEADER:-$repo/phase1/recovery.h}"
fi
arduino-cli compile -j 3 --fqbn "${WM_BOARD:-esp32:esp32:esp32:FlashMode=dio,FlashFreq=40}" --build-path "$tmp/build" --build-property "build.extra_flags=-DWM_ENABLE_MQTT=${WM_NETWORK:-0} -DARDUINO_HOST_OS=linux -DARDUINO_FQBN=esp32" "$@" "$tmp/sketch"
