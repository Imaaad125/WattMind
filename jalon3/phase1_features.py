"""Causal single-meter features. Callers split sessions at boot, gaps and invalid windows."""
from collections import deque

FIELDS = ('vrms_v','irms_a','power_w','temp_c')
HISTORY = 32

def vector(window):
    current = window[-1]
    values = list(current)
    for column in (2, 3, 0):
        previous = [r[column] for r in window[:-1]]
        for width in (1, 4, 16, HISTORY):
            past = previous[-width:] or [current[column]]
            values.extend((current[column]-min(past), current[column]-max(past),
                           current[column]-sum(past)/len(past)))
    return values

def ordered_features(rows):
    history = deque(maxlen=HISTORY+1)
    for row in rows:
        history.append(row)
        yield vector(list(history))
