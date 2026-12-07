"""Read-only report: reach / reactions / comments of the Page's posts of the last 45 days (7 Dec 2026). Posts nothing."""
import json, os, time, urllib.parse, urllib.request
import standings_post as sp

page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]

def get(path, **q):
    q["access_token"] = token
    try:
        with urllib.request.urlopen(f"{sp.GRAPH}/{path}?" + urllib.parse.urlencode(q), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode()[:200]}

since = int(time.time()) - 45 * 86400
url = dict(fields="id,created_time,message,shares,reactions.summary(true).limit(0),comments.summary(true).limit(0)", limit=100, since=since)
posts, res = [], get(f"{page}/posts", **url)
while res.get("data"):
    posts += res["data"]
    nxt = res.get("paging", {}).get("next")
    if not nxt or len(posts) > 700:
        break
    with urllib.request.urlopen(nxt, timeout=60) as r:
        res = json.load(r)
print("POSTS", len(posts), "err", res.get("error"))
metric = None
for m in ("post_media_view", "post_impressions_unique", "post_total_media_view_unique", "post_impressions"):
    t = get(f"{posts[0]['id']}/insights", metric=m) if posts else {}
    if t.get("data"):
        metric = m; break
    print("metric failed", m, str(t)[:150])
print("METRIC", metric)
for p in posts:
    reach = ""
    if metric:
        d = get(f"{p['id']}/insights", metric=metric).get("data", [])
        if d and d[0].get("values"):
            reach = d[0]["values"][0]["value"]
    print("ROW|%s|%s|%s|%s|%s|%s" % (p["created_time"], reach, p.get("reactions", {}).get("summary", {}).get("total_count", 0),
          p.get("comments", {}).get("summary", {}).get("total_count", 0), p.get("shares", {}).get("count", 0),
          (p.get("message") or "").replace("\n", " ")[:60]))
f = get(page, fields="fan_count,followers_count,name")
print("PAGE", f)
