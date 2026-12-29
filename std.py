"""La Liga Standings - Spain, Bundesliga Standings - Germany, Serie A Standings - Italy (Amisha, 28 Dec 2026).
Made like tsl.py (Turkish Süper Lig): full-width tables, captions and comments in the country's own language.
  tables     first division as soon as the day's games are over; second division and Champions League at 4:15 am Nepal
  fixtures   10:00 am Nepal, one day before the round, kick-off times in the country's own time
  daily      no game that day: second division 12:30 and first division 19:00 the country's own time (5:15 pm and 11:45 pm Nepal in winter)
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
    for v, disc in (("500", True),) if lg == PL and CC == "es" else (("500-dark", False), ("500", True)):      # LaLiga's red emblem needs white behind it on the red page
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


def ramp(w, h, c1, c2):
    g = Image.new("RGB", (1, 64)); g.putdata([tuple(int(a + (b - a) * i / 63) for a, b in zip(c1, c2)) for i in range(64)]); return g.resize((max(1, int(w)), max(1, int(h))), Image.BICUBIC)


def tile(im, x0, y0, x1, y1, cs, r=8, edge=None):
    """Glossy tile: vertical colour ramp with rounded corners."""
    x0, y0, x1, y1 = s(x0), s(y0), s(x1), s(y1); m = Image.new("L", (x1 - x0, y1 - y0), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], s(r), fill=255)
    im.paste(ramp(x1 - x0, y1 - y0, *cs), (x0, y0), m)
    if edge: ImageDraw.Draw(im).rounded_rectangle([x0, y0, x1 - 1, y1 - 1], s(r), outline=edge, width=s(1))


def fade(im, x0, y0, x1, y1, col, a0):
    """Colour that fades out to the right."""
    w, h = s(x1) - s(x0), s(y1) - s(y0); g = Image.new("L", (64, 1)); g.putdata([int(a0 * (1 - i / 63)) for i in range(64)]); o = Image.new("RGBA", (w, h), col + (0,)); o.putalpha(g.resize((w, h), Image.BICUBIC)); im.alpha_composite(o, (s(x0), s(y0)))


def base():
    """Stadium under floodlights in the page's colours: bright at the top, calm behind the table."""
    im = ramp(s(W), s(H), *C0["bg"]).convert("RGBA")
    ph = Image.open(os.path.join(HERE, "stadium_blue.jpg")).convert("L"); q = s(W) / ph.width * 1.0; ph = ph.resize((s(W), int(ph.height * q)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(s(1.2)))
    lo, mid = C0["bg"][1], C0["glow"]; lut = [tuple(int(a + (b - a) * min(1, i / 170)) if i < 170 else int(b + (255 - b) * (i - 170) / 85) for a, b in zip(lo, mid)) for i in range(256)]
    col = Image.merge("RGB", [ph.point([c[j] for c in lut]) for j in range(3)]); m = Image.new("L", (1, 64)); m.putdata([int(215 * (1 - max(0, i / 63 - .35) / .65)) for i in range(64)])
    im.paste(col, (0, 0), m.resize(col.size, Image.BICUBIC)); return im


def header(im, lg, ribbon):
    """Emblem, league name in one line and the ribbon under it."""
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh); t = TITLE[lg]; f = fit(sd, t, BC, 100, 850); sd.text((s(192), s(66)), t, font=f, fill=(0, 0, 0, 235), anchor="lm"); sd.ellipse([s(24), s(20), s(168), s(164)], fill=(0, 0, 0, 170)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s(9))))
    emblem(im, lg, 96, 90, 144); d = ImageDraw.Draw(im); d.text((s(192), s(62)), t, font=f, fill=WHITE, anchor="lm")
    rf = fit(d, ribbon, BC, 44, 780); w = d.textlength(ribbon, font=rf) / K; x0, x1, y0, y1 = 192, 192 + w + 56, 112, 166; m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon([(s(x0), s(y0)), (s(x1), s(y0)), (s(x1 - 20), s(y1)), (s(x0), s(y1))], fill=255)
    g = Image.new("RGB", im.size); g.paste(ramp(s(W), s(y1 - y0), *C0["rib"]), (0, s(y0))); im.paste(g, (0, 0), m); d = ImageDraw.Draw(im); d.text((s(x0 + 18), s((y0 + y1) / 2)), ribbon, font=rf, fill=C0["ribt"], anchor="lm")


def disc(im, url, cx, cy, box, name):
    """Club crest on a white disc."""
    d = ImageDraw.Draw(im); r = box / 2; e = sp.fetch_logo(url, 500) if url else None; k = 4; n = s(box); m = Image.new("L", (n * k, n * k), 0); ImageDraw.Draw(m).ellipse([0, 0, n * k - 1, n * k - 1], fill=255); m = m.resize((n, n), Image.LANCZOS); im.paste(Image.new("RGB", (n, n), WHITE), (int(s(cx) - n / 2), int(s(cy) - n / 2)), m)
    if e is None: d.text((s(cx), s(cy)), name[:1], font=BC(box * .7), fill=(40, 40, 50), anchor="mm"); return
    e = S.trim(e); q = s(box) * .90 / math.hypot(e.width, e.height) * 1.06; e = e.resize((max(1, int(e.width * q)), max(1, int(e.height * q))), Image.LANCZOS); im.alpha_composite(e, (int(s(cx) - e.width / 2), int(s(cy) - e.height / 2)))


def mark(im, y=1326):
    d = ImageDraw.Draw(im); d.rectangle([0, s(1302), s(W), s(H)], fill=C0["bar"]); flag(im, 36, y, 32); d = ImageDraw.Draw(im); f = BC(29)
    a, b = C0["mark"]; d.text((s(62), s(y)), a, font=f, fill=WHITE, anchor="lm"); d.text((s(69) + d.textlength(a, font=f), s(y)), b, font=f, fill=C0["sub"], anchor="lm")


def zone(lg, p):
    if lg == CL: return GREEN if p <= 8 else BLUE if p <= 24 else RED
    return next((c for (a, b), c in ((r, {"g": GREEN, "b": BLUE, "o": ORANGE, "r": RED}[k]) for r, k, _ in C0["zones"][lg]) if a <= p <= b), None)


GLOSS = {GREEN: ((58, 214, 70), (0, 128, 28)), BLUE: ((70, 160, 255), (10, 78, 205)), ORANGE: ((255, 176, 50), (206, 100, 0)), RED: ((255, 72, 72), (172, 0, 14)), None: ((150, 154, 172), (92, 96, 114))}
UP, DOWN = (70, 232, 84), (255, 96, 96)


def draw_table(lg, rows, club, hot=()):
    """Full-width table (no player side, Amisha 27 Dec) at Infinite Sport's level: glossy places and points, crests on white discs, W-D-L, coloured goal difference."""
    im = base(); header(im, lg, f"STANDINGS  •  {season()} SEASON"); d = ImageDraw.Draw(im); X0, X1, y, hh, n = 16, 1064, 182, 48, len(rows); y1 = 1268; rh = (y1 - 5 - y - hh) / n
    tb = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(tb).rounded_rectangle([s(X0), s(y), s(X1), s(y1)], s(16), fill=C0["panel"] + (236,), outline=C0["line"] + (255,), width=s(2)); im.alpha_composite(tb)
    tile(im, X0, y, X1, y + hh, C0["head"], 16); im.paste(ramp(s(X1) - s(X0), s(20), C0["head"][1], C0["head"][1]), (s(X0), s(y + hh - 20))); im.paste(ramp(s(X1) - s(X0), s(hh - 34), C0["head"][0], C0["head"][1]), (s(X0), s(y + 14)))
    d = ImageDraw.Draw(im); C = dict(pos=66, logo=150, P=652, W=722, D=788, L=854, GD=924, PTS=1012); tx = 190; f = BC(36)
    for k, v in (("pos", "#"), ("P", "P"), ("W", "W"), ("D", "D"), ("L", "L"), ("GD", "GD"), ("PTS", "PTS")): d.text((s(C[k]), s(y + hh / 2)), v, font=f, fill=WHITE, anchor="mm")
    d.text((s(tx), s(y + hh / 2)), "TEAM", font=f, fill=WHITE, anchor="lm"); y += hh; z = min(43, rh * .82); nz = min(46, rh * .88); zs = set()
    names = {r["tid"]: nm(r["full"], r["team"]) for r in rows}
    while nz > 20 and max(d.textlength(v, font=BB(nz)) for v in names.values()) > s(C["P"] - 30 - tx): nz -= .5
    for i, r in enumerate(rows):
        cy = y + rh / 2; c = zone(lg, r["pos"]); h = r["tid"] in hot; ink = INK if h else WHITE
        if c: zs.add(c)
        if h: tile(im, 114, y + 1.5, 958, y + rh - 1.5, (WHITE, (236, 238, 246)), 8)
        else:
            if i % 2: o = Image.new("RGBA", (s(X1 - 3) - s(X0 + 3), s(y + rh) - s(y)), (255, 255, 255, 13)); im.alpha_composite(o, (s(X0 + 3), s(y)))
            if c: fade(im, 20, y + 1, 900, y + rh - 1, c, 105 if c in (RED, ORANGE) else 85)
        d = ImageDraw.Draw(im)
        if i: d.line([(s(22), s(y)), (s(X1 - 8), s(y))], fill=C0["rule"], width=s(1))
        tile(im, 26, y + 3, 106, y + rh - 3, GLOSS[c], 8, (255, 255, 255)); tile(im, 970, y + 3, 1054, y + rh - 3, C0["pts"], 8, C0["ptse"]); disc(im, r["logo"], C["logo"], cy, min(52, rh * .92), names[r["tid"]]); d = ImageDraw.Draw(im)
        d.text((s(C["pos"]), s(cy)), str(r["pos"]), font=BC(z * 1.04), fill=WHITE, anchor="mm", stroke_width=s(1.2), stroke_fill=(0, 0, 0)); d.text((s(tx), s(cy)), names[r["tid"]], font=BB(nz), fill=ink, anchor="lm")
        for k, v in (("P", r["mp"]), ("W", r["w"]), ("D", r["d"]), ("L", r["l"])): d.text((s(C[k]), s(cy)), str(v), font=BB(z), fill=ink, anchor="mm")
        gd = r["gd"]; d.text((s(C["GD"]), s(cy)), f"+{gd}" if gd > 0 else str(gd), font=BB(z), fill=((0, 128, 28) if gd > 0 else (190, 0, 20) if gd < 0 else INK) if h else UP if gd > 0 else DOWN if gd < 0 else WHITE, anchor="mm")
        d.text((s(C["PTS"]), s(cy)), str(r["pts"]), font=BC(z * 1.1), fill=C0["ptst"], anchor="mm"); y += rh
    mark(im); d = ImageDraw.Draw(im)
    L = ((GREEN, "Round of 16"), (BLUE, "Play-off round"), (RED, "Eliminated")) if lg == CL else [({"g": GREEN, "b": BLUE, "o": ORANGE, "r": RED}[k], v) for _, k, v in C0["zones"][lg]]
    x = 28
    for c, v in L:
        if c in zs: d.ellipse([s(x), s(1276), s(x + 18), s(1294)], fill=GLOSS[c][0]); d.text((s(x + 25), s(1285)), v, font=BB(25), fill=WHITE, anchor="lm"); x += 25 + d.textlength(v, font=BB(25)) / K + 26
    if hot: d.ellipse([s(x), s(1276), s(x + 18), s(1294)], fill=WHITE); d.text((s(x + 25), s(1285)), C0["clubs"], font=BB(25), fill=WHITE, anchor="lm")
    return im.convert("RGB")


def draw_fixtures(lg, ms, mw, hot=()):
    tz, zl = ZoneInfo(FX.TZ[lg][0]), FX.zone_label(lg, ms[0]["t"]); im = base()
    header(im, lg, (f"{'MATCHDAY' if lg == CL else 'MATCHWEEK'} {mw} FIXTURES" if mw else "THIS WEEK'S FIXTURES") + f"  •  {season(ms[0]['t'])}")
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    y, dh, y1 = 182, 44, 1264; rh = min(190, (y1 - y - (dh + 8) * len(days)) / len(ms)); z = min(58, rh * .60)
    for k, lst in days:
        tb = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(tb).rounded_rectangle([s(16), s(y), s(1064), s(y + dh + rh * len(lst) + 2)], s(14), fill=C0["panel"] + (236,), outline=C0["line"] + (255,), width=s(2)); im.alpha_composite(tb)
        tile(im, 16, y, 1064, y + dh, C0["head"], 14); im.paste(ramp(s(1064) - s(16), s(16), C0["head"][1], C0["head"][1]), (s(16), s(y + dh - 16))); ImageDraw.Draw(im).text((s(540), s(y + dh / 2)), f"{k:%A} {k.day} {k:%B}".upper(), font=BC(34), fill=WHITE, anchor="mm"); y += dh
        for i, m in enumerate(lst):
            cy = y + rh / 2; cw = min(116, rh * .86); hh, ah = m["h"] in hot, m["a"] in hot
            if hh or ah: tile(im, 22, y + 2, 1058, y + rh - 2, (WHITE, (234, 236, 246)), 10)
            elif i % 2: im.alpha_composite(Image.new("RGBA", (s(1061) - s(19), s(y + rh) - s(y)), (255, 255, 255, 13)), (s(19), s(y)))
            if i: ImageDraw.Draw(im).line([(s(24), s(y)), (s(1056), s(y))], fill=C0["rule"], width=s(1))
            for x, u, n, a, tx, o in ((30 + cw / 2, m["hl"], m["h"], "lm", 44 + cw, hh), (1050 - cw / 2, m["al"], m["a"], "rm", 1036 - cw, ah)):
                disc(im, u, x, cy, cw, n); d = ImageDraw.Draw(im); f = fit(d, n, BC, z, 408 - cw); d.text((s(tx), s(cy)), n, font=f, fill=INK if o else (60, 60, 66) if hh or ah else WHITE, anchor=a)
                if o:
                    b = d.textbbox((s(tx), s(cy)), n, font=f, anchor=a); uy = min(b[3] + s(4), s(y + rh - 5)); d.line([(b[0], uy), (b[2], uy)], fill=INK, width=s(3))
            bh = min(70, rh * .76); tile(im, 468, cy - bh / 2, 612, cy + bh / 2, C0["pts"], 10, C0["ptse"]); ImageDraw.Draw(im).text((s(540), s(cy)), "TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}", font=BC(bh * .80), fill=C0["ptst"], anchor="mm"); y += rh
        y += 8
    mark(im); d = ImageDraw.Draw(im); d.text((s(1052), s(1283)), f"Kick-off times: {zl}", font=BB(26), fill=WHITE, anchor="rm")
    if hot: d.ellipse([s(28), s(1274), s(46), s(1292)], fill=WHITE); d.text((s(53), s(1283)), C0["clubs"], font=BB(26), fill=WHITE, anchor="lm")
    return im.convert("RGB")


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


def cap_daily(lg, rows, day):
    """Quiet-day table: the date, then another angle every day so the posts never read the same."""
    Y = X["daily"]; c2 = lg == CH; nl = X.get("tl", X["league"])[c2]; k = (day.toordinal() + 2 + c2) % 5; pt = lambda r: f"{r['pos']}. {N(r)} – {r['pts']} {X['pts']}"
    def best(f, hi=True):
        v = (max if hi else min)(f(r) for r in rows); return join([N(r) for r in rows if f(r) == v][:4]), v
    out = []; date = Y["date"](X["days"][day.weekday()].capitalize(), day.day, X["months"][day.month - 1])      # the hook comes first: Facebook folds the text after the first lines
    if k == 0:
        g = rows[0]["pts"] - rows[1]["pts"]; out += [X["table"].format(l=nl, s=szn())] + [f"{e} {N(r)} – {r['pts']} {X['pts']}" for e, r in zip(("1️⃣", "2️⃣", "3️⃣"), rows)] + ["", X["lead"](N(rows[0]), g) if g else X["tie"].format(a=N(rows[0]), b=N(rows[1]))]
    elif k == 1: out += [Y["top"][c2]] + [pt(r) for r in rows if zone(lg, r["pos"]) in (GREEN, BLUE)]
    elif k == 2: out += [Y["low"].format(l=nl)] + [pt(r) for r in rows[-6:]]
    elif k == 3: out += [Y["goals"].format(l=nl)] + [Y[q].format(n=n, v=v) for q, (n, v) in (("gf", best(lambda r: r["gf"])), ("ga", best(lambda r: r["ga"], False)))]
    else: out += [Y["form"].format(l=nl)] + [Y[q].format(n=n, v=v) for q, (n, v) in (("win", best(lambda r: r["w"])), ("loss", best(lambda r: r["l"], False)))]
    x = resumes(lg); q = X["q"][c2] if k in (0, 4) else Y["q"][k - 1][c2]
    return "\n".join(out + [""] + ([x, ""] if x else []) + [q, "", date, TAG[lg]])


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


SLOT = {1: (12, 30), 2: (19, 0)}      # quiet days, the country's own time: second division at lunch, first division in the evening


def daily(now, only, dry, slot=0):
    """Two tables every day: a division without a game today gets its table at the best hour (a division with games gets it after the games).
    slot 0 = both right now."""
    tz = tz0(); ok = True; loc = now.astimezone(tz)
    if slot:
        w = (loc.replace(hour=SLOT[slot][0], minute=SLOT[slot][1], second=0, microsecond=0) - loc).total_seconds()
        if w > 3 * 3600: print("a start left over from another slot - nothing to do"); return True
        if w > 0: print(f"waiting {w / 60:.0f} minutes"); time.sleep(w)
        elif w < -4 * 3600: print("too late for today's slot"); return True
        now = dt.datetime.now(UTC); loc = now.astimezone(tz)
    day = loc.date()
    for lg in {0: (CH, PL), 1: (CH,), 2: (PL,)}[slot]:
        if lg not in only: continue
        try:
            if os.path.isdir(".git"): git("fetch", "-q", "origin", "main"); git("checkout", "-q", "origin/main", "--", STATE)
            k = f"daily {lg} {day}"; st = state()
            if k in st or any(q.startswith(f"table {lg} {day}") for q in st): print(f"[{lg}] today's table is already out"); continue
            if any(dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")).astimezone(tz).date() == day and e["competitions"][0]["status"]["type"].get("name") not in ("STATUS_POSTPONED", "STATUS_CANCELED") for e in MD.fetch_events(lg, now)):
                print(f"[{lg}] games today: the table follows after them"); continue
            rows = table(lg)
            if not any(r["mp"] for r in rows): print(f"[{lg}] the season has not started"); continue
            c = com_table(lg, rows, ()); ok &= publish(k, draw_table(lg, rows, None), cap_daily(lg, rows, day), dry, None, [c[day.toordinal() % 2]])
        except Exception as e: ok = False; print(f"[{lg}] ERROR: {type(e).__name__}: {str(e)[:200]}")
    return ok


def demo(now):
    """Pictures of everything with today's data, for looking only."""
    for lg in ORDER:
        try:
            days = sorted({m["t"].astimezone(ZoneInfo(MD.LEAGUE_TZ[lg])).date().isoformat() for m in games(lg, now)}); make_table(lg, days[-1] if days else "none", now, True, f"table {lg} demo")
        except Exception as e: import traceback; traceback.print_exc()
    for lg in (PL, CH):
        rows = table(lg)
        for i in range(5): print(f"=== angle {i} {lg}\n" + cap_daily(lg, rows, now.date() + dt.timedelta(days=i)))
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
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tables", "night", "check", "fixtures", "fixtures10", "demo", "key", "daily", "daily1", "daily2"]); ap.add_argument("--only", default=",".join(ORDER)); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--force", action="store_true")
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
    else: ok = {"tables": lambda: tables(now, only, a.dry_run, again=a.force), "night": lambda: night(only, a.dry_run), "check": lambda: check(only, a.dry_run), "fixtures": lambda: fixtures(only, a.dry_run, a.force), "fixtures10": lambda: fixtures(only, a.dry_run, wait=True), "daily": lambda: daily(now, only, a.dry_run), "daily1": lambda: daily(now, only, a.dry_run, 1), "daily2": lambda: daily(now, only, a.dry_run, 2)}[a.mode]()
    sys.exit(0 if ok else 1)
