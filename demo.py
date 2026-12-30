"""Synthetic posts so the app runs before real data is collected. Never report results from this."""
import numpy as np, pandas as pd

def posts():
    r, rows = np.random.default_rng(0), []
    for c in range(30):
        base = r.integers(5000, 200000)
        for i in range(60):
            v = int(base * np.exp(r.normal(0, .6)))
            rows.append(dict(creator=f"C{c+1:02d}", published=pd.Timestamp("2025-01-01", tz="UTC") + pd.Timedelta(days=i*6 + c%5),
                title=str(r.choice(["sunscreen review", "college vlog", "phone test", "skincare for students"])),
                duration_s=300, views=v, likes=v // 30, followers_at_collection=int(base * 10)))
    return pd.DataFrame(rows)
