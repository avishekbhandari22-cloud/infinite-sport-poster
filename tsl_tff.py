"""Turkish 1. Lig (second division) data for tsl.py. ESPN has no 1. Lig, so the table, results and kick-off times come from the
Turkish Football Federation's own page (tff.org, pageID=142); club crests from TheSportsDB. Same shapes as the ESPN data."""
import datetime as dt, html, json, re, time, unicodedata, urllib.request
from zoneinfo import ZoneInfo
TR = ZoneInfo("Europe/Istanbul"); URL = "https://www.tff.org/default.aspx?pageID=142"; UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}
# word in the official (sponsor) name -> name on the pictures
NAMES = [("BURSASPOR", "Bursaspor"), ("KAYSERISPOR", "Kayserispor"), ("IGDIR", "Iğdır"), ("BATMAN", "Batman Petrolspor"), ("EROKSPOR", "Esenler Erokspor"), ("BODRUM", "Bodrum"), ("KECIORENGUCU", "Keçiörengücü"),
         ("ANTALYASPOR", "Antalyaspor"), ("MARDIN", "Mardin 1969"), ("KARAGUMRUK", "Karagümrük"), ("UMRANIYESPOR", "Ümraniyespor"), ("MUGLASPOR", "Muğlaspor"), ("MANISA", "Manisa"), ("SARIYER", "Sarıyer"),
         ("BANDIRMA", "Bandırmaspor"), ("PENDIKSPOR", "Pendikspor"), ("VANSPOR", "Vanspor"), ("ISTANBULSPOR", "İstanbulspor"), ("SIVASSPOR", "Sivasspor"), ("BOLUSPOR", "Boluspor")]
_C = {}


def get(u, ttl=200):
    if u in _C and time.time() - _C[u][0] < ttl: return _C[u][1]
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r: b = r.read()
            break
        except Exception:
            if i == 2: raise
            time.sleep(6)
    _C[u] = (time.time(), b); return b


def norm(t):
    t = html.unescape(t).translate(str.maketrans("ÝýÞþÐðıİ", "IiSsGgiI")); return re.sub(r"[^A-Z0-9]", "", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().upper())
def name(t): return next((v for k, v in NAMES if k in norm(t)), html.unescape(t).strip().title())


def page(week=None):
    b = get(URL + (f"&hafta={week}" if week else ""))
    try: t = b.decode("utf-8")
    except UnicodeDecodeError: t = b.decode("cp1254", "replace")
    m = re.search(r"(\d+)\.Hafta", t); wk = int(m[1]) if m else None; ms = []
    for x in re.findall(r'<tr class="haftaninMaclariTr">(.*?)</tr>', t, re.S):
        s = lambda k: (re.search(rf'_{k}">\s*([^<]*?)\s*</span>', x) or [0, ""])[1]
        ids = re.findall(r"kulupID=(\d+)", x); mid = re.search(r"macId=(\d+)", x); d = re.match(r"(\d\d)\.(\d\d)\.(\d{4})", s("lblTarih"))
        if len(ids) < 2 or not d: continue
        h = re.match(r"(\d\d):(\d\d)", s("lblSaat")); ko = dt.datetime(int(d[3]), int(d[2]), int(d[1]), int(h[1]) if h else 12, int(h[2]) if h else 0, tzinfo=TR).astimezone(dt.timezone.utc)
        a, b2 = s("Label5"), s("Label6"); done = a.isdigit() and b2.isdigit()
        ms.append(dict(id=mid[1] if mid else ids[0] + ids[1], t=ko, tbd=not h or h[0] == "00:00", hid=ids[0], aid=ids[1], h=name(s("Label4")), a=name(s("Label1")), hs=a if done else None, as_=b2 if done else None, week=wk))
    rows = []
    for x in re.findall(r'<a id="[^"]*lnkTakim"(.*?)</tr>', t, re.S):
        k = re.search(r"kulupID=(\d+)[^>]*>\s*(\d+)\.\s*([^<]+)</a>", x); v = [int(n) for n in re.findall(r'<span id="[^"]*">\s*(-?\d+)\s*</span>', x)]
        if not k or len(v) != 8: continue
        o, g, br, m_, f, y, av, p = v; n = name(k[3])
        rows.append(dict(tid=k[1], team=n, full=n, logo=None, mp=o, w=g, d=br, l=m_, gf=f, ga=y, gd=av, pts=p, rank=int(k[2]), pos=int(k[2])))
    return wk, ms, rows


def crests():
    out = {}
    for r in (1, 2):
        try:
            for e in json.loads(get(f"https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=4676&r={r}&s={season()}", 86400))["events"] or []:
                for q in ("Home", "Away"):
                    if e.get(f"str{q}TeamBadge"): out.setdefault(name(e[f"str{q}Team"]), e[f"str{q}TeamBadge"])
        except Exception as e: print("1. Lig crests:", type(e).__name__)
        if len(out) >= 20: break
    return out
def season(): n = dt.date.today(); y = n.year if n.month >= 7 else n.year - 1; return f"{y}-{y + 1}"


def table():
    _, _, rows = page()
    rows.sort(key=lambda r: r["pos"]); c = crests()
    # a table that does not add up is never posted
    if len(rows) < 16 or [r["pos"] for r in rows] != list(range(1, len(rows) + 1)) or sum(r["gf"] for r in rows) != sum(r["ga"] for r in rows) or any(r["mp"] != r["w"] + r["d"] + r["l"] for r in rows): raise ValueError("1. Lig table on tff.org does not add up")
    for r in rows: r["logo"] = c.get(r["team"])
    return rows


def weeks():
    wk, ms, _ = page(); out = list(ms)
    for w in (wk - 1, wk + 1) if wk else ():
        if 1 <= w <= 60:
            try: out += page(w)[1]
            except Exception as e: print("1. Lig week", w, type(e).__name__)
    return out


def events(now):
    """ESPN-like events of the last and next days."""
    c = crests(); mp = {r["tid"]: r["mp"] for r in page()[2]}; out = []
    for m in weeks():
        if not dt.timedelta(days=-4) < m["t"] - now < dt.timedelta(days=3): continue
        # finished = the federation shows the score, two hours have passed and its table already counts the game
        over = m["hs"] is not None and now - m["t"] > dt.timedelta(minutes=110)
        lag = over and now - m["t"] < dt.timedelta(hours=5) and max(mp.get(m["hid"], 0), mp.get(m["aid"], 0)) < m["week"]
        st = "post" if over and not lag else "in" if m["hs"] is not None or dt.timedelta(0) <= now - m["t"] < dt.timedelta(minutes=170) else "pre"
        tm = lambda q, s_: {"homeAway": "home" if q == "h" else "away", "score": s_ or "0", "team": {"id": m[q + "id"], "displayName": m[q], "shortDisplayName": m[q], "logo": c.get(m[q]), "color": None}}
        out.append({"id": m["id"], "date": m["t"].strftime("%Y-%m-%dT%H:%MZ"), "competitions": [{"status": {"type": {"state": st, "completed": st == "post"}}, "competitors": [tm("h", m["hs"]), tm("a", m["as_"])]}]})
    return out


def fixtures(now, days=8):
    """The next round that has not started yet: (games, week)."""
    c = crests(); by = {}
    for m in weeks(): by.setdefault(m["week"], []).append(m)
    for w in sorted(by):
        ms = sorted(by[w], key=lambda m: m["t"]); left = [m for m in ms if m["hs"] is None and m["t"] > now]
        if len(left) >= 6 and left[0]["t"] - now < dt.timedelta(days=days) and left[0]["t"] == ms[0]["t"]: return [dict(t=m["t"], h=m["h"], a=m["a"], hl=c.get(m["h"]), al=c.get(m["a"]), score=None, tbd=m["tbd"]) for m in left], w
    return [], None
