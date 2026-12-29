from datetime import datetime, timezone

def telemetry_status(row, now=None):
    """SQLite arrival time is UTC. Replayed samples may have an older acquisition time."""
    now=now or datetime.now(timezone.utc)
    received=datetime.fromisoformat(row['received']).replace(tzinfo=timezone.utc)
    seconds=max(0,(now-received).total_seconds())
    return ('Recent' if seconds<=5 else 'Stale'),int(seconds)
