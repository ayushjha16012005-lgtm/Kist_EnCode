"""Trend Scout + Campaign Auditor + instalment (kist) allocator."""
import re, zlib, numpy as np, pandas as pd
from model import row, words

def price(creator, base):  # SIMULATED rate card: Rs 0.25-0.60 per typical view, fixed per creator
    rate = .25 + .35 * (zlib.crc32(creator.encode()) % 1000) / 1000
    return int(max(5000, round(base * rate, -2)))

def trend(d, topics):
    """Change in share of on-topic posts: last 28 days vs the 84 before."""
    now = d.published.max()
    hit = d.title.map(lambda t: bool(words(t) & topics))
    new = d.published > now - pd.Timedelta(days=28)
    old = ~new & (d.published > now - pd.Timedelta(days=112))
    a, b = hit[new].mean(), hit[old].mean()
    return float(np.clip((a - b) / b, -1, 1)) if b > 0 and not np.isnan(a) else 0.0

def audit(g):
    """Reasons to check a creator. Not an accusation."""
    r, notes = g.tail(30), []
    like = r.likes / r.views.clip(lower=1)
    if like.median() < .005 or like.median() > .2: notes.append("unusual like-to-view ratio")
    if r.views.max() > 25 * max(r.views.median(), 1): notes.append("one post far above the rest")
    return notes

def candidates(d, model, topics, avoid):
    t, out = trend(d, topics), []
    for c, g in d.groupby("creator"):
        if len(g) < 8 or any(words(x) & avoid for x in g.tail(20).title): continue
        fit = np.mean([bool(words(x) & topics) for x in g.tail(40).title])
        x = row(g, " ".join(sorted(topics)), d.published.max(), g.duration_s.tail(10).median())
        lo, mid, hi = (float(x["base"] * np.exp(v[0])) for v in model.predict(pd.DataFrame([x])))
        notes = audit(g)
        out.append(dict(creator=c, lo=lo, mid=mid, hi=hi, fit=fit, trend=t, price=price(c, x["base"]),
                        history=len(g), flag=bool(notes), notes=", ".join(notes),
                        score=mid * (.3 + fit) * (1 + .2 * t * fit)))
    return pd.DataFrame(out)

def allocate(c, budget, max_posts=3):
    """Greedy value per rupee. Flagged creators get one small trial post only."""
    n, left = {}, budget
    while True:
        best, val = None, 0
        for r in c.itertuples():
            k = n.get(r.creator, 0)
            cap = .10 if r.flag else .25
            if k >= (1 if r.flag else max_posts) or r.price > left or (k + 1) * r.price > cap * budget: continue
            v = r.score * .8 ** k / r.price
            if v > val: best, val = r, v
        if best is None: break
        n[best.creator] = n.get(best.creator, 0) + 1
        left -= best.price
    p = c[c.creator.isin(n)].copy()
    p["posts"] = p.creator.map(n)
    p["pay_now"] = p.price
    p["held"] = p.price * (p.posts - 1)
    return p.sort_values("score", ascending=False)

def why_not(name, c, plan, budget):
    if name not in set(c.creator): return f"{name} was removed: unknown, under 8 posts, or matched something you asked me to avoid."
    r = c.set_index("creator").loc[name]
    if name in set(plan.creator): return f"{name} is already in the plan."
    if r.price > (.10 if r.flag else .25) * budget: return f"{name} costs Rs {r.price:,} (simulated), above the per-creator cap."
    return (f"{name} gives {r.score / r.price:.2f} weighted views per rupee; topic fit {r.fit:.0%}. "
            f"Creators ahead of them used the budget." + (f" Check first: {r.notes}." if r.flag else ""))
