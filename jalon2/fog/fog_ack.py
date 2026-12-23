"""MQTT telemetry receiver with durable cumulative acknowledgements."""
import os, json, sqlite3, ssl
import paho.mqtt.client as mqtt

BASE = os.getenv("MQTT_BASE", "m2i2a/equipe02")
DEVICE = "meter01"
TOPIC = f"{BASE}/edge/{DEVICE}/mesures"
ACK = f"{BASE}/fog/{DEVICE}/ack"
db = sqlite3.connect("wattmind_edge.db")
db.executescript("""
CREATE TABLE IF NOT EXISTS records(device TEXT, boot TEXT, seq INTEGER, payload TEXT, PRIMARY KEY(device,boot,seq));
CREATE TABLE IF NOT EXISTS gaps(device TEXT, boot TEXT, lo INTEGER, hi INTEGER, PRIMARY KEY(device,boot,lo,hi));
CREATE TABLE IF NOT EXISTS watermark(device TEXT, boot TEXT, seq INTEGER, PRIMARY KEY(device,boot));
""")

def positive(x):
    return type(x) is int and 0 < x <= 4294967295

def on_connect(c, u, f, reason, properties):
    print("Connection:", reason, flush=True)
    if reason == 0:
        c.subscribe(TOPIC, qos=1)

def on_message(c, u, msg):
    try:
        p = json.loads(msg.payload)
        boot, dev = p["boot_id"], p["device"]
        if dev != DEVICE or not isinstance(boot, str) or not 1 <= len(boot) <= 32 or p.get("schema") != 1:
            return
        with db:
            if p.get("kind") == "gap":
                lo, hi = p["lost_from"], p["lost_to"]
                if not positive(lo) or not positive(hi) or hi < lo:
                    return
                db.execute("INSERT OR IGNORE INTO gaps VALUES(?,?,?,?)", (dev, boot, lo, hi))
            else:
                seq = p["seq"]
                if not positive(seq) or not all(k in p for k in ("uptime_ms","window_ms","quality","alert","power_w","energy_wh_boot")):
                    return
                db.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?)", (dev, boot, seq, json.dumps(p, allow_nan=False)))
            row = db.execute("SELECT seq FROM watermark WHERE device=? AND boot=?", (dev, boot)).fetchone()
            a = row[0] if row else 0
            while True:
                if db.execute("SELECT 1 FROM records WHERE device=? AND boot=? AND seq=?", (dev, boot, a+1)).fetchone():
                    a += 1
                    continue
                g = db.execute("SELECT MAX(hi) FROM gaps WHERE device=? AND boot=? AND lo<=? AND hi>=?", (dev, boot, a+1, a+1)).fetchone()[0]
                if g is not None:
                    a = g
                    continue
                break
            db.execute("INSERT OR REPLACE INTO watermark VALUES(?,?,?)", (dev, boot, a))
        if a:
            c.publish(ACK, json.dumps({"device":dev,"boot_id":boot,"ack_seq":a}), qos=1, retain=False)
        print("Committed", boot, "watermark", a, flush=True)
    except (ValueError, KeyError, TypeError, sqlite3.Error) as e:
        print("Rejected:", e, flush=True)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="wattmind-fog-ack02")
if os.getenv("MQTT_USER"):
    c.username_pw_set(os.environ["MQTT_USER"], os.getenv("MQTT_PASS", ""))
if os.getenv("MQTT_TLS", "1") == "1":
    c.tls_set(ca_certs=os.getenv("MQTT_CA") or None, cert_reqs=ssl.CERT_REQUIRED)
c.on_connect = on_connect
c.on_message = on_message
c.reconnect_delay_set(1, 30)
c.connect_async(os.environ["MQTT_HOST"], int(os.getenv("MQTT_PORT", "8883")), 60)
c.loop_forever(retry_first_connection=True)
