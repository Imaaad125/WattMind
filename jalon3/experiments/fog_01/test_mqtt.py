from test_fog import *
from amqtt.broker import Broker
import asyncio
async def run():
    broker=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:18884'}},'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
    await broker.start()
    db=connect_db(':memory:')
    c=client(db)
    e=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    acks=[]
    def receive(c,u,m): acks.append(json.loads(m.payload)['ack_seq'])
    e.on_message=receive
    try:
        for x in [c,e]: x.connect('127.0.0.1',18884)
        async def tick():
            for _ in range(40):
                for x in (c,e): x.loop(.001)
                await asyncio.sleep(.003)
        await tick()
        e.subscribe(ACK,1)
        await tick()
        for seq in [2,1,1,3]:
            e.publish(SOURCE,json.dumps(packet(seq)))
            await tick()
        assert acks==[2,2,3],acks
        assert db.execute('select count(*) from readings').fetchone()[0]==3
        print('PASS: local MQTT 2,1,1,3 -> ACK 2,2,3; 3 unique readings')
    finally:
        c.disconnect()
        e.disconnect()
        await broker.shutdown()
asyncio.run(run())
