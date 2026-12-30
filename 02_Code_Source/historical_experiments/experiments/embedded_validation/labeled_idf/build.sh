#!/bin/sh
set -eu
cd "$(dirname "$0")"
python prepare.py
image=espressif/idf:v5.3.2
id=$(docker create "$image" bash -lc 'cd /project/labeled_idf && idf.py -D IDF_TARGET=esp32 build && idf.py size')
trap 'docker rm -f "$id" >/dev/null' EXIT
temp=$(mktemp -d)
mkdir -p "$temp/labeled_idf/main" "$temp/exp005_replay"
cp CMakeLists.txt "$temp/labeled_idf/"
cp main/CMakeLists.txt main/replay.cpp main/inputs.inc "$temp/labeled_idf/main/"
cp ../exp005_replay/features.h ../exp005_replay/inference.h ../exp005_replay/model.h "$temp/exp005_replay/"
docker cp "$temp" "$id":/project
rm -rf "$temp"
docker start -a "$id" >build.log 2>&1
test "$(docker inspect --format '{{.State.ExitCode}}' "$id")" = 0
mkdir -p build
for f in exp005_labeled.bin exp005_labeled.elf flasher_args.json partition_table bootloader; do
    docker cp "$id:/project/labeled_idf/build/$f" build/
done
