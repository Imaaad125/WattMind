import re,sys
import pandas as pd
from pathlib import Path
lines=re.findall(r'BENCH,([^,\s]+),(\d+),(S[123]),([01]),(\d+),(\d+)',Path(sys.argv[1]).read_text())
df=pd.DataFrame(lines,columns=['boot','seq','case','decision','after_window_ms','window_ms'])
assert len(df)>0
for k in ['seq','decision','after_window_ms','window_ms']: df[k]=df[k].astype(int)
df=df.drop_duplicates(['boot','seq','case'])
pairs=df.groupby(['boot','seq']).filter(lambda g:len(g)==3)
print('unique rows',len(df),'matched rows',len(pairs),'disagreements',sum(pairs.groupby(['boot','seq']).decision.nunique()>1))
assert len(pairs)>=300
pairs['from_window_start_ms']=pairs.after_window_ms+pairs.window_ms
print(pairs.groupby('case').from_window_start_ms.agg(['count','mean','std','median',lambda x:x.quantile(.95),'max']))
