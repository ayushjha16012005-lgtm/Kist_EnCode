# Kist: creator budgets paid in instalments

A creator's first post is paid now. Later posts are held until the first one reaches its stop line (80% of predicted views).

## Run
    pip install -r requirements.txt
    YT_KEY=... python collect.py channels.txt   # 40-60 public channels, one @handle per line
    python model.py                             # later-posts test
    streamlit run app.py                        # ANTHROPIC_API_KEY optional

## Design
- Influencer Intel: gradient-boosted quantile model + conformal 80% range.
- Trend Scout: change in on-topic title share.
- Campaign Auditor: like-ratio and spike checks.
- Disagreement rule: a flagged creator gets one trial post, at most 10% of budget, whatever the trend says.

## Honest limits
- Views, likes and follower counts are as recorded at collection, not at each post's date. Prior-post views carry some leakage.
- Prices are simulated. The plan test uses one post per creator and is a small sample.
- A plan made from today's data assumes a new post titled with your topic words.

## Still to do
- Language-model guess baseline (required by the brief).
- Real trend forecasting, content-suitability classifier.
- Check YouTube API developer policies on storage and derived metrics before submitting.
