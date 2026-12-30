"""Independent simulated household streams; labels assigned from injected events."""
import numpy as np
import pandas as pd

def stable(seed, first, homes):
    rng=np.random.default_rng(seed)
    parts=[]
    for home in range(first,first+homes):
        voltage=rng.uniform(217,241)
        ambient=rng.uniform(19,33)
        for session in range(8):
            n=120
            baseline=rng.uniform(90,950)
            load=np.full(n,baseline)
            event=np.full(n,'normal',dtype='<U12')
            # Benign appliance switching; random alignment and duration.
            load[6:16]+=rng.uniform(80,550)
            start=int(rng.integers(22,44))
            duration=int(rng.integers(20,58))
            peak=rng.uniform(1800,4400)
            if session%4==0: start=0  # overload already present at boot
            if session%4==1:
                ramp=int(rng.integers(2,12))
                load[start-ramp:start]=np.linspace(baseline,peak,ramp,endpoint=False)
                event[start-ramp:start]=np.where(load[start-ramp:start]>=1800,'overload','normal')
            load[start:start+duration]=peak
            event[start:start+duration]='overload'
            spike=int(rng.integers(102,115))
            width=int(rng.integers(1,4))
            load[spike:spike+width]+=rng.uniform(1100,3100)
            event[spike:spike+width]='spike'
            noise=rng.choice([0.,0.,1.,8.,25.])
            v=np.rint(np.clip(voltage+rng.normal(0,noise*.015,n),0,260)*4095/260)*260/4095
            i=np.rint(np.clip((load+rng.normal(0,noise,n))/(.9*v),0,20)*4095/20)*20/4095
            parts.append(pd.DataFrame(dict(home=home,session=session,vrms_v=v,irms_a=i,power_w=.9*v*i,temp_c=np.round(ambient+rng.normal(0,noise*.003,n),1),event=event,anomaly=(event!='normal').astype(int),scenario='stable')))
    return pd.concat(parts,ignore_index=True)
