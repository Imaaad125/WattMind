"""Create a short interpretation and promote the measured R2 scope into the matrix."""
import csv,json
from pathlib import Path
import pandas as pd
here=Path(__file__).resolve().parent;root=here.parents[2]
s=pd.read_csv(here/'summary.csv').set_index('site')
r=pd.read_csv(here/'matched.csv')
e=pd.read_csv(here/'events.csv')
sizes=json.loads((here/'message_bytes.json').read_text())
lines=['# Placement results','',f'{s.n.iloc[0]} paired one-second windows in two held-out synthetic sessions. Latencies span the first sampled ADC value to a decision available at the metering application; identical QEMU clock for all [I].','',
'| Placement | Mean ms | Sample SD | P95 | Maximum | Decisions over 2 s | Missed positive windows | Precision | Recall | F1 |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for site,g in s.iterrows():
    lines.append(f'| {site} | {g.mean_ms:.3f} | {g.sample_sd_ms:.3f} | {g.p95_ms:.3f} | {g.max_ms:.3f} | {int(g.all_decisions_over_2s)} | {int(g.fn)} | {g.precision:.2%} | {g.recall:.2%} | {g.f1:.2%} |')
lines+=['','## Interpretation','']
for site,g in r.groupby('site'):
    event=e[e.site==site]
    lines.append(f'- {site}: acquisition averaged {g.acquisition_ms.mean():.3f} ms, leaving {g.post_acquisition_ms.mean():.3f} ms from acquisition completion to decision availability. Onsets detected in the first window: {(event.first_detected_id==event.start_id).sum()}/{len(event)}; wholly missed episodes: {event.first_detected_id.isna().sum()}. Correct first recovery decisions: {s.loc[site,"recovery_correct"]:.0f}/4.')
lines+=['',f'The same frozen classifier yielded {json.loads((here/"summary.json").read_text())["agreement"]}/{len(r)//3} three-way agreements. The two spike windows and single household limit statistical generalization. The wider independent validation remains the 43,040-window EXP007 quality evaluation.',
'', 'S3 can decide locally before the uplink, database commit and network return. S2 and S1 both depend on that path. With a co-located Cloud and Fog, their ordering is sensitive to worker scheduling and shared transport. These results support keeping immediate alarms and compact detection at the Edge, Fog for local analysis/persistence and Cloud for deferred work. They do not establish a WAN speedup, energy advantage or hardware ranking.',
'',f'Reconstructed application bytes [E]: {sizes["shared_mqtt_telemetry"]:,} shared telemetry, {sizes["s1_http_request"]:,} S1 HTTP request bodies, {sizes["s1_mqtt_reply"]:,} S1 and {sizes["s2_mqtt_reply"]:,} S2 MQTT return bodies. Historical Wokwi frame rates and energy/cost assumptions are in resources.csv.',
'','R2 remains PARTIAL. Compare the controlled values here with the broader frozen evaluation, which included missed events, and the separate targeted local alarm timing in exp007/timed.json. Live distributed RTT, real Wi-Fi/TLS, remote Cloud and actual acquisition noise remain unmeasured by this test.']
(here/'RESULTS.md').write_text('\n'.join(lines)+'\n')
p=root/'preflight/requirements.csv';rows=list(csv.reader(p.open()))
for row in rows:
    if row[0]=='R2':
        row[1:] = ['PARTIAL',f'{len(r)//3} matched QEMU S1/S2/S3 acquisition-to-return trials per placement; over 2 s: '+', '.join(f'{site}={int(g.all_decisions_over_2s)}' for site,g in s.iterrows())+'; live distributed verification and broader critical-event coverage open',str(here.relative_to(root)/'summary.json')+' and exp007/timed.json']
with p.open('w') as f:csv.writer(f,lineterminator='\n').writerows(rows)
