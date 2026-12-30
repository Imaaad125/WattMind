'''Forward fresh committed Fog readings to the local inference container.'''
import json, sqlite3, time, sys, requests
from pathlib import Path
from datetime import datetime, timezone
from exp007_inference import predict_history as predict007
from ai import predict
from phase1_inference import predict_history, matching_window
root=Path(__file__).resolve().parent
url='http://127.0.0.1:8877'
def main(n):
    db=sqlite3.connect((root/'wattmind.db').as_uri()+'?mode=ro',uri=True)
    http=requests.Session()
    http.trust_env=False
    health=http.get(url+'/health',timeout=3)
    health.raise_for_status()
    if health.json().get('status')!='ready': raise RuntimeError('Inference unavailable')
    cursor=db.execute('select coalesce(max(rowid),0) from readings').fetchone()[0]
    path=root/'evidence'/datetime.now().strftime('fog_cloud_%Y%m%d_%H%M%S.jsonl')
    print(path, 'start rowid',cursor,flush=True)
    deadline=time.monotonic()+max(60,4*n)
    count=matches=0
    with path.open('x',encoding='utf8') as f:
        while count<n and time.monotonic()<deadline:
            row=db.execute('select rowid,body,received from readings where rowid>? order by rowid limit 1',(cursor,)).fetchone()
            if not row:
                time.sleep(.2)
                continue
            rid,body,received=row
            d=json.loads(body)
            if d.get('quality')!='ok' or d.get('temp_c') is None:
                print('Skipped invalid row',rid)
                cursor=rid
                continue
            x={k:d[k] for k in ('vrms_v','irms_a','power_w','temp_c')}
            endpoint='/predict'
            if d.get('ai_version') in ('EXP006','EXP007'):
                recent=db.execute('SELECT body FROM readings WHERE device=? AND boot=? AND seq BETWEEN ? AND ?', (d['device'],d['boot_id'],max(1,d['seq']-32),d['seq']))
                by_seq={r['seq']:r for body, in recent for r in [json.loads(body)]}
                window=matching_window(by_seq,d)
                if not window:
                    print('Skipped row with incomplete Edge history',rid)
                    cursor=rid
                    continue
                x={'readings':[{k:r[k] for k in ('vrms_v','irms_a','power_w','temp_c')} for r in window]}
                endpoint=f"/predict/{d['ai_version']}/window"
                fog=(predict007 if d['ai_version']=='EXP007' else predict_history)(window)
            else:
                fog=predict(d)
            start=time.perf_counter()
            try:
                res=http.post(url+endpoint,json=x,timeout=3)
                ms=(time.perf_counter()-start)*1000
                res.raise_for_status()
            except requests.RequestException as e:
                print('Retrying',rid,type(e).__name__)
                time.sleep(1)
                continue
            result=res.json()
            ok=result['anomaly']==fog==d['edge_ai'] and result['model'].replace('-','')==d['ai_version']
            record=dict(rowid=rid,boot=d['boot_id'],seq=d['seq'],received_utc=received,reply_utc=datetime.now(timezone.utc).isoformat(),url=url+endpoint,inputs=x,edge=d['edge_ai'],edge_version=d['ai_version'],fog=fog,cloud=result,status=res.status_code,http_ms=ms,agreement=ok)
            print(json.dumps(record),file=f,flush=True)
            cursor=rid
            count+=1
            matches+=int(ok)
    print('Delivered',count,'requested',n,'agreement',matches)
    return 0 if count==n and matches==n else 1
if __name__=='__main__':
    sys.exit(main(int(sys.argv[1]) if len(sys.argv)>1 else 20))