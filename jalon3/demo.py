import asyncio,csv,secrets
from amqtt.broker import Broker
from test_fog import packet
from fog import *
async def run():
    b=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:18884'}},'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
    await b.start()
    db=connect_db(DB.with_name('demo.db'))
    fog=client(db)
    edge=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    boot=secrets.token_hex(8)
    pending={}
    def ack(c,u,m):
        a=json.loads(m.payload)
        if a.get('boot_id')==boot:
            for k in list(pending):
                if k<=a['ack_seq']:del pending[k]
            print('[SIM ACK]',a['ack_seq'],'pending',len(pending),flush=True)
    edge.on_message=ack
    edge.on_connect=lambda c,*_:c.subscribe(ACK,1)
    for c in [fog,edge]:c.connect('127.0.0.1',18884)
    with (Path(__file__).resolve().parents[1]/'04_Donnees/EXP002/test_predictions.csv').open(encoding='utf-8') as f:data=list(csv.DictReader(f))
    n=0
    energy=0
    alert=False
    try:
        while True:
            for _ in range(25):
                for c in [fog,edge]:c.loop(.001)
                await asyncio.sleep(.034)
            r=data[n%len(data)]
            n+=1
            d=packet(n)
            d.update({k:float(r[k]) for k in ['power_w','temp_c','vrms_v','irms_a']})
            alert=d['power_w']>=(1620 if alert else 1800)
            energy+=d['power_w']/3600
            d.update(boot_id=boot,alert=alert,energy_wh_boot=energy,uptime_ms=n*1000)
            pending[n]=json.dumps(d)
            for k in (list(pending) if n%5==0 else [n]):edge.publish(SOURCE,pending[k])
    finally:
        for c in [fog,edge]:c.disconnect()
        db.close()
        await b.shutdown()
if __name__=='__main__':asyncio.run(run())
