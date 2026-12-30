import os,json
from pathlib import Path
from phase1_status import telemetry_status
import streamlit as st
import requests,pandas as pd
st.set_page_config(page_title='WattMind | NEXUS 13',layout='wide')
url=os.environ.get('WATTMIND_API_URL','http://127.0.0.1:8773')
def get(path):
    r=requests.get(url+path,timeout=3)
    r.raise_for_status()
    return r.json()
st.title('WattMind')
st.caption('NEXUS 13   /   UMBB    •    METER 01    /    JALON 3')
live,models=st.tabs(['Meter activity','Forecast & validation'])
@st.fragment(run_every=2)
def refresh():
    try:
        h=get('/health')
        data=get('/measurements')
        progress=get('/progress')
    except requests.RequestException:
        st.warning('Waiting for the local API on port 8773.')
        return
    st.caption(f"{h['mode']}   •   {h['records']} unique readings   •   {h['gap_reports']} gap reports   •   Refresh every 2 seconds")
    st.caption(f"Last broker device status: {h.get('device_status','Unknown')} • observed UTC: {h.get('status_observed') or 'unavailable'}")
    if not data:
        st.info('Waiting for the first measurement.')
        return
    d=data[0]
    def fmt(v,unit):return '—' if v is None else f'{v:.2f} {unit}'
    for col,(title,k,unit) in zip(st.columns(5),[('Voltage','vrms_v','V'),('Power','power_w','W'),('Current','irms_a','A'),('Temperature','temp_c','°C'),('Energy since boot','energy_wh_boot','Wh')]):
        col.metric(title,fmt(d[k],unit),border=True)
    freshness,age=telemetry_status(d)
    st.caption(f"API connected • latest database arrival: {freshness} ({age} s) • sensor quality: {d['quality']} • Edge model: {d.get('ai_version','unreported')}")
    if freshness=='Stale': st.warning('Telemetry arrival is stale. Check broker and device status.')
    a,b=st.columns([2,1])
    with a:
        st.subheader('Power · W')
        df=pd.DataFrame([x for x in reversed(data) if x['boot_id']==d['boot_id']]).sort_values('seq')
        st.line_chart(df,x='seq',y='power_w',color='#008879',height=245)
    with b:
        st.subheader('Latest arrival')
        st.write('Received UTC',d['received'])
        st.write('Sequence',d['seq'])
        st.write('Committed through',next((x['committed'] for x in progress if x['boot_id']==d['boot_id']),'—'))
        (st.error if d['alert'] else st.success)('Threshold alert' if d['alert'] else 'Threshold clear')
        st.write('EXP-002 anomaly decision', {0:'Normal',1:'Anomaly',None:'Unavailable'}[d['fog_prediction']])
        version='EXP006' if d.get('ai_version')=='EXP006' else 'EXP007'
        st.write(version+' Fog decision', {0:'Normal',1:'Anomaly',None:'Unavailable'}[d.get('fog_'+version.lower())])
        st.write('Edge decision', {0:'Normal',1:'Anomaly'}.get(d.get('edge_ai'),'Unavailable'))
        st.write('EXP-003 temporal decision', {0:'Normal',1:'Anomaly',None:'Collecting history'}[d.get('temporal_prediction')])
    st.dataframe(df[['seq','vrms_v','irms_a','power_w','temp_c','quality','alert','fog_prediction','temporal_prediction']].tail(20).iloc[::-1],hide_index=True)
    st.download_button('Download readings',df.to_csv(index=False),'meter01.csv')
with live:refresh()
with models:
    st.subheader('One-hour forecast · UCI replay')
    st.caption('Historical data from a French household. Separate from ESP32 readings.')
    examples=pd.read_csv('examples.csv')
    r=examples.iloc[st.slider('Held-out hour',1,len(examples),1)-1]
    payload={k:int(r[k]) for k in ['hour','weekday','month']}
    payload['past_wh']=[float(r['lag'+str(k)]) for k in (1,2,3,24,48,168)]
    try:
        wh=requests.post(url+'/forecast',json=payload,timeout=3).json()['wh']
        st.write(r.iloc[0])
        a,b=st.columns(2)
        a.metric('Predicted',f'{wh:.1f} Wh')
        b.metric('Observed',f'{r.Wh:.1f} Wh')
    except requests.RequestException:st.info('Waiting for API')
    st.dataframe(pd.read_csv('uci_metrics.csv'),hide_index=True)
    st.subheader('EXP007 - current frozen model')
    st.caption('Independent held-out synthetic cohort: not physical-home validation.')
    metrics=json.loads((Path(__file__).resolve().parent/'experiments/EXP007/held_out.json').read_text(encoding='utf-8'))['exported']
    st.caption(f"{metrics['n']:,} windows; exported model; distinct from the historical EXP002 cohort.")
    st.dataframe(pd.DataFrame([{'Metric':label,'Value':f'{100*metrics[key]:.2f}%'} for label,key in [('F1','f1'),('Precision','precision'),('Recall','recall'),('Overload recall','overload'),('Spike recall','spike')]]),hide_index=True)
    st.subheader('EXP002 - historical anomaly study')
    st.caption('Historical 3,000-window cohort; not directly comparable with the EXP007 held-out cohort.')
    st.dataframe(pd.read_csv('edge_metrics.csv'),hide_index=True)
    st.caption('Historical compact EXP002 overload recall: 120/192 (62.50%); spike recall: 12/20 (60%). Independent threshold alarm retained.')
st.link_button('REST API documentation',url+'/docs')
