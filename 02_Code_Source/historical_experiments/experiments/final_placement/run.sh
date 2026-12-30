#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
image=${WM_IMAGE:-wattmind-registry-local:check}
container=$(docker create --network host "$image" python -m uvicorn instrument:app --port 18479 --no-access-log)
broker=''
cleanup(){ docker rm -f "$container" >/dev/null; if [ -n "$broker" ]; then kill "$broker" 2>/dev/null || true; fi; rm -rf "$tmp"; }
trap cleanup EXIT
install -m 644 instrument.py "$tmp/instrument.py"
docker cp "$tmp/instrument.py" "$container":/service/instrument.py
docker start "$container" >/dev/null
printf '%s\n' 'listener 18885 127.0.0.1' 'allow_anonymous true' 'set_tcp_nodelay true' > "$tmp/mosquitto.conf"
mosquitto -c "$tmp/mosquitto.conf" > "$tmp/broker.log" 2>&1 &
broker=$!
sleep 1
kill -0 "$broker"
python bench.py
python summarize.py
