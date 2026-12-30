import os,sys,subprocess,time,webbrowser,urllib.request,socket
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
live='--live' in sys.argv
os.environ['WM_MODE']='live' if live else 'demo'
procs=[]
def start(*args):
    procs.append(subprocess.Popen([sys.executable,*args]))
for port in ([8773,8513] if live else [8773,8513,18884]):
    with socket.socket() as s:s.bind(('127.0.0.1',port))
try:
    start('-m','uvicorn','api:app','--port','8773','--no-access-log')
    for i in range(60):
        try:
            urllib.request.urlopen('http://127.0.0.1:8773/health',timeout=1).close()
            break
        except OSError:time.sleep(.3)
    else:raise RuntimeError('API did not start')
    start('fog.py' if live else 'demo.py')
    start('-m','streamlit','run','dashboard13.py','--server.address=127.0.0.1','--server.headless=true','--browser.gatherUsageStats=false','--server.port=8513')
    for i in range(80):
        try:
            urllib.request.urlopen('http://127.0.0.1:8513/_stcore/health',timeout=1).close()
            if '--test' not in sys.argv:webbrowser.open('http://127.0.0.1:8513')
            break
        except OSError:time.sleep(.3)
    while all(p.poll() is None for p in procs):time.sleep(.5)
    raise RuntimeError('A service exited. See the messages above.')
except KeyboardInterrupt:pass
finally:
    for p in procs:
        if p.poll() is None:p.terminate()
