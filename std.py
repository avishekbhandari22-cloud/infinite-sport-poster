"""La Liga Standings - Spain, Bundesliga Standings - Germany, Serie A Standings - Italy (Amisha, 28 Dec 2026).
Made like tsl.py (Turkish Süper Lig): full-width tables, captions and comments in the country's own language.
  tables     first division as soon as the day's games are over; second division and Champions League at 4:15 am Nepal
  fixtures   10:00 am Nepal, one day before the round, kick-off times in the country's own time
  check      5:00 am Nepal: posts anything that was missed and checks that the posts are really on the page
  STD_PAGE=es|de|it python std.py tables|night|check|fixtures|demo|key [--only esp.1,...] [--dry-run] [--force]
A page whose id is still empty in std_pages.py only builds pictures."""
import argparse, datetime as dt, glob, json, math, os, random, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
import standings_post as sp, stadium as S, matchday as MD, fixtures as FX, cups, std_pages as P

HERE = os.path.dirname(os.path.abspath(__file__)); K, W, H = 2, 1080, 1350
CC = os.environ.get("STD_PAGE", "es"); C0 = P.PAGES[CC]; X = P.TEXT[CC]
PAGE = C0["id"]; STATE = f"state/std_{CC}.json"; G = "https://graph.facebook.com/v21.0/"
PL, CH, CL = C0["leagues"]; ORDER = [PL, CH, CL]
UTC = dt.timezone.utc
MD.LEAGUE_TZ[CL] = MD.LEAGUE_TZ[CH] = MD.LEAGUE_TZ[PL]; FX.TZ[CL] = FX.TZ[CH] = FX.TZ[PL]       # everything in the country's own time
TITLE = C0["title"]; EMB = {PL: C0["emblem"], CL: 2}; TAG = C0["tags"]
ACC, ACT, SUB, INK, WHITE, GREEN, BLUE, RED, ORANGE = C0["acc"], C0["act"], C0["sub"], C0["ink"], (255, 255, 255), (20, 140, 30), (24, 92, 210), (190, 24, 34), (214, 112, 0)
ALIAS = P.ALIAS[CC]
DROP = (" City", " Town", " United", " County", " Athletic", " Wanderers", " Rovers")
KEEP = set()
BIG = C0["big"]


def s(v): return int(round(v * K))
def F(n, z): return ImageFont.truetype(os.path.join(HERE, "fonts", n), max(8, s(z)))
def BC(z): return F("BarlowCondensed-ExtraBold.ttf", z)
def BB(z): return F("BarlowCondensed-Bold.ttf", z)
def nm(full, short=None):
    n = ALIAS.get(full) or ALIAS.get(short) or full
    if n in KEEP or n in ALIAS.values(): return n
    for x in DROP:
        if n.endswith(x) and short and short != full and len(n) > 13: return n[:-len(x)]
    return n
def slug(t): return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", t.replace("ı", "i")).encode("ascii", "ignore").decode().lower())
def fit(d, t, mk, z, w):
    while z > 14 and d.textlength(t, font=mk(z)) > s(w): z -= 1
    return mk(z)
def season(t=None): t = t or dt.datetime.now(UTC); y = t.year if t.month >= 7 else t.year - 1; return f"{y}-{(y + 1) % 100:02d}"      # 2026-27
def nth(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ---------------------------------------------------------------- live data
def table(lg):
    return sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]


def scorers(c, tid):
    out = {}
    for d in c.get("details") or []:
        if not d.get("scoringPlay") or d.get("shootout") or str((d.get("team") or {}).get("id")) != tid: continue
        p = (d.get("athletesInvolved") or [{}])[0]; n = p.get("shortName") or p.get("displayName") or ""; n = re.sub(r"^[A-Z]\. ", "", n)
        if n: out.setdefault(n, []).append((d.get("clock") or {}).get("displayValue", "") + (" og" if d.get("ownGoal") else " pen" if d.get("penaltyKick") else ""))
    return ", ".join(f"{n} {', '.join(t)}" for n, t in out.items())


def games(lg, now, day=None):
    """Finished games (of one local match day)."""
    tz = ZoneInfo(MD.LEAGUE_TZ[lg]); out = []
    for ev in MD.fetch_events(lg, now):
        c = ev["competitions"][0]; ko = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
        if not c["status"]["type"].get("completed") or (day and ko.astimezone(tz).date().isoformat() != day): continue
        h, a = (next(x for x in c["competitors"] if x["homeAway"] == q) for q in ("home", "away"))
        out.append(dict(t=ko, h=nm(h["team"]["displayName"], h["team"].get("shortDisplayName")), a=nm(a["team"]["displayName"], a["team"].get("shortDisplayName")),
                        hid=str(h["team"]["id"]), aid=str(a["team"]["id"]), hs=int(h["score"]), as_=int(a["score"]),
                        hc=h["team"].get("color"), ac=a["team"].get("color"), hl=h["team"].get("logo"), al=a["team"].get("logo"),
                        hg=scorers(c, str(h["team"]["id"])), ag=scorers(c, str(a["team"]["id"]))))
    return sorted(out, key=lambda m: m["t"])


def pl_ids(): return {r["tid"] for r in table(PL)}


def main_game(lg, rows, ms):
    """The day's headline game and the club to show: its winner (a draw: the higher club)."""
    if not ms: return None, None
    pos = {r["tid"]: r["pos"] for r in rows}
    w = lambda i, n: BIG.get(n, 0) + max(0, 8 - pos.get(i, 30) / 3)
    def sc(m):
        v = w(m["hid"], m["h"]) + w(m["aid"], m["a"]) + abs(m["hs"] - m["as_"]) * .5
        win = m["h"] if m["hs"] > m["as_"] else m["a"]
        return v + (4 if m["hs"] != m["as_"] else 0)
    m = max(ms, key=sc); home = m["hs"] > m["as_"] or (m["hs"] == m["as_"] and pos.get(m["hid"], 99) < pos.get(m["aid"], 99))
    return m, dict(tid=m["hid"] if home else m["aid"], name=m["h"] if home else m["a"], col=m["hc"] if home else m["ac"])


# ---------------------------------------------------------------- pictures
def flag(im, cx, cy, box):
    """Round flag badge of the country."""
    k, n = 4, int(s(box)); q = n * k; g = Image.new("RGB", (q, q)); d = ImageDraw.Draw(g); way, cs = C0["flag"]; w = q / len(cs)
    for i, c in enumerate(cs): d.rectangle([0, i * w, q, (i + 1) * w] if way == "h" else [i * w, 0, (i + 1) * w, q], fill=c)
    m = Image.new("L", (q, q)); ImageDraw.Draw(m).ellipse([q * .05, q * .05, q * .95, q * .95], fill=255); o = Image.new("RGBA", (q, q), (0, 0, 0, 0)); ImageDraw.Draw(o).ellipse([0, 0, q - 1, q - 1], fill=WHITE); o.paste(g, (0, 0), m)
    o = o.resize((n, n), Image.LANCZOS); im.alpha_composite(o, (int(s(cx) - n / 2), int(s(cy) - n / 2)))


def emblem(im, lg, cx, cy, box):
    if lg == CH: return flag(im, cx, cy, box * .94)
    for v, disc in (("500-dark", False), ("500", True)):
        e = sp.fetch_logo(f"https://a.espncdn.com/i/leaguelogos/soccer/{v}/{EMB[lg]}.png", 500)
        if e is None: continue
        if disc: ImageDraw.Draw(im).ellipse([s(cx - box / 2), s(cy - box / 2), s(cx + box / 2), s(cy + box / 2)], fill=WHITE); box *= .72
        e = S.trim(e); k = min(s(box) / e.width, s(box) / e.height); e = e.resize((int(e.width * k), int(e.height * k)), Image.LANCZOS)
        im.alpha_composite(e, (int(s(cx) - e.width / 2), int(s(cy) - e.height / 2))); return
    flag(im, cx, cy, box * .94)


def crest(im, url, cx, cy, box, name):
    e = sp.fetch_logo(url, 300) if url else None; d = ImageDraw.Draw(im)
    if e is None:
        d.ellipse([s(cx - box / 2), s(cy - box / 2), s(cx + box / 2), s(cy + box / 2)], fill=(70, 74, 90)); d.text((s(cx), s(cy)), name[:1], font=BC(box * .7), fill=WHITE, anchor="mm"); return
    e = S.trim(e); k = min(s(box) / e.width, s(box) / e.height); e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
    px = [p for p in e.resize((24, 24)).getdata() if p[3] > 128]; r, g, b = (sum(p[i] for p in px) / max(1, len(px)) for i in range(3)); l = .3 * r + .59 * g + .11 * b
    x, y = int(s(cx) - e.width / 2), int(s(cy) - e.height / 2)
    if l < 70 or (l < 115 and b > r + 30):      # dark crest on black: thin white cut-out edge
        p = s(4); m = Image.new("L", (e.width + 2 * p, e.height + 2 * p), 0); m.paste(e.getchannel("A").point(lambda v: 255 if v > 90 else 0), (p, p))
        m = m.filter(ImageFilter.MaxFilter(2 * s(1.6) + 1)).filter(ImageFilter.GaussianBlur(1)); o = Image.new("RGBA", m.size, (255, 255, 255, 0)); o.putalpha(m); im.alpha_composite(o, (x - p, y - p))
    im.alpha_composite(e, (x, y))


def base():
    """Dark background in the page's colour."""
    g = Image.new("RGB", (1, 256)); g.putdata([tuple(int(a + (b - a) * (i / 255)) for a, b in zip(*C0["bg"])) for i in range(256)]); return g.resize((s(W), s(H)), Image.BICUBIC).convert("RGBA")


def mark(im, y=1326):
    flag(im, 36, y, 30); d = ImageDraw.Draw(im); f = BC(27)
    a, b = C0["mark"]; d.text((s(60), s(y)), a, font=f, fill=WHITE, anchor="lm"); d.text((s(66) + d.textlength(a, font=f), s(y)), b, font=f, fill=SUB, anchor="lm")


def zone(lg, p):
    if lg == CL: return GREEN if p <= 8 else BLUE if p <= 24 else RED
    return next((c for (a, b), c in ((r, {"g": GREEN, "b": BLUE, "o": ORANGE, "r": RED}[k]) for r, k, _ in C0["zones"][lg]) if a <= p <= b), None)


def draw_table(lg, rows, club, hot=()):
    """Amisha's format (full table left, photo of the winning club right) in the country's colours."""
    im = base(); wide = True; X1 = 1056          # full width, no player side on this page (Amisha, 27 Dec)
    emblem(im, lg, 100, 92, 148); d = ImageDraw.Draw(im); t = TITLE[lg]; d.text((s(196), s(66)), t, font=fit(d, t, BC, 98, 850), fill=WHITE, anchor="lm")
    d.text((s(198), s(138)), f"{season()} SEASON", font=BC(52), fill=SUB, anchor="lm")
    y = 184; hh = 52; n = len(rows); leg = True; rh = (1300 - (26 if leg else 0) - y - hh) / n
    C = dict(pos=50, logo=128, team=(170), P=X1 - 228, GD=X1 - 134, PTS=X1 - 42); ln = (225, 225, 225)
    d.rectangle([s(16), s(y), s(X1), s(y + hh)], fill=ACC)
    for k, v in (("pos", "P"), ("P", "P"), ("GD", "GD"), ("PTS", "Pts")): d.text((s(C[k]), s(y + hh / 2)), v, font=BC(36), fill=ACT, anchor="mm")
    d.text((s(C["team"]), s(y + hh / 2)), "Team", font=BC(36), fill=ACT, anchor="lm"); y += hh; z = min(38, rh * .74); zs = set()
    names = {r["tid"]: nm(r["full"], r["team"]) for r in rows}; nz = z
    while nz > 18 and max(d.textlength(v, font=BB(nz)) for v in names.values()) > s(C["P"] - 34 - C["team"]): nz -= .5
    for r in rows:
        cy = y + rh / 2; c = zone(lg, r["pos"]); h = r["tid"] in hot
        if h:
            d.rectangle([s(90), s(y + 1), s(X1), s(y + rh)], fill=WHITE)
        d.line([(s(16), s(y)), (s(X1), s(y))], fill=(128, 84, 90), width=s(1)); d.rectangle([s(X1 - 82), s(y + 1), s(X1), s(y + rh)], fill=ACC)
        if c: zs.add(c); d.rectangle([s(16), s(y + 1), s(86), s(y + rh)], fill=c)
        d.text((s(C["pos"]), s(cy)), str(r["pos"]), font=BC(z * 1.06), fill=WHITE, anchor="mm"); crest(im, r["logo"], C["logo"], cy, min(46, rh * .82), names[r["tid"]]); d = ImageDraw.Draw(im)
        d.text((s(C["team"]), s(cy)), names[r["tid"]], font=BB(nz), fill=INK if h else WHITE, anchor="lm")
        gd = r["gd"]
        for k, v in (("P", str(r["mp"])), ("GD", f"+{gd}" if gd > 0 else str(gd))): d.text((s(C[k]), s(cy)), v, font=BC(z), fill=INK if h else WHITE, anchor="mm")
        d.text((s(C["PTS"]), s(cy)), str(r["pts"]), font=BC(z * 1.12), fill=ACT, anchor="mm"); y += rh
    d.line([(s(16), s(y)), (s(X1), s(y))], fill=ln, width=s(2)); mark(im); d = ImageDraw.Draw(im)
    L = ((GREEN, "Round of 16"), (BLUE, "Play-off round"), (RED, "Eliminated")) if lg == CL else [({"g": GREEN, "b": BLUE, "o": ORANGE, "r": RED}[k], v) for _, k, v in C0["zones"][lg]]
    x = 24
    for c, v in L:
        if c in zs: d.rectangle([s(x), s(y + 9), s(x + 16), s(y + 25)], fill=c); d.text((s(x + 23), s(y + 17)), v, font=BB(22), fill=WHITE, anchor="lm"); x += 23 + d.textlength(v, font=BB(22)) / K + 24
    if hot: d.rectangle([s(x), s(y + 9), s(x + 16), s(y + 25)], fill=WHITE); d.text((s(x + 23), s(y + 17)), C0["clubs"], font=BB(22), fill=WHITE, anchor="lm")
    return im.convert("RGB")


def draw_fixtures(lg, ms, mw, hot=()):
    im = base(); emblem(im, lg, 100, 92, 148); d = ImageDraw.Draw(im); tz, zl = ZoneInfo(FX.TZ[lg][0]), FX.zone_label(lg, ms[0]["t"])
    t = TITLE[lg]; d.text((s(196), s(66)), t, font=fit(d, t, BC, 98, 850), fill=WHITE, anchor="lm")
    t = f"{season(ms[0]['t'])}  •  " + (f"{'MATCHDAY' if lg == CL else 'MATCHWEEK'} {mw} FIXTURES" if mw else "THIS WEEK'S FIXTURES")
    d.text((s(198), s(138)), t, font=fit(d, t, BC, 52, 850), fill=SUB, anchor="lm")
    d.text((s(1054), s(184)), f"Kick-off times: {zl}", font=BB(26), fill=(200, 200, 205), anchor="rm")
    if hot: d.text((s(26), s(184)), C0["clubs"] + " on white", font=BB(26), fill=WHITE, anchor="lm")
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    y, dh = 206, 42; rh = min(196, (1298 - y - (dh + 6) * len(days)) / len(ms)); z = min(56, rh * .56)
    for k, lst in days:
        d.rectangle([s(16), s(y), s(1064), s(y + dh)], fill=ACC); d.text((s(540), s(y + dh / 2)), f"{k:%A} {k.day} {k:%B}".upper(), font=BC(32), fill=ACT, anchor="mm"); y += dh + 2
        for m in lst:
            cy = y + rh / 2; cw = min(112, rh * .74); hh, ah = m["h"] in hot, m["a"] in hot
            if hh or ah: d.rectangle([s(16), s(y + 1), s(1064), s(y + rh - 1)], fill=WHITE)
            for x, u, n, a, tx, o in ((26 + cw / 2, m["hl"], m["h"], "lm", 40 + cw, hh), (1054 - cw / 2, m["al"], m["a"], "rm", 1040 - cw, ah)):
                crest(im, u, x, cy, min(112, rh * .74), n); d = ImageDraw.Draw(im); f = fit(d, n, BC, z, 415 - cw); d.text((s(tx), s(cy)), n, font=f, fill=INK if o else (60, 60, 66) if hh or ah else WHITE, anchor=a)
                if o:
                    b = d.textbbox((s(tx), s(cy)), n, font=f, anchor=a); uy = min(b[3] + s(4), s(y + rh - 5)); d.line([(b[0], uy), (b[2], uy)], fill=INK, width=s(3))
            bh = min(68, rh * .70); d.rounded_rectangle([s(470), s(cy - bh / 2), s(610), s(cy + bh / 2)], s(8), fill=ACC if hh or ah else WHITE)
            d.text((s(540), s(cy)), "TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}", font=BC(bh * .80), fill=ACT if hh or ah else (0, 0, 0), anchor="mm")
            d.line([(s(16), s(y + rh)), (s(1064), s(y + rh))], fill=(80, 80, 84), width=s(1)); y += rh
        y += 4
    mark(im); return im.convert("RGB")


# ---------------------------------------------------------------- captions
def line(m): return f"{m['h']} {m['hs']}{X['sep']}{m['as_']} {m['a']}"
def szn(t=None): return season(t).replace("-", "/") if CC == "de" else season(t)
def N(r): return nm(r["full"], r["team"])
def join(l): return ", ".join(l[:-1]) + f" {X['and']} " + l[-1] if len(l) > 1 else l[0]
def tz0(): return ZoneInfo(MD.LEAGUE_TZ[PL])


def resumes(lg):
    """During a break: when the league starts again."""
    now = dt.datetime.now(UTC)
    for k in range(0, 45, 5):
        ms = FX.fixtures(lg, now + dt.timedelta(days=k))
        if ms:
            m = ms[0]; t = m["t"].astimezone(tz0())
            return X["resume"][lg == CH](X["days"][t.weekday()], t.day, X["months"][t.month - 1], clean(m["h"]), clean(m["a"])) if t.date() > now.astimezone(tz0()).date() + dt.timedelta(days=3) else None


def cap_table(lg, rows, ms, m, club, hot):
    out = []; r0, r1 = rows[0], rows[1]; g = r0["pts"] - r1["pts"]; nl = X["league"]
    if lg == CL:
        out = [X["cl_head"].format(s=szn()), ""] + ["• " + X["cl_row"].format(n=N(r), p=r["pos"], q=r["pts"]) for r in rows if r["tid"] in hot] + ["", X["cl_rule"], X["cl_rest"], "", X["cl_q"]]
    else:
        if m:
            r = next((r for r in rows if r["tid"] == club["tid"]), None); out.append(("🔥 " if m["hs"] != m["as_"] else "🤝 ") + line(m))
            if r: out.append(X["club"].format(n=club["name"], p=r["pos"], q=r["pts"]))
            rest = [x for x in ms if x is not m]
            if rest: out += ["", X["others"]] + [f"• {line(x)}" for x in rest[:11]]
            out.append("")
        out += [X["table"].format(l=X.get("tl", nl)[lg == CH], s=szn())] + [f"{e} {N(r)} – {r['pts']} {X['pts']}" for e, r in zip(("1️⃣", "2️⃣", "3️⃣"), rows)] + ["", X["lead"](N(r0), g) if g else X["tie"].format(a=N(r0), b=N(r1)), ""]
        x = None if m else resumes(lg)
        if x: out += [x, ""]
        out.append(X["q"][lg == CH])
    return "\n".join(out + ["", TAG[lg]])


def com_table(lg, rows, hot):
    """Two comments by the page under its own post."""
    if lg == CL: return X["cl_com"]
    a, b = rows[0], rows[1]; low = [N(r) for r in rows if zone(lg, r["pos"]) == RED]
    return [X["com1"][lg == CH].format(a=N(a), p=a["pts"], b=N(b), q=b["pts"]), X["com2"].format(l=join(low))]


def com_fix(lg, ms, hot):
    m = next((m for m in ms if m["h"] in hot or m["a"] in hot), None) if lg == CL else max(ms, key=lambda m: BIG.get(m["h"], 0) + BIG.get(m["a"], 0)) if lg == PL else ms[0]
    return [X["fix_com"]] + ([X["fix_pred"].format(h=m["h"], a=m["a"])] if m else [])


def cap_fix(lg, ms, mw, hot):
    f = lambda m: f"• {m['h']} - {m['a']}: {X['days'][m['t'].astimezone(tz0()).weekday()]} " + (X["tbd"] if m["tbd"] else f"{m['t'].astimezone(tz0()):%H:%M}")
    rd = X["round"].format(n=mw) if mw else X["week"]; s_ = szn(ms[0]["t"])
    if lg == CL:
        e = [m for m in ms if m["h"] in hot or m["a"] in hot]
        out = [f"⭐ Champions League {s_}, {rd}" + (X["cl_fix"] if e else ""), ""] + [f(m) for m in (e or ms)] + ["", X["cl_n"].format(n=len(ms))]
    else: out = [f"📅 {X['league'][lg == CH]} {s_}, {rd}{X['fix']}", ""] + [f(m) for m in ms] + [""]
    return "\n".join(out + [X["times"], "", X["fix_q"], "", TAG[lg]])


def clean(n): return nm(ALIAS.get(n, n), n)


# ---------------------------------------------------------------- posting
def state():
    try: return json.load(open(STATE))
    except Exception: return {}


def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True)


def save(key, val):
    """Record on GitHub straight away, so another run never posts the same thing."""
    for i in range(8):
        if os.path.isdir(".git"): git("fetch", "-q", "origin", "main"); git("checkout", "-q", "origin/main", "--", STATE)
        st = state(); st[key] = val; os.makedirs("state", exist_ok=True); json.dump(dict(list(st.items())[-200:]), open(STATE, "w"), indent=1)
        if not os.path.isdir(".git"): return
        git("reset", "-q", "--mixed", "origin/main"); git("add", STATE); git("commit", "-qm", f"std {CC}: {key}")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0: return
        time.sleep(3 + 2 * i)
    print(f"WARNING: could not record {key}")


KEYS = ("FB_PAGE_TOKEN_PLT", "FB_PAGE_TOKEN_SP")       # saved keys of the Avishek Bhandari logins; the one that reaches the page is used


def page_key(t, say=False):
    """The page's own posting key behind a saved key, or None when that key has no rights on this page."""
    if not t or not PAGE: return None
    try:
        with urllib.request.urlopen(f"{G}{PAGE}?" + urllib.parse.urlencode(dict(fields="access_token", access_token=t)), timeout=30) as r: return json.load(r).get("access_token")
    except Exception as e:
        if say: print("page-key lookup:", why(e))
        return None


def key(): return next((p for p in (page_key(os.environ.get(k, "").strip()) for k in KEYS) if p), None)


def why(e):
    try: x = json.loads(e.read().decode())["error"]; return f"code {x.get('code')}, subcode {x.get('error_subcode')}"
    except Exception: return type(e).__name__


def jpg(im):
    import io
    b = io.BytesIO(); im.save(b, "JPEG", quality=95, subsampling=0); return b.getvalue()


def on_page(t, cap):
    """The id of the same post if it is already on the page (for example after a lost connection)."""
    try:
        with urllib.request.urlopen(f"{G}{PAGE}/posts?" + urllib.parse.urlencode(dict(fields="message,created_time", limit=12, access_token=t)), timeout=30) as r: ps = json.load(r)["data"]
        lim = (dt.datetime.now(UTC) - dt.timedelta(hours=30)).isoformat()[:19]
        return next((p["id"] for p in ps if p["created_time"][:19] > lim and (p.get("message") or "").strip()[:160] == cap.strip()[:160]), None)
    except Exception as e: print("could not read the page's posts:", why(e)); return None


def publish(k, im, cap, dry, rest=None, com=()):
    os.makedirs("out", exist_ok=True); fn = f"out/std_{CC}_" + re.sub(r"[^\w.]+", "_", k); im.save(fn + ".jpg", quality=95); open(fn + ".txt", "w", encoding="utf-8").write(cap); print(f"--- {k}\n{cap}\n\nCOMMENTS: {list(com)}\n")
    if rest is not None: rest.save(fn + "_rest.jpg", quality=95)
    if dry or not PAGE: return True
    t = key()
    if not t: print(f"[{k}] NOT POSTED: no saved key reaches this page"); return False
    old = None if k.endswith(" again") else on_page(t, cap)
    if old: print(f"[{k}] already on the page - not posted again"); save(k, dict(id=old, at=dt.datetime.now(UTC).isoformat()[:19])); return True
    try:
        body, ct = sp.multipart({"message": cap, "access_token": t, "published": "true"}, {"source": ("table.jpg", jpg(im), "image/jpeg")})
        with urllib.request.urlopen(urllib.request.Request(f"{G}{PAGE}/photos", data=body, headers={"Content-Type": ct}), timeout=120) as r: x = json.load(r)
    except Exception as e: print(f"[{k}] NOT POSTED: {why(e)}"); return False
    pid = x.get("post_id") or x["id"]; print(f"[{k}] posted {pid.split('_')[-1]}"); save(k, dict(id=pid, at=dt.datetime.now(UTC).isoformat()[:19]))
    if rest is not None:
        try: time.sleep(5); c = cups.fb_photo_comment(pid, t, jpg(rest), X["cl_rest"]); cups.fb_pin_comment(c["id"], t); print(f"[{k}] comment pinned")
        except Exception as e: print(f"[{k}] comment: {why(e)}")
    try: sp.fb_like(pid, t); print(f"[{k}] liked")
    except Exception as e: print(f"[{k}] like: {why(e)}")
    for c in com:
        try: time.sleep(12); sp.fb_comment_text(pid, t, c); print(f"[{k}] commented")
        except Exception as e: print(f"[{k}] comment: {why(e)}")
    return True


def make_table(lg, day, now, dry, k):
    rows = table(lg); ms = games(lg, now, day)
    if lg == CL:
        hot = pl_ids(); return publish(k, draw_table(lg, rows[:18], None, hot), cap_table(lg, rows, ms, None, None, hot), dry, draw_table(lg, rows[18:], None, hot), com_table(lg, rows, hot))
    m, club = main_game(lg, rows, ms); club = club or dict(tid=rows[0]["tid"], name=N(rows[0]), col="8a1020"); print("featured:", club and club["name"])
    return publish(k, draw_table(lg, rows, club), cap_table(lg, rows, ms, m, club, ()), dry, None, com_table(lg, rows, ()))


def upcoming(lg, now):
    """Games of the next days that have not started (used so the Champions League table waits for the last day of the week)."""
    return [m for m in FX.fixtures(lg, now)] if lg != CL else [m for m in FX.fixtures(CL, now) if m["t"] - now < dt.timedelta(days=2)]


def due(lg, now):
    st = state(); posted = {k.split(" ")[2] for k in st if k.startswith(f"table {lg} ")}
    days = MD.ready_days(lg, MD.fetch_events(lg, now), now, posted)
    if days and lg == CL and (now >= FX.KO_FROM or upcoming(CL, now)): return None
    return days[-1] if days else None


def tables(now, only, dry, early=False, again=False):
    """early=True: before 4:15 am Nepal only the first division goes out."""
    ok = True
    for lg in only:
        if early and lg != PL: continue
        try:
            day = due(lg, now) or (now.astimezone(ZoneInfo(MD.LEAGUE_TZ[lg])).date().isoformat() if again else None)
            if day: ok &= make_table(lg, day, now, dry, f"table {lg} {day}" + (" again" if again else ""))
        except Exception as e: ok = False; print(f"[{lg}] ERROR: {type(e).__name__}: {str(e)[:200]}")
    return ok


def busy(now, only):
    """Is there any game today that can still lead to a table tonight?"""
    for lg in only:
        for ev in MD.fetch_events(lg, now):
            ko = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
            if dt.timedelta(hours=-6) < ko - now < dt.timedelta(hours=5) and ev["competitions"][0]["status"]["type"]["state"] != "postponed": return True
    return False


def at(now, h, m):
    """The h:m UTC nearest to now (a late start never waits for the next day)."""
    t = now.replace(hour=h, minute=m, second=0, microsecond=0); return min((t + dt.timedelta(days=k) for k in (-1, 0, 1)), key=lambda x: abs(x - now))


def night(only, dry):
    now = dt.datetime.now(UTC); goal = at(now, 22, 30); end = goal + dt.timedelta(minutes=20); ok = True      # 22:30 UTC = 4:15 am Nepal
    if not busy(now, only) and not any(due(lg, now) for lg in only): print("no games tonight"); return True
    while True:
        now = dt.datetime.now(UTC); ok = tables(now, only, dry, early=now < goal)
        if now >= end: return ok
        time.sleep(min(300, max(5, (goal - now).total_seconds() if now < goal else 300)))


def check(only, dry):
    """5:00 am Nepal: post what is missing, then look the last posts up on Facebook."""
    now = dt.datetime.now(UTC); w = (at(now, 23, 15) - now).total_seconds()
    if w > 0: time.sleep(w)
    now = dt.datetime.now(UTC); ok = tables(now, only, dry); t = key()
    if not t: print("CHECK: the page key is missing"); return False
    for k, v in state().items():
        if now - dt.datetime.fromisoformat(v["at"] + "+00:00") > dt.timedelta(hours=26): continue
        try:
            with urllib.request.urlopen(f"{G}{v['id']}?" + urllib.parse.urlencode(dict(fields="is_published", access_token=t)), timeout=30) as r: live = json.load(r).get("is_published")
            print(f"CHECK {k}: {'on the page' if live else 'NOT published'}"); ok &= bool(live)
        except Exception as e: ok = False; print(f"CHECK {k}: {why(e)}")
    left = [lg for lg in only if due(lg, now)]
    if left: ok = False; print("CHECK: still missing:", left)
    print("CHECK result:", "all good" if ok else "PROBLEM"); return ok


def one_round(lg, now, ms):
    """Only the games of the next round, and its number: a club that has already played (or is playing) in the round of the
    first game has its next game in a LATER round, so that game is left out."""
    if lg == CL or not ms: return ms, FX.matchweek(lg, ms) if ms else None
    mp, recent = {}, set()
    for r in table(lg):
        for x in (r["team"], r["full"]): mp[FX.ALIAS.get(x, x)] = r["mp"]
    for e in MD.fetch_events(lg, now):
        c = e["competitions"][0]; st = c["status"]["type"]
        if st["state"] == "in" or st.get("completed"):
            for x in c["competitors"]:
                n = FX.nm(x["team"]); recent.add(n)
                if st["state"] == "in" and n in mp: mp[n] += 1
    top = max(mp.get(ms[0]["h"], 0), mp.get(ms[0]["a"], 0)); later = {n for n in recent if mp.get(n, 0) > top}
    ms = [m for m in ms if not later & {m["h"], m["a"]}]; v = [mp[n] + 1 for m in ms for n in (m["h"], m["a"]) if n in mp]
    return ms, max(set(v), key=v.count) if v else None


def fixtures(only, dry, force=False, wait=False):
    now = dt.datetime.now(UTC)
    if wait:
        w = (at(now, 4, 15) - now).total_seconds()                       # 04:15 UTC = 10:00 am Nepal
        if w > 0: time.sleep(w); now = dt.datetime.now(UTC)
    ok = True
    for lg in only:
        try:
            ms = FX.fixtures(lg, now)
            if not ms: print(f"[{lg}] no fixtures soon"); continue
            ms, mw = one_round(lg, now, ms); tz = ZoneInfo(MD.LEAGUE_TZ[lg]); first = ms[0]["t"].astimezone(tz).date(); gap = (first - now.astimezone(tz).date()).days
            season = first.year if first.month >= 7 else first.year - 1
            k = f"fixtures {lg} {first:%G-W%V}" if lg == CL or not mw else f"fixtures {lg} {season}-mw{mw}"
            if not force and (gap > 1 or k in state() or (lg != CL and len(ms) < 6)): print(f"[{lg}] {k}: first game {first}, {len(ms)} games, not today"); continue
            hot = {FX.nm({"shortDisplayName": r["team"], "displayName": r["full"]}) for r in table(PL)} if lg == CL else set()
            hot = {clean(n) for n in hot}; ms = [dict(m, h=clean(m["h"]), a=clean(m["a"])) for m in ms]
            ok &= publish(k, draw_fixtures(lg, ms, mw, hot), cap_fix(lg, ms, mw, hot), dry, None, com_fix(lg, ms, hot))
        except Exception as e: ok = False; print(f"[{lg}] ERROR: {type(e).__name__}: {str(e)[:200]}")
    return ok


def demo(now):
    """Pictures of everything with today's data, for looking only."""
    for lg in ORDER:
        try:
            days = sorted({m["t"].astimezone(ZoneInfo(MD.LEAGUE_TZ[lg])).date().isoformat() for m in games(lg, now)}); make_table(lg, days[-1] if days else "none", now, True, f"table {lg} demo")
        except Exception as e: import traceback; traceback.print_exc()
    real = FX.fixtures
    for lg in ORDER:      # the next round, however far away it is (winter break)
        try:
            for k in range(45):
                t = now + dt.timedelta(days=k); ms = real(lg, t)
                if ms and ms[0]["t"] - t < dt.timedelta(days=2): break
            FX.fixtures = lambda l, n, *a: ms
            fixtures([lg], True, True)
        except Exception: import traceback; traceback.print_exc()
        finally: FX.fixtures = real


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tables", "night", "check", "fixtures", "fixtures10", "demo", "key"]); ap.add_argument("--only", default=",".join(ORDER)); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(); only = [x for x in a.only.split(",") if x in ORDER]; now = dt.datetime.now(UTC)
    if not PAGE and a.mode not in ("demo", "key"): print(f"[{CC}] the page does not exist yet - nothing to do"); sys.exit(0)
    if a.mode == "demo": demo(now); ok = True
    elif a.mode == "key":
        ok = False
        for lab in KEYS:
            t = page_key(os.environ.get(lab, "").strip(), True); print(lab, "->", "reaches this page" if t else "no access to this page")
            if t and not ok:
                with urllib.request.urlopen(f"{G}{PAGE}?" + urllib.parse.urlencode(dict(fields="name", access_token=t)), timeout=30) as r: print("page name on Facebook:", json.load(r)["name"]); ok = True
                raw = os.environ.get(lab, "").strip()
                with urllib.request.urlopen(G + "debug_token?" + urllib.parse.urlencode(dict(input_token=raw, access_token=raw)), timeout=30) as r: x = json.load(r)["data"]
                g = {q["scope"]: ("all pages" if not q.get("target_ids") else PAGE in q["target_ids"]) for q in x.get("granular_scopes") or []}; e = x.get("expires_at", 0)
                print("key type", x.get("type"), "valid", x.get("is_valid"), "expires", "never" if not e else dt.datetime.fromtimestamp(e, UTC).date()); print("rights on this page:", {k: v for k, v in g.items() if k.startswith("pages")})
    else: ok = {"tables": lambda: tables(now, only, a.dry_run, again=a.force), "night": lambda: night(only, a.dry_run), "check": lambda: check(only, a.dry_run), "fixtures": lambda: fixtures(only, a.dry_run, a.force), "fixtures10": lambda: fixtures(only, a.dry_run, wait=True)}[a.mode]()
    sys.exit(0 if ok else 1)
