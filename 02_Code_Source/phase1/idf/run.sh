#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
tmp=$(mktemp -d)
cp -r phase1/idf "$tmp/project"
python3 phase1/prepare_probe.py "$tmp/project/main"
cp jalon3/edge/exp006{,_model}.h "$tmp/project/main/"
id=$(docker create espressif/idf:v5.3.2 bash -lc '
set -eu;cd /project;idf.py -D IDF_TARGET=esp32 build;cd build
python -m esptool --chip esp32 merge_bin --fill-flash-size 2MB -o /tmp/flash.bin 0x1000 bootloader/bootloader.bin 0x8000 partition_table/partition-table.bin 0x10000 exp006_target.bin
q=$(find /opt/esp/tools/qemu-xtensa -name qemu-system-xtensa |head -1)
"$q" -machine esp32 -nographic -serial file:/tmp/uart -drive file=/tmp/flash.bin,if=mtd,format=raw & pid=$!
trap "kill $pid 2>/dev/null || true" EXIT
for i in {1..100};do if grep -q TARGET_DONE /tmp/uart 2>/dev/null;then exit 0;fi;sleep 1;done;exit 1')
trap 'rm -rf "$tmp";docker rm -f "$id" >/dev/null' EXIT
docker cp "$tmp/project" "$id":/project
docker start -a "$id" >phase1/idf.log 2>&1
docker cp "$id":/tmp/uart phase1/idf.serial
test "$(docker inspect --format '{{.State.ExitCode}}' "$id")" = 0
