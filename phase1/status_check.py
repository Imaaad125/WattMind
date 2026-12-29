"""Exercise dashboard age and published model with deterministic UTC boundaries."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'jalon3'))
from phase1_status import telemetry_status
r={'received':'2026-12-29 00:00:00'}
epoch=datetime(2026,12,29,tzinfo=timezone.utc)
for age,state in [(0,'Recent'),(5,'Recent'),(6,'Stale'),(180,'Stale')]:
    assert telemetry_status(r,epoch+timedelta(seconds=age))==(state,age)
print('PASS four UTC arrival-freshness boundary checks; broker state is separately timestamped.')
