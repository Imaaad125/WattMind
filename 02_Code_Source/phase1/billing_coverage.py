"""Audit observed hourly coverage before interpreting monthly energy-charge errors."""
from calendar import monthrange
from datetime import datetime
import csv,collections
from pathlib import Path
base=Path(__file__).resolve().parents[1]
months=collections.defaultdict(dict)
with (base/'jalon3/models/EXP002/uci_predictions.csv').open() as f:
    for r in csv.DictReader(f):
        ts=datetime.fromisoformat(r[''])
        assert ts.minute==ts.second==0 and ts not in months[ts.year,ts.month]
        months[ts.year,ts.month][ts]=(float(r['Wh']),float(r['Boosting']))
with (base/'phase1/billing_coverage.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['month','observed_hours','calendar_hours','complete_hour_grid','actual_kWh','predicted_kWh'])
    for (y,m),data in sorted(months.items()):
        hours=24*monthrange(y,m)[1]
        w.writerow([f'{y}-{m:02d}',len(data),hours,len(data)==hours,*[round(sum(vals)/1000,6) for vals in zip(*data.values())]])
