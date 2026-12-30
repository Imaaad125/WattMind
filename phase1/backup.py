"""Create a focused, verified backup from committed Git objects. No worktree secrets."""
import argparse,hashlib,io,re,subprocess,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('output',type=Path);args=p.parse_args()
root=Path(__file__).resolve().parents[1]
def git(*args):return subprocess.check_output(['git','-C',str(root),*args])
commit=git('rev-parse','HEAD').decode().strip()
# Scope: executable Phase 1 implementation, reproduction inputs, setup and evidence.
paths=['exp007','jalon3/experiments/EXP007','jalon3/exp007_inference.py','PHASE1_CHECKPOINT.md','phase1','jalon3/experiments/EXP006','jalon3/edge','jalon3/experiments/update_security/acl','jalon3/experiments/EXP005/check.cpp','jalon3/experiments/EXP005/inference.h','jalon3/experiments/EXP005/model.h','jalon3/experiments/EXP005/run.py','jalon3/experiments/EXP005/freeze.json','jalon3/models/EXP002/train.csv','jalon3/models/EXP002/uci_predictions.csv','jalon3/notebooks/WattMind_EXP002_Team13.ipynb']
paths += ['jalon3/'+f for f in ('api.py','fog.py','fog_forward.py','cloud.py','dashboard13.py','demo.py','run13.py','requirements.txt','test_fog.py','ai.py','model_data.h','forecast.json','temporal.json','temporal.py','model_registry.py','relay_parameters.py','phase1_features.py','phase1_inference.py','phase1_routes.py','phase1_status.py','compose.yaml','Dockerfile','.dockerignore','examples.csv','edge_metrics.csv','uci_metrics.csv')]
names=git('ls-tree','-r','--name-only',commit,'--',*paths).decode().splitlines()
assert all(any(n==path or n.startswith(path+'/') for n in names) for path in paths)
keys=re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|(?:https?|mqtts?)://[^/\s:@]+:[^/\s@]+@')
assignment=re.compile(rb'(?im)^\s*(?:#define\s+WM_MQTT_PASS\s+|MQTT_PASS(?:\[\])?\s*=\s*)["\x27][^"\x27]+["\x27]')
manifest={}
with zipfile.ZipFile(args.output,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in names:
        f=Path(name)
        assert f.name!='wm_private.h' and f.suffix not in ('.elf','.pem','.key','.db','.pyc')
        if f.suffix=='.bin':assert f.name in ('exp006.bin','exp007.bin','int8_candidate.bin')
        body=git('show',commit+':'+name)
        if keys.search(body) or assignment.search(body):raise SystemExit('Sensitive indicator in '+name)
        z.writestr(name,body)
        manifest[name]=hashlib.sha256(body).hexdigest()
    z.writestr('BACKUP_MANIFEST.txt','Git '+commit+'\n'+''.join(f'{v}  {k}\n' for k,v in manifest.items()))
with zipfile.ZipFile(args.output) as z:
    assert z.testzip() is None and all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in manifest.items())
print(len(manifest),'verified files',hashlib.sha256(args.output.read_bytes()).hexdigest())
