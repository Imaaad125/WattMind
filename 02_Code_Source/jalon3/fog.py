"""WattMind receiver for the meter01 telemetry stream."""
import json, sqlite3, ssl, getpass, re, math, socket, sys, os
from pathlib import Path
import paho.mqtt.client as mqtt

HOST=os.getenv('WM_MQTT_HOST', '')
SOURCE='m2i2a/equipe13/edge/meter01/mesures'
ACK='m2i2a/equipe13/fog/meter01/ack'
STATUS='m2i2a/equipe13/edge/meter01/status'
DB=Path(__file__).with_name('wattmind.db')

def connect_db(path):
    db=sqlite3.connect(path)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA synchronous=FULL')
    db.executescript("""
    CREATE TABLE IF NOT EXISTS device_state(
      device TEXT PRIMARY KEY, boot TEXT, online INTEGER, observed TEXT);
    CREATE TABLE IF NOT EXISTS readings(
      device TEXT, boot TEXT, seq INTEGER, body TEXT NOT NULL,
      received TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(device,boot,seq));
    CREATE TABLE IF NOT EXISTS gaps(
      device TEXT, boot TEXT, first INTEGER,last INTEGER,body TEXT,
      PRIMARY KEY(device,boot,first,last));
    CREATE TABLE IF NOT EXISTS progress(
      device TEXT, boot TEXT, upto INTEGER,PRIMARY KEY(device,boot));
    """)
    return db

def require(ok):
    if not ok: raise ValueError('invalid telemetry or sequence conflict')

def ingest(db, payload):
    require(len(payload)<=4096)
    d=json.loads(payload)
    require(isinstance(d,dict) and d.get('device')=='meter01' and d.get('schema')==1)
    key=(d['device'],d['boot_id'])
    require(isinstance(key[1],str) and re.fullmatch('[0-9a-f]{16}',key[1]))
    body=json.dumps(d,sort_keys=True,allow_nan=False)
    gap=d.get('kind')=='gap'
    if gap:
        a,b=d['lost_from'],d['lost_to']
    else:
        require('kind' not in d and d.get('quality') in ('ok','invalid_window','temp_invalid'))
        require(type(d['alert']) is bool)
        for field in ('vrms_v','irms_a','power_w','energy_wh_boot','temp_c','uptime_ms','window_ms','model_rev'):
            val=d[field]
            if val is None and ((field=='temp_c' and d['quality']!='ok') or
              (field in ('vrms_v','irms_a','power_w') and d['quality']=='invalid_window')): continue
            require(type(val) in (int,float) and math.isfinite(val))
        a=b=d['seq']
    require(type(a) is int and type(b) is int and 1<=a<=b<=4294967295)
    with db:
        db.execute('INSERT OR IGNORE INTO progress VALUES(?,?,0)',key)
        n=db.execute('SELECT upto FROM progress WHERE device=? AND boot=?',key).fetchone()[0]
        if gap:
            require(not db.execute('SELECT 1 FROM readings WHERE device=? AND boot=? AND seq BETWEEN ? AND ?',key+(a,b)).fetchone())
            db.execute('INSERT OR IGNORE INTO gaps VALUES(?,?,?,?,?)',key+(a,b,body))
        else:
            require(not db.execute('SELECT 1 FROM gaps WHERE device=? AND boot=? AND ? BETWEEN first AND last',key+(a,)).fetchone())
            k=key+(a,)
            db.execute('INSERT OR IGNORE INTO readings(device,boot,seq,body) VALUES(?,?,?,?)',k+(body,))
            prev=json.loads(db.execute('SELECT body FROM readings WHERE device=? AND boot=? AND seq=?',k).fetchone()[0])
            # Firmware refreshes this counter on replay.
            prev.pop('dropped',None); d.pop('dropped',None)
            require(prev==d)
        while True:
            k=key+(n+1,)
            if db.execute('SELECT 1 FROM readings WHERE device=? AND boot=? AND seq=?',k).fetchone():
                n+=1
                continue
            end=db.execute('SELECT max(last) FROM gaps WHERE device=? AND boot=? AND ? BETWEEN first AND last',k).fetchone()[0]
            if end is None: break
            n=end
        db.execute('UPDATE progress SET upto=? WHERE device=? AND boot=?',(n,)+key)
    return dict(device=key[0],boot_id=key[1],ack_seq=n)

def client(db):
    c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='wm13-fog-'+socket.gethostname()[:16],protocol=mqtt.MQTTv311)
    def connected(c,u,flags,reason,props):
        print('Connection:',reason,flush=True)
        if not reason.is_failure: c.subscribe([(SOURCE,1),(STATUS,1)])
    def subscribed(c,u,mid,codes,props):
        print('Subscription:',*[str(x) for x in codes],flush=True)
    def receive(c,u,msg):
        if msg.topic==STATUS:
            try:
                require(len(msg.payload)<=512)
                d=json.loads(msg.payload)
                require(isinstance(d,dict) and d.get('device')=='meter01' and type(d.get('online')) is bool and isinstance(d.get('boot_id'),str) and re.fullmatch('[0-9a-f]{16}',d['boot_id']))
                with db:
                    db.execute('INSERT OR REPLACE INTO device_state VALUES(?,?,?,CURRENT_TIMESTAMP)',(d['device'],d['boot_id'],int(d['online'])))
            except (ValueError,TypeError,sqlite3.Error):
                print('Invalid device status',flush=True)
            return
        if msg.topic!=SOURCE or msg.retain: return
        try:
            ack=ingest(db,msg.payload)
        except (ValueError,KeyError,TypeError,OverflowError,sqlite3.Error,RecursionError) as err:
            print('Rejected; no ACK:',err,flush=True)
            return
        if ack['ack_seq']:
            result=c.publish(ACK,json.dumps(ack),qos=1,retain=False)
            print('Committed',ack['boot_id'],'ACK queued' if result.rc==0 else 'ACK enqueue failed',ack['ack_seq'],flush=True)
    c.on_connect=connected
    c.on_subscribe=subscribed
    c.on_message=receive
    return c

if __name__=='__main__':
    db=connect_db(DB)
    if '--status' in sys.argv:
        for row in db.execute('SELECT boot,upto,(SELECT count(*) FROM readings r WHERE r.boot=p.boot),(SELECT count(*) FROM gaps g WHERE g.boot=p.boot) FROM progress p'):
            print('boot=%s acknowledged-through=%d stored=%d gap-reports=%d'%row)
        sys.exit()
    c=client(db)
    if not HOST or not os.getenv('WM_MQTT_USER'):
        raise SystemExit('Set WM_MQTT_HOST and WM_MQTT_USER for live mode.')
    c.username_pw_set(os.environ['WM_MQTT_USER'],getpass.getpass('MQTT password: '))
    c.tls_set_context(ssl.create_default_context())
    c.connect_async(HOST,8883,30)
    c.enable_logger()
    try: c.loop_forever(retry_first_connection=True)
    except KeyboardInterrupt: pass
    finally:
        c.disconnect()
        db.close()
