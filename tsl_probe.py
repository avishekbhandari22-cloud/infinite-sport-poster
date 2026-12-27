import json, re, urllib.request
def g(u, h=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36", **(h or {})}), timeout=30) as r: return r.status, r.read()
    except Exception as e: return getattr(e, "code", type(e).__name__), b""
st, b = g("https://sports.core.api.espn.com/v2/sports/soccer/leagues?limit=1000"); print("espn leagues", st, len(b)); print(sorted(set(re.findall(r"leagues/(tur\.[\w.]+)", b.decode("utf8", "ignore")))))
for c in ("tur.2", "tur.1.lig"):
    for u in (f"https://site.api.espn.com/apis/v2/sports/soccer/{c}/standings", f"https://site.api.espn.com/apis/site/v2/sports/soccer/{c}/scoreboard?dates=20261219-20261221"):
        st, b = g(u); print(u, st, len(b), b[:200])
st, b = g("https://www.thesportsdb.com/api/v1/json/123/search_all_leagues.php?c=Turkey&s=Soccer"); print("tsdb", st)
try:
    for l in json.loads(b)["countries"]: print(l["idLeague"], l["strLeague"], l.get("strCurrentSeason"))
except Exception as e: print(e, b[:300])
for i in ("4676",):
    for p in (f"lookupleague.php?id={i}", f"lookuptable.php?l={i}&s=2026-2027", f"eventsround.php?id={i}&r=19&s=2026-2027", f"eventsround.php?id={i}&r=20&s=2026-2027", f"eventsnextleague.php?id={i}"):
        st, b = g("https://www.thesportsdb.com/api/v1/json/123/" + p); print(p, st, len(b), b[:500])
for pid in (142, 976, 198):
    st, b = g(f"https://www.tff.org/default.aspx?pageID={pid}"); 
    t = b.decode("utf8", "ignore") if b"utf-8" in b[:3000].lower() else b.decode("cp1254", "ignore")
    x = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S)); print("tff", pid, st, len(b), (re.search(r"<title>(.*?)</title>", t, re.S) or [0, ""])[1].strip()[:80])
    k = x.find("Bursa"); print(x[max(0, k - 700):k + 1500] if k > 0 else x[:300])
