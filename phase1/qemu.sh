#!/bin/bash
# Run the Arduino build with the ESP32 bootloader and the core's OTA selector.
set -eu
build=${1:?Arduino build directory}
boot_app=${2:?Arduino core tools/partitions/boot_app0.bin}
dest=${3:-phase1/qemu.serial}
marker=${4:-PROBE,n=}
tmp=$(mktemp -d)
cp "$build"/sketch.ino{.bootloader.bin,.partitions.bin,.bin} "$tmp/"
cp "$boot_app" "$tmp/boot_app0.bin"
id=$(docker create -e STOP_MARKER="$marker" espressif/idf:v5.3.2 bash -lc '
set -eu
cd /firmware
python -m esptool --chip esp32 merge_bin --fill-flash-size 4MB -o /tmp/flash.bin 0x1000 sketch.ino.bootloader.bin 0x8000 sketch.ino.partitions.bin 0xe000 boot_app0.bin 0x10000 sketch.ino.bin
q=$(find /opt/esp/tools/qemu-xtensa -name qemu-system-xtensa |head -1)
"$q" -machine esp32 -nographic -serial file:/tmp/target.serial -drive file=/tmp/flash.bin,if=mtd,format=raw & pid=$!
trap "kill $pid 2>/dev/null || true" EXIT
for i in {1..300};do if grep -Fq "$STOP_MARKER" /tmp/target.serial 2>/dev/null;then sleep 2; exit 0;fi;sleep 1;done
exit 1')
trap 'docker rm -f "$id" >/dev/null; rm -rf "$tmp"' EXIT
docker cp "$tmp" "$id":/firmware
docker start -a "$id"
docker cp "$id":/tmp/target.serial "$dest"
test "$(docker inspect --format '{{.State.ExitCode}}' "$id")" = 0
