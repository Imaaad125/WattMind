"""Extract only measurement frames from the serial stream and verify episode outcomes."""
import sys
from pathlib import Path
import pandas as pd
out=Path(__file__).resolve().parent
lines=Path(sys.argv[1]).read_text().splitlines()
assert 'R2_DONE' in lines
raw=[line for line in lines if line.startswith('R2ROW,') or line=='R2_DONE']
(out/'qemu_measurements.log').write_text('\n'.join(raw)+'\n')
records=[list(map(int,line.split(',')[1:])) for line in raw[:-1]]
data=pd.DataFrame(records,columns=['session','window','ai','alarm','onset_to_record_us'])
data.to_csv(out/'qemu_windows.csv',index=False)
results=[]
for e in pd.read_csv(out/'exceptions.csv').itertuples():
    g=data[data.session==e.session]
    assert g.window.tolist()==list(range(1,e.duration+1))
    row={'session':e.session,'event':e.event,'n':len(g)}
    for path in ('ai','alarm'):
        hit=g[g[path]==1]
        expected=getattr(e,path+'_window')
        assert (hit.empty and pd.isna(expected)) or (not hit.empty and hit.window.iloc[0]==expected)
        row[path+'_first_ms']=None if hit.empty else hit.onset_to_record_us.iloc[0]/1000
    results.append(row)
pd.DataFrame(results).to_csv(out/'qemu_episodes.csv',index=False)
print(pd.DataFrame(results).to_string(index=False))
