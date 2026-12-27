import json, os, re, urllib.request, urllib.parse
UA={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r: return r.status, r.read()
    except Exception as e: return getattr(e, "code", type(e).__name__), b""
os.makedirs("/tmp/p", exist_ok=True)
for n, u in {"tff142.html": "https://www.tff.org/default.aspx?pageID=142", "tff142_h19.html": "https://www.tff.org/default.aspx?pageID=142&hafta=19", "tff142_h20.html": "https://www.tff.org/default.aspx?pageID=142&hafta=20",
  "r19.json": "https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=4676&r=19&s=2026-2027", "r20.json": "https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=4676&r=20&s=2026-2027",
  "table.json": "https://www.thesportsdb.com/api/v1/json/123/lookuptable.php?l=4676&s=2026-2027", "teams.json": "https://www.thesportsdb.com/api/v1/json/123/search_all_teams.php?l=" + urllib.parse.quote("Turkish 1 Lig"),
  "teams2.json": "https://www.thesportsdb.com/api/v1/json/123/lookup_all_teams.php?id=4676", "day.json": "https://www.thesportsdb.com/api/v1/json/123/eventsday.php?d=2026-12-19&l=4676", "one.json": "https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t=Pendikspor"}.items():
    st, b = g(u); print(n, st, len(b)); open("/tmp/p/" + n, "wb").write(b)
