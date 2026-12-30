import os, re, json, requests, streamlit as st
from model import load, table, Model
from planner import candidates, allocate, why_not

st.set_page_config(page_title="Kist", layout="centered")
st.title("Kist")
st.write("Pay for one post. Release the next payment only if it earns it.")

@st.cache_resource
def setup():
    d = load()
    return d, Model().fit(table(d))

def understand(text):
    """LLM returns words only, never numbers."""
    key = os.getenv("ANTHROPIC_API_KEY")
    if key:
        try:
            r = requests.post("https://api.anthropic.com/v1/messages", timeout=30,
                headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                json={"model": "claude-haiku-5-5", "max_tokens": 300, "messages": [{"role": "user", "content":
                    'Campaign note: "' + text + '". Reply with only JSON {"topics":[],"avoid":[]}: single lowercase words likely '
                    "in relevant YouTube titles (English and Hinglish), and words to avoid only if the note implies it."}]})
            r.raise_for_status()
            raw = "".join(b.get("text", "") for b in r.json()["content"])
            j = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
            return set(j["topics"]), set(j["avoid"])
        except Exception:
            st.warning("Language model unavailable. Using keywords from your sentence.")
    avoid = set(re.findall(r"(?:avoid|no) (\w{4,})", text.lower()))
    return set(re.findall(r"\w{4,}", text.lower())) - avoid - {"have", "lakh", "launching", "with", "avoid", "budget"}, avoid

def money(text):
    m = re.search(r"(?:₹|rs\.? ?)?(\d[\d,]*(?:\.\d+)?) ?(lakh|lac)?", text.lower())
    if not m or not m[1].strip(","): return None
    v = float(m[1].replace(",", "")) * (100000 if m[2] else 1)
    return v if v >= 10000 else None

s = st.session_state
s.setdefault("topics", set()); s.setdefault("avoid", set()); s.setdefault("budget", None); s.setdefault("drop", set()); s.setdefault("note", "")
d, model = setup()
if not os.path.exists("data/posts.csv"):
    st.error("Demo mode: every creator and number here is synthetic. Run collect.py for real data.")
msg = st.chat_input("We're launching a sunscreen for college students, ₹10 lakh")
if msg:
    s.note = ""
    name = re.search(r"\bc(\d+)\b", msg.lower())
    name = f"C{int(name[1]):02d}" if name else None
    if money(msg): s.budget = money(msg)
    if name and "why not" in msg.lower(): s.ask = name
    elif name and re.search(r"drop|remove|without", msg.lower()): s.drop.add(name)
    elif not money(msg) or not s.topics or len(msg.split()) > 8:
        t, a = understand(msg); s.topics |= t; s.avoid |= a

if not s.topics:
    st.info("Tell me what you're launching, who it's for and your budget."); st.stop()
if not s.budget:
    st.info("What is the budget? It changes who I can back."); st.stop()

c = candidates(d, model, s.topics, s.avoid)
c = c[~c.creator.isin(s.drop)]
plan = allocate(c, s.budget)
ask = s.pop("ask", None)
if ask: st.info(why_not(ask, c, plan, s.budget))
if plan.empty:
    st.error("No creator fits this budget and these limits. Raise the budget or loosen what to avoid."); st.stop()

now, held = plan.pay_now.sum(), plan.held.sum()
st.subheader(f"Commit ₹{now:,.0f} now, hold ₹{held:,.0f}")
st.caption(f"Budget ₹{s.budget:,.0f}. Prices are simulated. Topics read: {', '.join(sorted(s.topics))}.")
for r in plan.itertuples():
    with st.container(border=True):
        st.markdown(f"**{r.creator}**: {r.posts} post(s) at ₹{r.price:,} each")
        st.write(f"Expect {r.mid:,.0f} views per post (80% range {r.lo:,.0f} to {r.hi:,.0f}). "
                 f"{r.fit:.0%} of recent titles match your topics. Based on {r.history} posts.")
        if r.posts > 1: st.write(f"Release the next payment only if post 1 reaches {r.mid * .8:,.0f} views.")
        if r.flag: st.warning(f"Trial only, please check: {r.notes}.")
out = c[~c.creator.isin(plan.creator)].nlargest(3, "mid")
st.write("Given up: " + (", ".join(f"{x.creator} ({x.mid:,.0f} views, ₹{x.price:,})" for x in out.itertuples()) or "no one"))
st.write(f"What would prove this wrong: first posts landing below their stop line. Topic trend (last 28 days): {c.trend.iloc[0]:+.0%}.")
if st.button("Approve plan"):
    st.success("Plan approved. Download it and check each first post against its stop line.")
    st.download_button("Download plan", plan.to_csv(index=False), "plan.csv")
