"""Turkish Süper Lig - its own automatic posts (Amisha, 27 Dec 2026), made like plt.py (Premier League Table - England).
  tables     Süper Lig as soon as the day's games are over; Champions League (Turkish clubs marked) at 4:15 am Nepal
  fixtures   10:00 am Nepal, one day before the round: Süper Lig and Champions League, kick-off times in Turkey time
  check      5:00 am Nepal: posts anything that was missed and checks that the posts are really on the page
Player photos: tsl_players/<club>.webp|jpg|png, supplied by Amisha. No photo for a club = its big crest is drawn instead.
  python tsl.py tables|night|check|fixtures|demo|key [--only tur.1,uefa.champions] [--dry-run] [--force]"""
import argparse, datetime as dt, glob, json, math, os, random, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
import standings_post as sp, stadium as S, matchday as MD, fixtures as FX, cups

HERE = os.path.dirname(os.path.abspath(__file__)); K, W, H = 2, 1080, 1350
PAGE = "1555165161004557"; STATE = "state/tsl.json"; G = "https://graph.facebook.com/v21.0/"
PL, CL = "tur.1", "uefa.champions"; ORDER = [PL, CL]
UTC = dt.timezone.utc
MD.LEAGUE_TZ[CL] = "Europe/Istanbul"; FX.TZ[CL] = FX.TZ[PL]       # everything on this page in Turkey time
NAME = {PL: "Süper Lig", CL: "Champions League"}; EMB = {PL: 18, CL: 2}
TAG = {PL: "#SüperLig #TurkishSuperLig #TrendyolSüperLig", CL: "#ChampionsLeague #UCL #SüperLig"}
ACC, INK, WHITE, GREEN, BLUE, RED = (227, 10, 23), (150, 0, 12), (255, 255, 255), (20, 140, 30), (24, 92, 210), (190, 24, 34)      # Turkish red and white
ALIAS = {"Boro": "Middlesbrough", "Man City": "Manchester City", "Man United": "Manchester United", "Man Utd": "Manchester United", "Spurs": "Tottenham",
         "Nottm Forest": "Nottingham Forest", "Nott'm Forest": "Nottingham Forest", "C Palace": "Crystal Palace", "Sheff Utd": "Sheffield United", "Wolverhampton Wanderers": "Wolves",
         "West Bromwich Albion": "West Brom", "Queens Park Rangers": "QPR", "Tottenham Hotspur": "Tottenham", "AFC Bournemouth": "Bournemouth", "Brighton & Hove Albion": "Brighton",
         "Newcastle United": "Newcastle", "Leeds United": "Leeds", "West Ham United": "West Ham", "Preston North End": "Preston", "Norwich City": "Norwich", "Lincoln City": "Lincoln", "Swansea City": "Swansea", "Stoke City": "Stoke", "Cardiff City": "Cardiff", "Derby County": "Derby", "Internazionale": "Inter",
         "Fenerbahce": "Fenerbahçe", "Besiktas": "Beşiktaş", "Kasimpasa": "Kasımpaşa", "Goztepe": "Göztepe", "Istanbul Basaksehir": "Başakşehir", "Basaksehir": "Başakşehir", "Istanbul BB": "Başakşehir",
         "Caykur Rizespor": "Rizespor", "Genclerbirligi": "Gençlerbirliği", "Genclerbirligi SK": "Gençlerbirliği", "Genclerbirli": "Gençlerbirliği", "Eyupspor": "Eyüpspor", "Gaziantep FK": "Gaziantep", "Amed SFK": "Amedspor", "Amed SK": "Amedspor", "Amed": "Amedspor", "Erzurumspor FK": "Erzurumspor", "BB Erzurumspor": "Erzurumspor", "Erzurum BB": "Erzurumspor", "Erzurum": "Erzurumspor", "Corum FK": "Çorum FK", "Corum": "Çorum FK", "Çorum": "Çorum FK"}
DROP = (" City", " Town", " United", " County", " Athletic", " Wanderers", " Rovers")
KEEP = {"Manchester City", "Manchester United", "Bristol City", "Sheffield United", "Lincoln City", "Hull City", "Coventry City", "Ipswich Town"}
BIG = {"Galatasaray": 10, "Fenerbahçe": 10, "Beşiktaş": 8, "Trabzonspor": 7}
def up(t): return t.replace("i", "İ").upper()          # Turkish capitals: i -> İ, ı -> I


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
def nth(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ---------------------------------------------------------------- live data
def table(lg): return sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]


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


def photos(name):
    keys = {slug(name), slug(name.replace("Manchester", "Man")), slug(name.split(" ")[0]) if name.split(" ")[0] not in ("Manchester", "Crystal", "Aston", "Nottingham") else slug(name)}
    if name == "Tottenham": keys |= {"spurs", "tottenhamhotspur"}
    return [f for f in sorted(glob.glob(os.path.join(HERE, "tsl_players", "*")))
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and slug(re.sub(r"[-_ ]?\d+$", "", os.path.splitext(os.path.basename(f))[0])) in keys]


def main_game(lg, rows, ms):
    """The day's headline game and the club to show: its winner (a draw: the higher club)."""
    if not ms: return None, None
    pos = {r["tid"]: r["pos"] for r in rows}
    w = lambda i, n: BIG.get(n, 0) + max(0, 8 - pos.get(i, 30) / 3)
    def sc(m):
        v = w(m["hid"], m["h"]) + w(m["aid"], m["a"]) + abs(m["hs"] - m["as_"]) * .5
        win = m["h"] if m["hs"] > m["as_"] else m["a"]
        return v + (4 if m["hs"] != m["as_"] else 0) + (2 if lg == PL and m["hs"] != m["as_"] and photos(win) else 0)
    m = max(ms, key=sc); home = m["hs"] > m["as_"] or (m["hs"] == m["as_"] and pos.get(m["hid"], 99) < pos.get(m["aid"], 99))
    return m, dict(tid=m["hid"] if home else m["aid"], name=m["h"] if home else m["a"], col=m["hc"] if home else m["ac"])


# ---------------------------------------------------------------- pictures
def flag(im, cx, cy, box):
    """Turkish flag badge (ESPN still has the league's old sponsor logo)."""
    k, n = 4, int(s(box)); g = Image.new("RGBA", (n * k, n * k), (0, 0, 0, 0)); d = ImageDraw.Draw(g); u = n * k / 100
    o = lambda x, y, r, c: d.ellipse([(x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u], fill=c)
    o(50, 50, 50, WHITE); o(50, 50, 46, ACC); o(42, 50, 25, WHITE); o(48.5, 50, 20, ACC)
    d.polygon([((69 + (12 if i % 2 == 0 else 4.6) * math.cos(math.pi + i * math.pi / 5)) * u, (50 + (12 if i % 2 == 0 else 4.6) * math.sin(math.pi + i * math.pi / 5)) * u) for i in range(10)], fill=WHITE)
    g = g.resize((n, n), Image.LANCZOS); im.alpha_composite(g, (int(s(cx) - n / 2), int(s(cy) - n / 2)))


def emblem(im, lg, cx, cy, box):
    if lg == PL: return flag(im, cx, cy, box * .94)
    for v, disc in (("500-dark", False), ("500", True)):
        e = sp.fetch_logo(f"https://a.espncdn.com/i/leaguelogos/soccer/{v}/{EMB[lg]}.png", 500)
        if e is None: continue
        if disc: ImageDraw.Draw(im).ellipse([s(cx - box / 2), s(cy - box / 2), s(cx + box / 2), s(cy + box / 2)], fill=WHITE); box *= .72
        e = S.trim(e); k = min(s(box) / e.width, s(box) / e.height); e = e.resize((int(e.width * k), int(e.height * k)), Image.LANCZOS)
        im.alpha_composite(e, (int(s(cx) - e.width / 2), int(s(cy) - e.height / 2))); return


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


def side(im, club, rows, x0):
    """Right side: the featured club's player photo, else its big crest in club colours."""
    if not club: return
    fs = photos(club["name"]); w, h = s(W - x0), s(H)
    ready = [f for f in fs if f.lower().endswith(".webp")]
    if ready:   # prepared cut-out (960x2700, face always in the same place) on a soft glow in the club's colour
        p = Image.open(random.choice(ready)).convert("RGBA")
        try: c = tuple(int(club["col"][i:i + 2], 16) for i in (0, 2, 4))
        except Exception: c = (90, 90, 100)
        if max(c) < 60 or min(c) > 200: c = (110, 114, 130)
        g = Image.new("RGB", (120, 338)); ImageDraw.Draw(g).ellipse([-4, 20, 124, 300], fill=tuple(int(v * .62) for v in c)); g = g.filter(ImageFilter.GaussianBlur(26)).resize((960, 2700), Image.BICUBIC)
        f = Image.new("L", (960, 1)); f.putdata([int(255 * min(1, max(0, (i - 20) / 200))) for i in range(960)]); f = f.resize((960, 2700))
        lay = g.convert("RGBA"); lay.alpha_composite(p); im.paste(lay, (s(600), 0), f); return
    if fs:
        p = ImageOps.exif_transpose(Image.open(random.choice(fs))); cut = p.mode in ("RGBA", "LA") and p.convert("RGBA").getchannel("A").getextrema()[0] < 20
        p = p.convert("RGBA")
        if cut:
            p = p.crop(p.getbbox()); k = max(w / p.width * 1.12, h * .80 / p.height); p = p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS)
            y = max(s(40), h - p.height); im.alpha_composite(p.crop((max(0, (p.width - w) // 2), 0, min(p.width, (p.width - w) // 2 + w), min(p.height, h - y))), (s(x0), y))
        else:
            im.alpha_composite(ImageOps.fit(p, (w, h), Image.LANCZOS, centering=(.5, .3)), (s(x0), 0))
        f = Image.new("L", (w, 1)); f.putdata([int(255 * max(0, 1 - i / (w * .30))) for i in range(w)]); b = Image.new("RGBA", (w, h), (0, 0, 0, 255)); b.putalpha(f.resize((w, h))); im.alpha_composite(b, (s(x0), 0)); return
    try: c = tuple(int(club["col"][i:i + 2], 16) for i in (0, 2, 4))
    except Exception: c = (90, 90, 100)
    if max(c) < 60: c = (70, 70, 80)
    if min(c) > 200: c = (120, 124, 140)
    g = Image.new("RGB", (w // 8, h // 8)); ImageDraw.Draw(g).ellipse([-w // 40, h // 8 * .22, w // 8 * 1.25, h // 8 * .80], fill=c)
    g = g.filter(ImageFilter.GaussianBlur(26)).resize((w, h), Image.BICUBIC); base = im.convert("RGB"); lay = Image.new("RGB", im.size); lay.paste(g, (s(x0), 0)); im.paste(ImageChops.add(base, lay), (0, 0))
    r = next((r for r in rows if r["tid"] == club["tid"]), None); crest(im, r and r["logo"], 886, H * .47, 330, club["name"])
    d = ImageDraw.Draw(im); d.text((s(886), s(H * .47 + 236)), up(club["name"]), font=fit(d, up(club["name"]), BC, 58, 360), fill=WHITE, anchor="mm")


def base():
    """Dark crimson page background."""
    g = Image.new("RGB", (1, 256)); g.putdata([tuple(int(a + (b - a) * (i / 255)) for a, b in zip((52, 4, 11), (9, 2, 4))) for i in range(256)]); return g.resize((s(W), s(H)), Image.BICUBIC).convert("RGBA")


def mark(im, y=1326):
    flag(im, 36, y, 30); d = ImageDraw.Draw(im); f = BC(27)
    d.text((s(60), s(y)), "TURKISH", font=f, fill=WHITE, anchor="lm"); d.text((s(66) + d.textlength("TURKISH", font=f), s(y)), "SÜPER LİG", font=f, fill=(255, 72, 82), anchor="lm")


def zone(lg, p):
    if lg == PL: return GREEN if p <= 2 else BLUE if p <= 4 else RED if p >= 16 else None
    return GREEN if p <= 8 else BLUE if p <= 24 else RED


def draw_table(lg, rows, club, hot=()):
    """Amisha's format (full table left, photo of the winning club right) in Turkish red and white."""
    im = base(); wide = lg != PL; X1 = 1056 if wide else 690          # players only on the Premier League table (Amisha)
    if not wide: side(im, club, rows, 640)
    emblem(im, lg, 100, 92, 148); d = ImageDraw.Draw(im); t = up(NAME[lg]) if lg == PL else NAME[lg].upper(); d.text((s(196), s(92)), t, font=fit(d, t, BC, 104, X1 - 200 if not wide else 830), fill=WHITE, anchor="lm")
    y = 184; hh = 52; n = len(rows); leg = True; rh = (1300 - (26 if leg else 0) - y - hh) / n
    C = dict(pos=50, logo=128, team=(170), P=X1 - 228, GD=X1 - 134, PTS=X1 - 42); ln = (225, 225, 225)
    if not wide:     # keep the numbers readable where they meet the photo
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([0, s(y), s(X1 + 4), s(y + hh + rh * n)], fill=(18, 2, 5, 215)); im.alpha_composite(sh); d = ImageDraw.Draw(im)
    d.rectangle([s(16), s(y), s(X1), s(y + hh)], fill=ACC)
    for k, v in (("pos", "P"), ("P", "P"), ("GD", "GD"), ("PTS", "Pts")): d.text((s(C[k]), s(y + hh / 2)), v, font=BC(36), fill=WHITE, anchor="mm")
    d.text((s(C["team"]), s(y + hh / 2)), "Team", font=BC(36), fill=WHITE, anchor="lm"); y += hh; z = min(38, rh * .74); zs = set()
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
        d.text((s(C["PTS"]), s(cy)), str(r["pts"]), font=BC(z * 1.12), fill=WHITE, anchor="mm"); y += rh
    d.line([(s(16), s(y)), (s(X1), s(y))], fill=ln, width=s(2)); mark(im); d = ImageDraw.Draw(im)
    L = {PL: ((GREEN, "Champions League"), (BLUE, "Europe"), (RED, "Relegation")), CL: ((GREEN, "Round of 16"), (BLUE, "Play-off round"), (RED, "Eliminated"))}.get(lg, ())
    x = 24
    for c, v in L:
        if c in zs: d.rectangle([s(x), s(y + 9), s(x + 16), s(y + 25)], fill=c); d.text((s(x + 23), s(y + 17)), v, font=BB(22), fill=WHITE, anchor="lm"); x += 23 + d.textlength(v, font=BB(22)) / K + 24
    if hot: d.rectangle([s(x), s(y + 9), s(x + 16), s(y + 25)], fill=WHITE); d.text((s(x + 23), s(y + 17)), "Turkish clubs", font=BB(22), fill=WHITE, anchor="lm")
    return im.convert("RGB")


def draw_fixtures(lg, ms, mw, hot=()):
    im = base(); emblem(im, lg, 100, 92, 148); d = ImageDraw.Draw(im); tz, zl = ZoneInfo(FX.TZ[lg][0]), FX.zone_label(lg, ms[0]["t"])
    t = up(NAME[lg]) if lg == PL else NAME[lg].upper(); d.text((s(196), s(66)), t, font=fit(d, t, BC, 88, 850), fill=WHITE, anchor="lm")
    d.text((s(198), s(136)), f"{'MATCHDAY' if lg == CL else 'MATCHWEEK'} {mw} FIXTURES" if mw else "THIS WEEK'S FIXTURES", font=BC(50), fill=(255, 72, 82), anchor="lm")
    d.text((s(1054), s(184)), f"Kick-off times: {zl}", font=BB(26), fill=(200, 200, 205), anchor="rm")
    if hot: d.text((s(26), s(184)), "Turkish clubs on white", font=BB(26), fill=WHITE, anchor="lm")
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    y, dh = 206, 42; rh = min(196, (1298 - y - (dh + 6) * len(days)) / len(ms)); z = min(56, rh * .56)
    for k, lst in days:
        d.rectangle([s(16), s(y), s(1064), s(y + dh)], fill=ACC); d.text((s(540), s(y + dh / 2)), f"{k:%A} {k.day} {k:%B}".upper(), font=BC(32), fill=WHITE, anchor="mm"); y += dh + 2
        for m in lst:
            cy = y + rh / 2; cw = min(112, rh * .74); hh, ah = m["h"] in hot, m["a"] in hot
            if hh or ah: d.rectangle([s(16), s(y + 1), s(1064), s(y + rh - 1)], fill=WHITE)
            for x, u, n, a, tx, o in ((26 + cw / 2, m["hl"], m["h"], "lm", 40 + cw, hh), (1054 - cw / 2, m["al"], m["a"], "rm", 1040 - cw, ah)):
                crest(im, u, x, cy, min(112, rh * .74), n); d = ImageDraw.Draw(im); f = fit(d, n, BC, z, 415 - cw); d.text((s(tx), s(cy)), n, font=f, fill=ACC if o else (60, 60, 66) if hh or ah else WHITE, anchor=a)
                if o:
                    b = d.textbbox((s(tx), s(cy)), n, font=f, anchor=a); uy = min(b[3] + s(4), s(y + rh - 5)); d.line([(b[0], uy), (b[2], uy)], fill=ACC, width=s(3))
            bh = min(68, rh * .70); d.rounded_rectangle([s(470), s(cy - bh / 2), s(610), s(cy + bh / 2)], s(8), fill=ACC if hh or ah else WHITE)
            d.text((s(540), s(cy)), "TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}", font=BC(bh * .80), fill=WHITE if hh or ah else (0, 0, 0), anchor="mm")
            d.line([(s(16), s(y + rh)), (s(1064), s(y + rh))], fill=(80, 80, 84), width=s(1)); y += rh
        y += 4
    mark(im); return im.convert("RGB")


# ---------------------------------------------------------------- captions
def line(m): return f"{m['h']} {m['hs']}-{m['as_']} {m['a']}"


def cap_table(lg, rows, ms, m, club, hot):
    out = []; N = lambda r: nm(r["full"], r["team"]); r0, r1 = rows[0], rows[1]; g = r0["pts"] - r1["pts"]
    if lg == CL:
        out = ["⭐ Champions League table: how are the Turkish clubs doing?", ""] + [f"• {N(r)}: {nth(r['pos'])}, {r['pts']} pts" for r in rows if r["tid"] in hot]
        out += ["", "Top 8 go straight to the round of 16, 9th to 24th play the play-off round.", "Places 19–36 are in the comments 👇", "", "Which Turkish club goes furthest this season?"]
    else:
        if m:
            r = next((r for r in rows if r["tid"] == club["tid"]), None); lose = m["a"] if club["name"] == m["h"] else m["h"]
            out.append(f"🔥 {club['name']} beat {lose} {max(m['hs'], m['as_'])}-{min(m['hs'], m['as_'])}" if m["hs"] != m["as_"] else f"🤝 {line(m)}")
            if r: out[-1] += f" and are {nth(r['pos'])} on {r['pts']} points" if m["hs"] != m["as_"] else f": {club['name']} are {nth(r['pos'])} on {r['pts']} points"
            rest = [x for x in ms if x is not m]
            if rest: out += ["", "Other results:"] + [f"• {line(x)}" for x in rest[:11]]
            out.append("")
        out += [f"📊 Updated {NAME[lg]} table", f"1️⃣ {N(r0)} – {r0['pts']} pts", f"2️⃣ {N(r1)} – {r1['pts']} pts", f"3️⃣ {N(rows[2])} – {rows[2]['pts']} pts", "",
                f"{N(r0)} lead by {g} point{'s' if g != 1 else ''}." if g else f"{N(r0)} and {N(r1)} are level at the top.", ""]
        out.append("Who wins the title this season? 👇")
    return "\n".join(out + ["", TAG[lg]])


def cap_fix(lg, ms, mw, hot):
    tz = ZoneInfo(FX.TZ[lg][0]); f = lambda m: f"{m['h']} vs {m['a']} – {m['t'].astimezone(tz):%a} " + ("TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}")
    if lg == CL:
        e = [m for m in ms if m["h"] in hot or m["a"] in hot]
        out = [(f"⭐ Champions League Matchday {mw}" if mw else "⭐ Champions League this week") + (": the Turkish clubs in action" if e else ""), ""] + [f"• {f(m)}" for m in (e or ms)] + ["", f"{len(ms)} games in total."]
    else: out = [f"📅 {NAME[lg]}" + (f" Matchweek {mw}" if mw else "") + " fixtures", ""] + [f"• {f(m)}" for m in ms]
    return "\n".join(out + [f"Kick-off times in {FX.zone_label(lg, ms[0]['t'])}.", "", "Your score predictions? 👇", "", TAG[lg]])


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
        git("reset", "-q", "--mixed", "origin/main"); git("add", STATE); git("commit", "-qm", f"tsl: {key}")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0: return
        time.sleep(3 + 2 * i)
    print(f"WARNING: could not record {key}")


KEYS = ("FB_PAGE_TOKEN_TSL", "FB_PAGE_TOKEN_SP")       # the page's own key; else Sports Premier's, if it was given this page too


def page_key(t, say=False):
    """The page's own posting key behind a saved key, or None when that key has no rights on this page."""
    if not t: return None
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


def publish(k, im, cap, dry, rest=None):
    os.makedirs("out", exist_ok=True); fn = "out/tsl_" + re.sub(r"[^\w.]+", "_", k); im.save(fn + ".jpg", quality=95); open(fn + ".txt", "w", encoding="utf-8").write(cap); print(f"--- {k}\n{cap}\n")
    if rest is not None: rest.save(fn + "_rest.jpg", quality=95)
    if dry: return True
    t = key()
    if not t: print(f"[{k}] NOT POSTED: FB_PAGE_TOKEN_TSL is not set"); return False
    old = None if k.endswith(" again") else on_page(t, cap)
    if old: print(f"[{k}] already on the page - not posted again"); save(k, dict(id=old, at=dt.datetime.now(UTC).isoformat()[:19])); return True
    try:
        body, ct = sp.multipart({"message": cap, "access_token": t, "published": "true"}, {"source": ("table.jpg", jpg(im), "image/jpeg")})
        with urllib.request.urlopen(urllib.request.Request(f"{G}{PAGE}/photos", data=body, headers={"Content-Type": ct}), timeout=120) as r: x = json.load(r)
    except Exception as e: print(f"[{k}] NOT POSTED: {why(e)}"); return False
    pid = x.get("post_id") or x["id"]; print(f"[{k}] posted {pid.split('_')[-1]}"); save(k, dict(id=pid, at=dt.datetime.now(UTC).isoformat()[:19]))
    if rest is not None:
        try: time.sleep(5); c = cups.fb_photo_comment(pid, t, jpg(rest), "Places 19-36 👇"); cups.fb_pin_comment(c["id"], t); print(f"[{k}] comment pinned")
        except Exception as e: print(f"[{k}] comment: {why(e)}")
    try: sp.fb_like(pid, t); print(f"[{k}] liked")
    except Exception as e: print(f"[{k}] like: {why(e)}")
    return True


def make_table(lg, day, now, dry, k):
    rows = table(lg); ms = games(lg, now, day)
    if lg == CL:
        hot = pl_ids(); return publish(k, draw_table(lg, rows[:18], None, hot), cap_table(lg, rows, ms, None, None, hot), dry, draw_table(lg, rows[18:], None, hot))
    m, club = main_game(lg, rows, ms); club = club or dict(tid=rows[0]["tid"], name=nm(rows[0]["full"], rows[0]["team"]), col="8a1020"); print("featured:", club and club["name"], "photos:", len(photos(club["name"])) if club else 0)
    return publish(k, draw_table(lg, rows, club), cap_table(lg, rows, ms, m, club, ()), dry)


def upcoming(lg, now):
    """Games of the next days that have not started (used so the Champions League table waits for the last day of the week)."""
    return [m for m in FX.fixtures(lg, now)] if lg != CL else [m for m in FX.fixtures(CL, now) if m["t"] - now < dt.timedelta(days=2)]


def due(lg, now):
    st = state(); posted = {k.split(" ")[2] for k in st if k.startswith(f"table {lg} ")}
    days = MD.ready_days(lg, MD.fetch_events(lg, now), now, posted)
    if days and lg == CL and (now >= FX.KO_FROM or upcoming(CL, now)): return None
    return days[-1] if days else None


def tables(now, only, dry, early=False, again=False):
    """early=True: before 4:15 am Nepal only the Süper Lig goes out."""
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
            L = lambda n: nm(ALIAS.get(n, n), n)
            hot = {L(n) for n in hot}; ms = [dict(m, h=L(m["h"]), a=L(m["a"])) for m in ms]
            ok &= publish(k, draw_fixtures(lg, ms, mw, hot), cap_fix(lg, ms, mw, hot), dry)
        except Exception as e: ok = False; print(f"[{lg}] ERROR: {type(e).__name__}: {str(e)[:200]}")
    return ok


def showcase(now, dry):
    """One public post of everything, right now (Amisha, 26 Dec). Own record names, so no scheduled post is skipped because of it."""
    ok = True; d = f"{now:%Y-%m-%d}"; L = lambda n: nm(ALIAS.get(n, n), n); gap = lambda: None if dry else time.sleep(20)
    playing = {lg: sum(e["competitions"][0]["status"]["type"]["state"] in ("in", "pre") and e["date"][:10] == d for e in MD.fetch_events(lg, now)) for lg in (PL,)}
    for lg in (CL, PL):
        try:
            for k in range(40):
                t = now + dt.timedelta(days=k); ms = FX.fixtures(lg, t)
                if ms: break
            if lg == CL: ms = [m for m in ms if m["t"] - ms[0]["t"] < dt.timedelta(days=3)]
            ms, mw = one_round(lg, now, ms)
            hot = {L(FX.nm({"shortDisplayName": r["team"], "displayName": r["full"]})) for r in table(PL)} if lg == CL else set()
            ms = [dict(m, h=L(m["h"]), a=L(m["a"])) for m in ms]
            ok &= publish(f"first fixtures {lg} {d}", draw_fixtures(lg, ms, mw, hot), cap_fix(lg, ms, mw, hot), dry); gap()
        except Exception as e: ok = False; print(f"[{lg}] ERROR: {type(e).__name__}: {str(e)[:200]}")
    for lg in (CL, PL):
        try:
            rows = table(lg); k = f"first table {lg} {d}"
            if lg == CL:
                hot = pl_ids(); ok &= publish(k, draw_table(lg, rows[:18], None, hot), cap_table(lg, rows, [], None, None, hot), dry, draw_table(lg, rows[18:], None, hot))
            else:
                ms = games(lg, now, d); m, club = main_game(lg, rows, ms); cap = cap_table(lg, rows, ms, m, club, ())
                if playing[lg]: cap = cap.replace(f"📊 Updated {NAME[lg]} table", f"📊 {NAME[lg]} table so far, with more games still to finish today")
                ok &= publish(k, draw_table(lg, rows, club), cap, dry)
            gap()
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
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tables", "night", "check", "fixtures", "fixtures10", "demo", "key", "showcase"]); ap.add_argument("--only", default=",".join(ORDER)); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(); only = [x for x in a.only.split(",") if x in ORDER]; now = dt.datetime.now(UTC)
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
    else: ok = {"tables": lambda: tables(now, only, a.dry_run, again=a.force), "night": lambda: night(only, a.dry_run), "check": lambda: check(only, a.dry_run), "showcase": lambda: showcase(now, a.dry_run), "fixtures": lambda: fixtures(only, a.dry_run, a.force), "fixtures10": lambda: fixtures(only, a.dry_run, wait=True)}[a.mode]()
    sys.exit(0 if ok else 1)
