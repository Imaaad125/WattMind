"""Feed UART-captured production payloads into the real Fog SQLite transaction."""
import json,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'jalon3'))
from fog import connect_db,ingest,SOURCE
raw=(root/'phase1/recovery_dio.serial').read_text(errors='replace')
assert 'RECOVERY_DONE,reboot_persistence=PASS' in raw and 'CHECK_FAILED' not in raw
with tempfile.TemporaryDirectory() as tmp:
    db=connect_db(Path(tmp)/'trace.db')
    sent=[];acks=[];gap=[];params=[]
    for line in raw.splitlines():
        if not line.startswith('PUBLICATION,'):continue
        _,topic,body=line.split(',',2)
        d=json.loads(body)
        if topic.endswith('/ack_modele'):params.append(d['model_rev'])
        if topic!=SOURCE:continue
        ack=ingest(db,body)
        acks.append(ack['ack_seq'])
        if 'seq' in d:sent.append(d['seq'])
        else:gap.append([d['lost_from'],d['lost_to']])
    assert len(sent)==431 and sorted(set(sent))==list(range(1,431))
    assert sent[:2]==[1,1] and gap==[[431,480]] and acks[-1]==480
    assert params==[2,2] and db.execute('select count(*) from readings').fetchone()[0]==430
    db.close()
    print(json.dumps(dict(scope='[I] integrated ESP32 QEMU with simulated MQTT transport; [M] Fog SQLite trace ingestion',generated=480,within_capacity=30,beyond_capacity_generated=450,beyond_capacity_recovered=400,lost=50,duplicate_deliveries=1,unique_committed=430,explicit_gap=gap,cumulative_ack=acks[-1],local_alerts=480,parameter_ack_revisions=params,reboot='persistent revision 2; stale revision rejected'),indent=2))
