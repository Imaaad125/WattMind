import json,subprocess,sys,time,os,hashlib
from urllib.request import urlopen,Request
from urllib.error import URLError
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'jalon3'))
from exp007_inference import predict_history
import csv,gzip
root=Path(__file__).resolve().parents[1]
image=os.environ.get('WATTMIND_TEST_IMAGE','wattmind-exp007:verified')
expected=hashlib.sha256((root/'jalon3/edge/exp007.bin').read_bytes()).hexdigest()
actual=subprocess.check_output(['docker','run','--rm','--network','none','--entrypoint','python',image,'-c','import hashlib,pathlib; print(hashlib.sha256(pathlib.Path("edge/exp007.bin").read_bytes()).hexdigest())'],text=True).strip()
assert actual==expected,(actual,expected)
id=subprocess.check_output(['docker','run','-d','-p','127.0.0.1::8080',image],text=True).strip()
try:
    port=subprocess.check_output(['docker','port',id,'8080/tcp'],text=True).strip().split(':')[-1]
    url='http://127.0.0.1:'+port
    for _ in range(50):
        try:
            urlopen(url+'/health',timeout=2).close();break
        except (URLError,ConnectionError):time.sleep(.2)
    with gzip.open(root/'jalon3/experiments/EXP007/held_out.csv.gz','rt') as f:
        window=[]
        for i,r in enumerate(csv.DictReader(f)):
            if i==200:break
            window=(window+[ {k:float(r[k]) for k in ('vrms_v','irms_a','power_w','temp_c')} ])[-33:]
            req=Request(url+'/predict/EXP007/window',data=json.dumps({'readings':window}).encode(),headers={'Content-Type':'application/json'})
            result=json.load(urlopen(req,timeout=3))
            assert result['model']=='EXP007' and result['anomaly']==int(r['expected'])==predict_history(window)
    print('PASS 200/200 held-out windows, Cloud REST Docker/Python/expected [M]')
finally:subprocess.run(['docker','rm','-f',id],stdout=subprocess.DEVNULL,check=True)
