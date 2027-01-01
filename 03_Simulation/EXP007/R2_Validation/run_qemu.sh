#!/bin/bash
set -eu
build=$1
boot_app=$2
qemu=$3
dest=$4
marker=$5
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python -m esptool --chip esp32 merge_bin --fill-flash-size 4MB -o "$tmp/flash.bin" 0x1000 "$build/sketch.ino.bootloader.bin" 0x8000 "$build/sketch.ino.partitions.bin" 0xe000 "$boot_app" 0x10000 "$build/sketch.ino.bin"
speed=()
if [ "${WM_ICOUNT:-0}" = 1 ]; then speed=(-icount shift=3,sleep=off); fi
"$qemu" "${speed[@]}" -machine esp32 -nographic -serial file:"$dest" -drive file="$tmp/flash.bin",if=mtd,format=raw >/dev/null 2>"$tmp/stderr" & pid=$!
trap 'kill "$pid" 2>/dev/null || true;rm -rf "$tmp"' EXIT
for ((i=0;i<${WM_TIMEOUT:-90};i++)); do
 if grep -Fq "$marker" "$dest" 2>/dev/null;then sleep 1;exit 0;fi
 if ! kill -0 "$pid" 2>/dev/null;then cat "$tmp/stderr";exit 1;fi
 sleep 1
done
exit 1
