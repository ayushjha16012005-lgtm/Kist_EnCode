"""YouTube Data API -> data/posts.csv. Usage: YT_KEY=... python collect.py channels.txt (one @handle per line)"""
import os, re, sys, requests, pandas as pd

def get(path, **p):
    r = requests.get(f"https://www.googleapis.com/youtube/v3/{path}", params={**p, "key": os.environ["YT_KEY"]}, timeout=30)
    r.raise_for_status()
    return r.json()

rows = []
for i, h in enumerate(l.strip() for l in open(sys.argv[1]) if l.strip()):
    found = get("channels", part="contentDetails,statistics", forHandle=h).get("items")
    if not found:
        print(f"line {i+1}: channel not found, skipped"); continue
    ch = found[0]
    pl, tok, ids = ch["contentDetails"]["relatedPlaylists"]["uploads"], "", []
    while len(ids) < 150 and tok is not None:
        j = get("playlistItems", part="contentDetails", playlistId=pl, maxResults=50, pageToken=tok)
        ids += [x["contentDetails"]["videoId"] for x in j["items"]]
        tok = j.get("nextPageToken")
    for k in range(0, len(ids), 50):
        for v in get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[k:k+50]))["items"]:
            d = re.findall(r"(\d+)([HMS])", v["contentDetails"].get("duration", ""))
            s = v["statistics"]
            rows.append(dict(creator=f"C{i+1:02d}", published=v["snippet"]["publishedAt"], title=v["snippet"]["title"],
                duration_s=sum(int(n) * {"H": 3600, "M": 60, "S": 1}[u] for n, u in d),
                views=int(s.get("viewCount", 0)), likes=int(s.get("likeCount", 0)),
                followers_at_collection=int(ch["statistics"].get("subscriberCount", 0))))
os.makedirs("data", exist_ok=True)
pd.DataFrame(rows).to_csv("data/posts.csv", index=False)
print(len(rows), "posts saved. Creator names are not stored.")
