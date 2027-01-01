import tempfile
from fog import *
def packet(n):
    return dict(device='meter01',boot_id='b7de9a2e0a2a7e08',schema=1,seq=n,quality='ok',alert=False,vrms_v=228.76,irms_a=1.99,power_w=410.26,energy_wh_boot=n*.114,temp_c=24,uptime_ms=n*1000,window_ms=1000,model_rev=0,ts_utc=None,dropped=0)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.db'
        db=connect_db(path)
        def check(d,n): assert ingest(db,json.dumps(d))['ack_seq']==n
        check(packet(2),0)
        check(packet(1),2)
        db.close()
        db=connect_db(path)
        check(dict(packet(1),dropped=4),2)
        assert db.execute('select count(*) from readings').fetchone()[0]==2
        check(packet(5),2)
        check(dict(device='meter01',boot_id=packet(1)['boot_id'],schema=1,kind='gap',lost_from=3,lost_to=4),5)
        check(dict(packet(1),boot_id='0123456789abcdef'),1)
        for d in [packet(4),dict(packet(1),power_w=0),dict(packet(6),device='other')]:
            try: check(d,0)
            except ValueError: continue
            raise AssertionError('invalid record accepted')
        db.close()
        print('PASS: ordering, restart, deduplication, gaps, boot isolation, invalid and conflicting records')
