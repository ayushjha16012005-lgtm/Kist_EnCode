
<div align="center">

# 🪙 KIST (किस्त)
### *Pay for one post. Let it earn the next.*
**Spend It Right: an AI co-pilot for creator campaigns**

EnCode 2027, IIT Guwahati, in association with Live2.ai

[![Repository](https://img.shields.io/badge/GitHub-Kist__EnCode-2E1B10?style=flat&logo=github)](https://github.com/ayushjha16012005-lgtm/Kist_EnCode)

</div>

---

A brand types its goal and budget in one sentence. Kist picks creators, predicts views with an 80% range and pays in instalments: the first post now, the next only if the first reaches its stop line.

> **Project status:** working prototype, tested on synthetic data only. No real-data accuracy is claimed yet.

---

## 🏛️ System Architecture

```mermaid
graph TD
    Manager["🧑‍💼 Manager: goal + budget"] --> App["📱 Streamlit app (app.py)"]
    App --> Words["🗣️ Goal reader (language model or keywords)"]
    Data["📊 data/posts.csv"] --> Intel["📈 Influencer Intel (quantile model + 80% range)"]
    Data --> Trend["🔭 Trend Scout (topic momentum)"]
    Data --> Audit["🛡️ Campaign Auditor (unusual patterns)"]
    Words --> Plan["🪙 Instalment allocator (planner.py)"]
    Intel --> Plan
    Trend --> Plan
    Audit --> Plan
    Plan --> Approve["✅ Question, change, approve, download"]
```

---

## ⚡ 5-Minute Setup

Needs Python 3.10 or newer.

```bash
git clone https://github.com/ayushjha16012005-lgtm/Kist_EnCode.git
cd Kist_EnCode
pip install -r requirements.txt
streamlit run app.py
```

Without `data/posts.csv`, the app starts in **demo mode** with synthetic creators and says so on screen.

### Use real YouTube data
1. Create a **YouTube Data API v3** key in Google Cloud.
2. Add 40–60 public channel handles to `channels.txt`, one per line.
3. Collect and test:
```bash
export YT_KEY=your_key
python collect.py channels.txt
python model.py
```

### Optional language model
```bash
export ANTHROPIC_API_KEY=your_key
```
It reads the goal sentence and runs the guessing baseline. Without it, the app uses keywords.

---

## 💬 Try It

| You type | Kist does |
|---|---|
| `We're launching a sunscreen for college students, 10 lakh` | Builds the first plan |
| `why not C07` | Explains why that creator was left out |
| `drop C03` | Rebuilds the plan without them |
| `cut the budget to ₹6,00,000` | Re-allocates the money |

---

## 🤝 How the Agents Settle Disagreements

| Situation | Decision |
|---|---|
| Clean numbers | Up to 3 posts, at most 25% of the budget |
| Later posts | Held until post 1 reaches 80% of predicted views |
| Unusual like ratio or one extreme spike | One trial post, at most 10% of the budget |
| Rising topic but flagged numbers | The flag wins |

A flag is something to check, **not an accusation**. The stop line is shown in the plan; Kist does not yet move money or track the live post.

---

## 🔬 Model and Tests

- Gradient-boosted quantile models predict views relative to the creator's recent median.
- A conformal correction calibrates the 80% range.
- Features come from earlier posts and the planned post's details.

`python model.py` reports four checks:

1. Train on older posts, test on later ones.
2. Compare with the creator's recent median and a language-model guess.
3. Measure how many real results fall inside the 80% range.
4. Compare Kist's picks with the most-followed creators on the same budget.

---

## 📜 Available Commands

| Command | Description |
|---|---|
| `streamlit run app.py` | Start the web app |
| `python collect.py channels.txt` | Collect public video statistics |
| `python model.py` | Run the evaluation |
| `pip install -r requirements-dev.txt && pytest` | Check budget and spending caps |

---

## 📁 Repository Structure

```
Kist_EnCode/
├── index.html             # Static demo for Vercel
├── docs/                  # Deck, demo script, submission notes
├── app.py                 # Web interface and goal reading
├── model.py               # Features, prediction, calibration, evaluation
├── planner.py             # Trend, audit, allocation, "why not"
├── collect.py             # YouTube data collector
├── demo.py                # Synthetic data for demo mode
├── test_kist.py           # Budget and cap test
├── requirements.txt
└── requirements-dev.txt
```

---

## 🔐 Privacy Commitments

1. **Hidden names:** creators are saved as C01, C02 and so on. Titles are stored and may still identify a channel.
2. **No contact:** Kist uses public statistics and never messages creators.
3. **Kept out of Git:** `data/`, `channels.txt` and `.env` are ignored.

---

## ⚠️ Honest Limits

- Creator prices are **simulated**.
- Views and followers are as recorded at collection, so earlier-post features carry some leakage.
- The plan test is small: one post per creator.
- Trend and audit agents are simple rules, with no content-suitability classifier.
- Check YouTube API developer policies on storage and derived metrics before using collected data.

---

<div align="center">

*Spend it right, one kist at a time.* 🇮🇳

Built by **Ayush Jha**

</div>

## 🚀 Deploy on Vercel

Import this repository at vercel.com/new, choose the **Other** framework preset, leave the build command empty and deploy. `.vercelignore` publishes only `index.html`.
