"""Predict a post's views relative to the creator's recent median, with a calibrated 80% range."""
import os, re, json, requests, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as GB

F = ["prior_med", "prior_spread", "gap_days", "duration_s", "hour", "dow", "title_len", "similar_lift", "n_prior"]
words = lambda t: {w for w in re.findall(r"\w{4,}", str(t).lower())}

def row(past, title, when, duration):
    """Features from earlier posts only."""
    last = past.tail(10)
    med = max(last.views.median(), 1)
    sim = past[[bool(words(title) & words(t)) for t in past.title]]
    return dict(base=med, prior_med=np.log1p(med), prior_spread=np.log1p(last.views).std(),
        gap_days=(when - past.published.iloc[-1]).days, duration_s=duration, hour=when.hour, dow=when.dayofweek,
        title_len=len(title), similar_lift=np.log((sim.views.median() + 1) / med) if len(sim) else 0, n_prior=len(past))

def load(path="data/posts.csv", today=None):
    if not os.path.exists(path):
        from demo import posts
        d = posts()
    else:
        d = pd.read_csv(path, parse_dates=["published"])
    d = d.sort_values("published")
    # views are cumulative, so drop posts too young to have settled
    return d[d.published <= (pd.Timestamp(today, tz=d.published.dt.tz) if today else d.published.max() - pd.Timedelta(days=30))]

def table(d):
    out = []
    for c, g in d.groupby("creator"):
        for i in range(8, len(g)):
            p = g.iloc[i]
            x = row(g.iloc[:i], p.title, p.published, p.duration_s)
            out.append({**x, "creator": c, "published": p.published, "title": p.title, "views": p.views,
                        "y": np.log((p.views + 1) / x["base"])})
    return pd.DataFrame(out).sort_values("published")

class Model:
    def fit(self, t):
        cut = int(len(t) * .8)
        tr, cal = t.iloc[:cut], t.iloc[cut:]
        self.m = [GB(loss="quantile", quantile=q, max_depth=3, learning_rate=.03, max_iter=200,
                     min_samples_leaf=30, random_state=0).fit(tr[F], tr.y) for q in (.1, .5, .9)]
        lo, _, hi = self.raw(cal)
        miss = np.maximum(lo - cal.y, cal.y - hi)  # conformal correction
        self.pad = np.quantile(miss, min(1, .8 * (1 + 1 / len(cal))))
        return self
    def raw(self, x):
        return np.sort(np.array([m.predict(x[F]) for m in self.m]), axis=0)
    def predict(self, x):
        lo, mid, hi = self.raw(x)
        return np.minimum(lo - self.pad, mid), mid, np.maximum(hi + self.pad, mid)

def evaluate(d, budget=1_000_000):
    from planner import price, allocate
    t = table(d)
    split = t.published.iloc[int(len(t) * .75)]
    train, test = t[t.published < split], t[t.published >= split].copy()
    lo, mid, hi = Model().fit(train).predict(test)
    test["pred"] = test.base * np.exp(mid)
    mae = lambda p: float(np.mean(np.abs(np.log1p(p) - np.log1p(test.views))))
    res = dict(test_posts=len(test), split=str(split.date()), model_log_mae=mae(test.pred),
               recent_median_log_mae=mae(test.base), coverage_80=float(((test.y >= lo) & (test.y <= hi)).mean()))
    # plan test: choose using each creator's FIRST later post only
    first = test.assign(lo=test.base * np.exp(lo), mid=test.pred).groupby("creator").head(1).copy()
    first["price"] = [price(c, b) for c, b in zip(first.creator, first.base)]
    ours = allocate(first.assign(score=first.mid, flag=False), budget, max_posts=1)
    followers = d.groupby("creator").followers_at_collection.last()
    left, famous = budget, 0
    for _, r in first.assign(f=first.creator.map(followers)).sort_values("f", ascending=False).iterrows():
        if r.price <= min(left, .25 * budget):
            left, famous = left - r.price, famous + r.views
    res.update(plan_real_views=int(first[first.creator.isin(ours.creator)].views.sum()),
               most_followed_real_views=int(famous), prices="SIMULATED")
    if os.getenv("ANTHROPIC_API_KEY"):
        s = test.sample(min(100, len(test)), random_state=0)
        g = np.array([llm_guess(r) for r in s.itertuples()])
        err = lambda p: float(np.nanmean(np.abs(np.log1p(p) - np.log1p(s.views.values))[~np.isnan(g)]))
        res.update(llm_sample=int((~np.isnan(g)).sum()), llm_log_mae=err(g),
                   model_log_mae_same_sample=err(s.pred.values), recent_log_mae_same_sample=err(s.base.values))
    return res

def llm_guess(r):
    """Baseline: a language model sees the same information as our model."""
    info = {k: round(float(getattr(r, k)), 3) for k in F} | {"title": r.title, "recent_median_views": int(r.base)}
    try:
        x = requests.post("https://api.anthropic.com/v1/messages", timeout=30,
            headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
            json={"model": "claude-haiku-5-5", "max_tokens": 200, "messages": [{"role": "user", "content":
                f"Guess the views this YouTube video will get. Reply with one integer only. {json.dumps(info)}"}]})
        x.raise_for_status()
        return float(re.sub(r"\D", "", "".join(b.get("text", "") for b in x.json()["content"])))
    except Exception:
        return np.nan

if __name__ == "__main__":
    if not os.path.exists("data/posts.csv"):
        print("DEMO DATA: these numbers are synthetic and must not be reported.")
    print(json.dumps(evaluate(load()), indent=2))
