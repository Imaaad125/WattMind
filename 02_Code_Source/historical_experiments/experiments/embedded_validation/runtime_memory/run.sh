#!/bin/sh
set -eu
cd "$(dirname "$0")"
image=espressif/idf:v5.3.2
id=$(docker create "$image" bash -lc 'set -e; cd /project/runtime_memory; idf.py -D IDF_TARGET=esp32 build; cd build; python -m esptool --chip esp32 merge_bin --fill-flash-size 2MB -o /tmp/probe.bin 0x1000 bootloader/bootloader.bin 0x8000 partition_table/partition-table.bin 0x10000 exp005_memory.bin; q=$(find /opt/esp/tools/qemu-xtensa -name qemu-system-xtensa | head -1); "$q" -machine esp32 -nographic -serial file:/tmp/probe.serial -drive file=/tmp/probe.bin,if=mtd,format=raw & pid=$!; trap "kill $pid 2>/dev/null || true" EXIT; for i in {1..60}; do if grep -q MEMORY_DONE /tmp/probe.serial 2>/dev/null; then exit 0; fi; sleep 1; done; exit 1')
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"; docker rm -f "$id" >/dev/null' EXIT
mkdir -p "$tmp/runtime_memory/main" "$tmp/exp005_replay"
cp CMakeLists.txt sdkconfig.defaults "$tmp/runtime_memory/"
cp main/* "$tmp/runtime_memory/main/"
cp ../exp005_replay/features.h ../exp005_replay/inference.h ../exp005_replay/model.h "$tmp/exp005_replay/"
docker cp "$tmp" "$id":/project
docker start -a "$id" > build.log 2>&1
docker cp "$id":/tmp/probe.serial raw.serial
test "$(docker inspect --format '{{.State.ExitCode}}' "$id")" = 0
