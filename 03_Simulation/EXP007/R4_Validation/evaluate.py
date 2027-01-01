"""evaluate.py uci_predictions.csv uci_hourly.csv [original.zip or raw text]"""
import calendar, hashlib, json, sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[2]/'jalon3'))
from ai import forecast
pred,processed=map(Path,sys.argv[1:3])
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def charge(kwh):
    blocks=[(0,125,1.7787),(125,250,4.1789),(250,1000,4.812),(1000,float('inf'),5.4796)]
    return sum(max(0,min(3*kwh,b)-a)*r/3 for a,b,r in blocks)
p=pd.read_csv(pred,index_col=0,parse_dates=True)
h=pd.read_csv(processed,index_col=0,parse_dates=True)
assert p.index.is_unique and h.index.is_unique
assert np.allclose(p.Wh,h.loc[p.index,'Wh'],atol=1e-8,rtol=0)
meta=dict(predictions_sha256=digest(pred),processed_sha256=digest(processed),saved_hours=len(h),prediction_hours=len(p),official_tariff='https://creg.gov.dz/wp-content/uploads/2021/11/Tarif-BT-BP-FR.pdf p.4, 54 M',unit='sum of 60 valid one-minute mean kW readings * 1000/60 = Wh',classification='[E]')
def rows(frame,scope):
    result=[]
    for month,g in frame.groupby(frame.index.to_period('M')):
        days=calendar.monthrange(month.year,month.month)[1]
        a,b=g[['Wh','Boosting']].sum()/1000
        actual,predicted=charge(a),charge(b)
        result.append(dict(scope=scope,month=str(month),hours=len(g),calendar_hours=days*24,coverage=len(g)/(days*24),actual_kwh=a,predicted_kwh=b,reference_DA=actual,forecast_DA=predicted,error_pct=100*abs(predicted-actual)/actual))
    return result
result=rows(p,'archived paired hours')
aug=p.loc['2010-08']
meta['august']=dict(observed_days=aug.index.normalize().nunique(),underpredicted_hours=int((aug.Boosting<aug.Wh).sum()),overpredicted_hours=int((aug.Boosting>aug.Wh).sum()))
if len(sys.argv)>3:
    raw=Path(sys.argv[3])
    meta['raw_file_sha256']=digest(raw)
    if zipfile.is_zipfile(raw):
        z=zipfile.ZipFile(raw)
        stream=z.open(next(n for n in z.namelist() if n.endswith('.txt')))
    else: stream=raw
    m=pd.read_csv(stream,sep=';',usecols=['Date','Time','Global_active_power'],na_values=['?'])
    t=pd.to_datetime(m.Date+' '+m.Time,format='%d/%m/%Y %H:%M:%S')
    kw=pd.Series(m.Global_active_power.to_numpy(float),index=t)
    assert kw.index.is_unique and (kw.index.second==0).all()
    grouped=kw.resample('h')
    wh=(grouped.sum()*1000/60).where(grouped.count()==60)
    deviations=[(wh.loc[h.index]-h.Wh).abs()]
    for lag in [1,2,3,24,48,168]:
        deviations.append((wh.shift(lag).loc[h.index]-h['lag'+str(lag)]).abs())
    errors=pd.concat(deviations,axis=1)
    assert errors.notna().all().all() and errors.max().max()<1e-8
    meta['max_saved_data_difference_Wh']=errors.max().max()
    # Freeze the forecast rule: original model, original six causal lags.
    # No invented truth or imputation where a required lag is unavailable.
    idx=pd.date_range('2010-01-01','2010-11-30 23:00',freq='h')
    grid=pd.DataFrame({'Wh':wh.reindex(idx),'hour':idx.hour,'weekday':idx.weekday,'month':idx.month},index=idx)
    for lag in [1,2,3,24,48,168]:grid['lag'+str(lag)]=wh.shift(lag).reindex(idx)
    paired=grid.dropna().copy()
    paired['Boosting']=[forecast(x) for x in paired.iloc[:,1:].to_numpy()]
    meta['max_archived_prediction_difference_Wh']=float((paired.loc[p.index,'Boosting']-p.Boosting).abs().max())
    assert meta['max_archived_prediction_difference_Wh']<1e-6
    result+=rows(paired,'all reconstructible paired hours')
    g=grid.groupby(grid.index.to_period('M')).Wh.count()
    meta['raw_complete_hours_by_month']={str(k):int(v) for k,v in g.items()}
    meta['complete_truth_months']=[str(k) for k,v in g.items() if v==k.days_in_month*24]
df=pd.DataFrame(result)
df.to_csv(out/'monthly.csv',index=False)
for scope,g in df.groupby('scope'):
    meta[scope]=dict(mean_error_pct=g.error_pct.mean(),max_error_pct=g.error_pct.max(),within_10=int((g.error_pct<=10).sum()),complete_months=int((g.coverage==1).sum()))
(out/'results.json').write_text(json.dumps(meta,indent=2)+'\n')
ax=df.pivot(index='month',columns='scope',values='error_pct').plot.bar(ylabel='Absolute charge error (%)',figsize=(9,4))
ax.axhline(10,color='black',linestyle='--')
ax.figure.savefig(out/'monthly.png',bbox_inches='tight')
print(df.to_string(index=False))
