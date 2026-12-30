"""Real local HTTP + SQLite + Streamlit AppTest; uses temporary DB and local ephemeral port."""
import os,json,subprocess,sys,socket,tempfile,time
from pathlib import Path
import requests
root=Path(__file__).resolve().parents[1]/'jalon3'
sys.path.insert(0,str(root))
from fog import connect_db,ingest
from test_fog import packet
from exp007_inference import predict_history
from streamlit.testing.v1 import AppTest

def main():
    with tempfile.TemporaryDirectory() as tmp:
        dbpath=Path(tmp)/'temporary.db'
        db=connect_db(dbpath)
        rows=[dict(packet(i),ai_version='EXP007',edge_ai=0) for i in range(1,40)]
        for i in [1,0,*range(2,len(rows))]:ingest(db,json.dumps(rows[i]))
        db.close()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        os.environ.update(WATTMIND_API_URL=url,WATTMIND_DB=str(dbpath))
        proc=subprocess.Popen([sys.executable,'-m','uvicorn','api:app','--port',str(port),'--no-access-log'],cwd=root)
        try:
            for _ in range(80):
                try:
                    if requests.get(url+'/health',timeout=1).ok:break
                except requests.ConnectionError:time.sleep(.1)
            latest=requests.get(url+'/measurements/latest').json()
            expected=predict_history(rows[-33:])
            assert latest['seq']==39 and latest['fog_exp007']==expected
            assert requests.post(url+'/predict/EXP007/window',json={'readings':rows[-33:]}).json()['anomaly']==expected
            assert requests.post(url+'/predict/EXP007/window',json={'readings':[]}).status_code==422
            os.chdir(root)
            app=AppTest.from_file('dashboard13.py',default_timeout=20).run()
            assert not list(app.exception),list(app.exception)
            assert 'Voltage' in [m.label for m in app.metric]
            assert any('EXP007' in c.value for c in app.caption)
            assert any(m.label=='Predicted' for m in app.metric)
            assert {'EXP007 - current frozen model','EXP002 - historical anomaly study'}.issubset({x.value for x in app.subheader})
            values={str(v) for table in app.dataframe for v in table.value.to_numpy().flatten()}
            assert {'97.71%','97.62%','97.80%','99.32%','97.23%'}.issubset(values),values
            db=connect_db(dbpath)
            ingest(db,json.dumps(dict(packet(40),quality='temp_invalid',temp_c=None)))
            assert requests.get(url+'/measurements/latest').json()['fog_exp007'] is None
            ingest(db,json.dumps(packet(41)))
            assert requests.get(url+'/measurements/latest').json()['fog_exp007']==predict_history([packet(41)])
            ingest(db,json.dumps(dict(packet(45),ai_history=4)))
            assert requests.get(url+'/measurements/latest').json()['fog_exp007'] is None
            assert requests.get(url+'/health').json()['device_status']=='Unknown'
            db.close()
            print('PASS local Fog API, SQL ordering, limit=1 history, invalid window/reset, request validation, dashboard render, voltage, model version and forecast [M]')
        finally:
            proc.terminate();proc.wait()
if __name__=='__main__':main()
