"""Replay real captive ESP32 UART publications via the production Fog forwarder."""
import json,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.request import urlopen
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'jalon3'))
import fog
records={}
for line in (root/'phase1/recovery_dio.serial').read_text().splitlines():
    if line.startswith('PUBLICATION,'+fog.SOURCE+','):
        body=line.split(',',2)[2]
        d=json.loads(body)
        if 'seq' in d:records.setdefault(d['seq'],body)
cid=subprocess.check_output(['docker','run','-d','-p','127.0.0.1::8080','wattmind-phase1:tested'],text=True).strip()
try:
    port=subprocess.check_output(['docker','port',cid,'8080/tcp'],text=True).strip().split(':')[-1]
    url='http://127.0.0.1:'+port
    for _ in range(50):
        try:
            with urlopen(url+'/health',timeout=1):break
        except OSError:time.sleep(.2)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp);(path/'evidence').mkdir()
        db=fog.connect_db(path/'wattmind.db')
        runner='import sys, fog_forward as f;f.root=f.Path(sys.argv[1]);f.url=sys.argv[2];sys.exit(f.main(35))'
        with subprocess.Popen([sys.executable,'-c',runner,tmp,url],cwd=root/'jalon3',stdout=subprocess.PIPE,text=True) as proc:
            assert 'start rowid 0' in proc.stdout.readline()
            for i in range(1,36):fog.ingest(db,records[i])
            assert proc.wait(timeout=30)==0
        trace=[json.loads(x) for x in next((path/'evidence').glob('*.jsonl')).read_text().splitlines()]
        assert len(trace)==35 and all(x['agreement'] and x['status']==200 and x['edge_version']=='EXP006' for x in trace)
        (root/'phase1/forward_trace.jsonl').write_text(''.join(json.dumps({k:x[k] for k in ('seq','edge','fog','cloud','status','agreement')})+'\n' for x in trace))
        print('PASS 35/35 QEMU Edge decisions [I] matched actual Fog and container REST decisions [M]; captured high-load sequence replay; includes the 33-window history boundary.')
finally:subprocess.run(['docker','rm','-f',cid],stdout=subprocess.DEVNULL,check=True)
