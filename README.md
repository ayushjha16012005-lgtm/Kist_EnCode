# Kist: creator budgets paid in instalments

Built for EnCode 2027, "Spend It Right" (IIT Guwahati x Live2.ai).

A brand says what it wants and its budget. Kist picks creators, predicts views with an 80% range, pays for one post first, and holds later payments until that post reaches its stop line.

## Quick start
    pip install -r requirements.txt
    streamlit run app.py

Without `data/posts.csv` the app runs in **demo mode on synthetic data**.

Try: `We're launching a sunscreen for college students, 10 lakh`, then `why not C07`, `drop C03`, `cut the budget to ₹6,00,000`.

## Real data
1. Create a YouTube Data API v3 key in Google Cloud.
2. Put 40-60 public channel handles in `channels.txt`, one per line.
3. `YT_KEY=... python collect.py channels.txt`
4. `python model.py` runs the later-posts test.

Set `ANTHROPIC_API_KEY` for language-model goal reading and the language-model guessing baseline.

## System design
    goal sentence -> words only (LLM or keywords); budget read from the text
    posts.csv -> Influencer Intel (quantile boosting + conformal range)
              -> Trend Scout (change in on-topic title share)
              -> Campaign Auditor (like ratio, view spikes)
              -> instalment allocator -> one plan -> approve and download

| File | Job |
|---|---|
| `collect.py` | Fetches public video statistics; creators become C01, C02... |
| `model.py` | Features, model, calibration, four checks |
| `planner.py` | Trend, audit, allocation, "why not" |
| `app.py` | Web interface |

Allocation rules: at most 25% of budget per creator and 3 posts; a flagged creator gets one trial post and at most 10%. A flag is something to check, not an accusation.

## Checks
`python model.py` reports: a later-posts split, the recent-median and language-model baselines, 80% range coverage, and our picks against the most-followed creators.

    pip install -r requirements-dev.txt && pytest

## Limits
- Counts are as recorded at collection time, so earlier-post features carry some leakage.
- Prices are simulated.
- The plan test is small: one post per creator.
- Trend and audit agents are simple heuristics. There is no content-suitability classifier.
- Check YouTube API developer policies on storage and derived metrics before using collected data.
