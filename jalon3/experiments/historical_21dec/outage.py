"""Simulate an Edge retaining samples during a broker outage."""
from test_fog import *
from amqtt.broker import Broker
import asyncio, contextlib
async def phase(path,seqs,expected):
    b=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:18896'}},'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
    await b.start()
    db=connect_db(path)
    f=client(db)
    e=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    acks=[]
    def ack(c,u,m):acks.append(json.loads(m.payload)['ack_seq'])
    e.on_message=ack
    def send(client_,body):client_.publish(SOURCE,json.dumps(body))
    try:
        for c in (f,e):c.connect('127.0.0.1',18896)
        async def tick(n=25):
            for _ in range(n):
                for c in (f,e):c.loop(.001)
                await asyncio.sleep(.003)
        await tick()
        e.subscribe(ACK,1)
        await tick()
        for seq in seqs:send(e,packet(seq))
        await tick(130)
        n=db.execute('select count(*) from readings').fetchone()[0]
        assert n==expected==acks[-1],(n,acks)
        return n
    finally:
        for c in (e,f):c.disconnect()
        db.close()
        await b.shutdown()
async def run():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'outage.db'
        with contextlib.redirect_stdout(open(os.devnull,'w')):
            await phase(p,range(1,11),10)
            await asyncio.sleep(1)
            queue=[packet(n) for n in range(11,41)]
            await phase(p,[10,12,11]+[x['seq'] for x in queue],40)
        print('PASS: stopped and restarted broker and receiver. 10 initial, 30 buffered, 3 duplicates, 40 unique, cumulative ACK 40.')
if __name__=='__main__':
    import os
    asyncio.run(run())
