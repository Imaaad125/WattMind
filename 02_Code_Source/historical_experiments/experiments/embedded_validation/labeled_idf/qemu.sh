#!/bin/sh
set -eu
cd "$(dirname "$0")"
id=$(docker create espressif/idf:v5.3.2 bash -lc 'cd /replay && python -m esptool --chip esp32 merge_bin --fill-flash-size 2MB -o /tmp/flash.bin 0x1000 bootloader/bootloader.bin 0x8000 partition_table/partition-table.bin 0x10000 exp005_labeled.bin && q=$(find /opt/esp/tools/qemu-xtensa -type f -name qemu-system-xtensa | head -1) && exec "$q" -machine esp32 -drive file=/tmp/flash.bin,if=mtd,format=raw -nographic -serial file:/tmp/target.serial -d cpu_reset,guest_errors -D /tmp/debug')
trap 'docker rm -f "$id" >/dev/null' EXIT
docker cp build "$id":/replay
docker start "$id" >/dev/null
python - "$id" <<'PY'
import subprocess,sys,time
from pathlib import Path
container=sys.argv[1]
for _ in range(120):
    check=subprocess.run(['docker','exec',container,'grep','-q','EXP005_DONE,min_heap=','/tmp/target.serial'],capture_output=True)
    if check.returncode==0:break
    time.sleep(1)
else: raise SystemExit("No completion marker in QEMU UART")
subprocess.run(['docker','cp',container+':/tmp/target.serial','target_capture.serial'],check=True)
PY
python verify.py target_capture.serial > target_metrics.json
