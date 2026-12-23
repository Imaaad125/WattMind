"""Disposable loopback broker. Passwords stay inside the ephemeral container."""
import subprocess
script=r'''
set -eu
cd /tmp
PW=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
mosquitto_passwd -b -c /tmp/pw edge "$PW"
mosquitto_passwd -b /tmp/pw fog "$PW-f"
cat > acl <<EOF
user edge
topic write m2i2a/equipe02/edge/#
topic read m2i2a/equipe02/fog/#
user fog
topic read m2i2a/equipe02/edge/#
topic write m2i2a/equipe02/fog/#
EOF
cat > test.conf <<EOF
listener 1883 127.0.0.1
allow_anonymous false
password_file /tmp/pw
acl_file /tmp/acl
log_type all
EOF
mosquitto -c test.conf > broker.log 2>&1 &
sleep 3
if mosquitto_pub -t check -m bad; then exit 2; fi
echo 'PASS anonymous rejected'
A=m2i2a/equipe02/fog/meter01/ack
T=m2i2a/equipe02/edge/meter01/mesures
mosquitto_sub -u fog -P "$PW-f" -t "$T" -q 1 -W 30 -C 1 > received &
S=$!
sleep 3
mosquitto_pub -u edge -P "$PW" -q 1 -t "$T" -m reading
wait $S
grep -qx reading received
echo 'PASS Edge to Fog'
mosquitto_sub -u edge -P "$PW" -t "$A" -q 1 -W 30 -C 1 > back &
S=$!
sleep 3
mosquitto_pub -u edge -P "$PW" -q 1 -t "$A" -m wrong || true
mosquitto_pub -u fog -P "$PW-f" -q 1 -t "$A" -m ack
wait $S
grep -qx ack back
grep -qi 'denied publish' broker.log
echo 'PASS forbidden Edge publish denied and Fog ACK received'
'''
subprocess.run(['docker','run','--rm','--network','none','--user','mosquitto','--entrypoint','sh','eclipse-mosquitto:2.1.4-alpine','-ec',script],check=True)
