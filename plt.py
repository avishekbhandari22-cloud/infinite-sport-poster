"""Premier League Table - England (Table Kings) - its own automatic posts (Amisha, 26 Dec 2026).
  tables     Premier League as soon as the day's games are over; Championship and Champions League at 4:15 am Nepal
  fixtures   10:00 am Nepal, one day before the round: Premier League, Championship, Champions League
  check      5:00 am Nepal: posts anything that was missed and checks that the posts are really on the page
Player photos: plt_players/<club>.jpg|png (liverpool.jpg, man-city.png, liverpool-2.jpg ...), supplied by Amisha.
No photo for a club = its big crest is drawn instead. Nothing is ever downloaded for this.
  progress   matchweek so far (finished scores + kick-off times of the rest), run by hand
  python plt.py tables|night|check|fixtures|progress|demo [--only eng.1,eng.2,uefa.champions] [--dry-run] [--force]"""
import argparse, datetime as dt, glob, json, os, random, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
import standings_post as sp, stadium as S, matchday as MD, fixtures as FX, cups

HERE = os.path.dirname(os.path.abspath(__file__)); K, W, H = 2, 1080, 1350
PAGE = "1479176765286777"; STATE = "state/plt.json"; G = "https://graph.facebook.com/v21.0/"
PL, CH, CL = "eng.1", "eng.2", "uefa.champions"; ORDER = [PL, CH, CL]
UTC = dt.timezone.utc
MD.LEAGUE_TZ.update({CH: "Europe/London", CL: "Europe/Paris"}); FX.TZ[CH] = ("Europe/London", "UK time")
NAME = {PL: "Premier League", CH: "Championship", CL: "Champions League"}; EMB = {PL: 23, CH: 24, CL: 2}
TAG = {PL: "#PremierLeague #EPL #PLTable", CH: "#EFLChampionship #Championship #EFL", CL: "#ChampionsLeague #UCL #PremierLeague"}
YEL, WHITE, GREEN, BLUE, RED = (255, 236, 0), (255, 255, 255), (20, 140, 30), (24, 92, 210), (190, 24, 34)
ALIAS = {"Boro": "Middlesbrough", "Man City": "Manchester City", "Man United": "Manchester United", "Man Utd": "Manchester United", "Spurs": "Tottenham",
         "Nottm Forest": "Nottingham Forest", "Nott'm Forest": "Nottingham Forest", "C Palace": "Crystal Palace", "Sheff Utd": "Sheffield United", "Wolverhampton Wanderers": "Wolves",
         "West Bromwich Albion": "West Brom", "Queens Park Rangers": "QPR", "Tottenham Hotspur": "Tottenham", "AFC Bournemouth": "Bournemouth", "Brighton & Hove Albion": "Brighton",
         "Newcastle United": "Newcastle", "Leeds United": "Leeds", "West Ham United": "West Ham", "Preston North End": "Preston", "Norwich City": "Norwich", "Lincoln City": "Lincoln", "Swansea City": "Swansea", "Stoke City": "Stoke", "Cardiff City": "Cardiff", "Derby County": "Derby"}
DROP = (" City", " Town", " United", " County", " Athletic", " Wanderers", " Rovers")
KEEP = {"Manchester City", "Manchester United", "Bristol City", "Sheffield United", "Lincoln City", "Hull City", "Coventry City", "Ipswich Town"}
BIG = {"Liverpool": 10, "Manchester City": 10, "Arsenal": 10, "Manchester United": 9, "Chelsea": 8, "Tottenham": 7, "Newcastle": 6, "Aston Villa": 6}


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
def slug(t): return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower())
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
    return [f for f in sorted(glob.glob(os.path.join(HERE, "plt_players", "*")))
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and slug(re.sub(r"[-_ ]?\d+$", "", os.path.splitext(os.path.basename(f))[0])) in keys]


def main_game(lg, rows, ms):
    """The day's headline game and the club to show: its winner (a draw: the higher club)."""
    if not ms: return None, None
    pos = {r["tid"]: r["pos"] for r in rows}
    w = lambda i, n: (BIG.get(n, 0) if lg == PL else 0) + max(0, 8 - pos.get(i, 30) / 3)
    def sc(m):
        v = w(m["hid"], m["h"]) + w(m["aid"], m["a"]) + abs(m["hs"] - m["as_"]) * .5
        win = m["h"] if m["hs"] > m["as_"] else m["a"]
        return v + (4 if m["hs"] != m["as_"] else 0) + (2 if lg == PL and m["hs"] != m["as_"] and photos(win) else 0)
    m = max(ms, key=sc); home = m["hs"] > m["as_"] or (m["hs"] == m["as_"] and pos.get(m["hid"], 99) < pos.get(m["aid"], 99))
    return m, dict(tid=m["hid"] if home else m["aid"], name=m["h"] if home else m["a"], col=m["hc"] if home else m["ac"])


# ---------------------------------------------------------------- pictures
def emblem(im, lg, cx, cy, box):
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
    d = ImageDraw.Draw(im); d.text((s(886), s(H * .47 + 236)), club["name"].upper(), font=fit(d, club["name"].upper(), BC, 58, 360), fill=WHITE, anchor="mm")


def mark(im, y=1326):
    d = ImageDraw.Draw(im); f = BC(27); x = 26
    d.polygon([(s(x), s(y + 9)), (s(x - 3), s(y - 9)), (s(x + 8), s(y)), (s(x + 15), s(y - 13)), (s(x + 22), s(y)), (s(x + 33), s(y - 9)), (s(x + 30), s(y + 9))], fill=YEL)
    d.text((s(x + 44), s(y)), "TABLE", font=f, fill=WHITE, anchor="lm"); d.text((s(x + 48) + d.textlength("TABLE", font=f), s(y)), "KINGS", font=f, fill=YEL, anchor="lm")


def zone(lg, p):
    if lg == PL: return GREEN if p <= 4 else None
    if lg == CH: return GREEN if p <= 2 else BLUE if p <= 8 else RED if p >= 22 else None
    return GREEN if p <= 8 else BLUE if p <= 24 else RED


def results_side(im, ms, day):
    """Championship: the day's results in the column beside the full table, so everything is in one picture."""
    d = ImageDraw.Draw(im); x0, x1 = 708, 1064; y = 184
    d.rectangle([s(x0), s(y), s(x1), s(y + 52)], fill=YEL); t = f"RESULTS {day.day} {day:%b}".upper(); d.text((s((x0 + x1) / 2), s(y + 26)), t, font=BC(36), fill=(0, 0, 0), anchor="mm")
    y += 56; h = min(150, (1300 - 26 - y) / len(ms)); ln = (h - 6) / 2; z = min(33, ln * .80)
    for m in ms:
        d.rounded_rectangle([s(x0), s(y), s(x1), s(y + h - 6)], s(6), fill=(28, 28, 32))
        for i, (n, u, g, o) in enumerate(((m["h"], m["hl"], m["hs"], m["as_"]), (m["a"], m["al"], m["as_"], m["hs"]))):
            cy = y + ln * (i + .5) + (1 if i == 0 else -1); crest(im, u, x0 + 26, cy, min(38, ln * .84), n); d = ImageDraw.Draw(im)
            d.text((s(x0 + 52), s(cy)), n, font=fit(d, n, BB, z, 240), fill=WHITE if g >= o else (165, 165, 172), anchor="lm")
            d.text((s(x1 - 26), s(cy)), str(g), font=BC(z * 1.12), fill=WHITE if g >= o else (165, 165, 172), anchor="mm")
        y += h


def draw_table(lg, rows, club, hot=(), res=None):
    """Amisha's format: black, white rows with thin lines, yellow points, photo on the right."""
    im = Image.new("RGBA", (s(W), s(H)), (0, 0, 0, 255)); wide = lg != PL and not res; X1 = 1056 if wide else 690          # players only on the Premier League table (Amisha)
    if res: results_side(im, res, res[0]["t"].astimezone(ZoneInfo(MD.LEAGUE_TZ[lg])).date())
    elif not wide: side(im, club, rows, 640)
    emblem(im, lg, 100, 92, 148); d = ImageDraw.Draw(im); t = NAME[lg].upper(); d.text((s(196), s(92)), t, font=fit(d, t, BC, 104, X1 - 200 if not wide else 830), fill=WHITE, anchor="lm")
    y = 184; hh = 52; n = len(rows); leg = lg != PL; rh = (1300 - (26 if leg else 0) - y - hh) / n
    C = dict(pos=50, logo=128, team=(170), P=X1 - 228, GD=X1 - 134, PTS=X1 - 42); ln = (225, 225, 225)
    if not wide:     # keep the numbers readable where they meet the photo
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([0, s(y), s(X1 + 4), s(y + hh + rh * n)], fill=(0, 0, 0, 215 if not res else 0)); im.alpha_composite(sh); d = ImageDraw.Draw(im)
    d.line([(s(16), s(y)), (s(X1), s(y))], fill=ln, width=s(2))
    for k, v in (("pos", "P"), ("P", "P"), ("GD", "GD"), ("PTS", "Pts")): d.text((s(C[k]), s(y + hh / 2)), v, font=BC(36), fill=WHITE, anchor="mm")
    d.text((s(C["team"]), s(y + hh / 2)), "Team", font=BC(36), fill=WHITE, anchor="lm"); y += hh; z = min(38, rh * .74); zs = set()
    names = {r["tid"]: nm(r["full"], r["team"]) for r in rows}; nz = z
    while nz > 18 and max(d.textlength(v, font=BB(nz)) for v in names.values()) > s(C["P"] - 34 - C["team"]): nz -= .5
    for r in rows:
        cy = y + rh / 2; c = zone(lg, r["pos"]); h = r["tid"] in hot
        if h:
            d.rectangle([s(90), s(y + 1), s(X1), s(y + rh)], fill=(92, 80, 0)); d.rectangle([s(X1 - 6), s(y + 1), s(X1), s(y + rh)], fill=YEL)
        d.line([(s(16), s(y)), (s(X1), s(y))], fill=(120, 120, 120), width=s(1))
        if c: zs.add(c); d.rectangle([s(16), s(y + 1), s(86), s(y + rh)], fill=c)
        d.text((s(C["pos"]), s(cy)), str(r["pos"]), font=BC(z * 1.06), fill=WHITE, anchor="mm"); crest(im, r["logo"], C["logo"], cy, min(46, rh * .82), names[r["tid"]]); d = ImageDraw.Draw(im)
        d.text((s(C["team"]), s(cy)), names[r["tid"]], font=BB(nz), fill=YEL if h else WHITE, anchor="lm")
        gd = r["gd"]
        for k, v in (("P", str(r["mp"])), ("GD", f"+{gd}" if gd > 0 else str(gd))): d.text((s(C[k]), s(cy)), v, font=BC(z), fill=WHITE, anchor="mm")
        d.text((s(C["PTS"]), s(cy)), str(r["pts"]), font=BC(z * 1.12), fill=YEL, anchor="mm"); y += rh
    d.line([(s(16), s(y)), (s(X1), s(y))], fill=ln, width=s(2)); mark(im); d = ImageDraw.Draw(im)
    L = {CH: ((GREEN, "Promotion"), (BLUE, "Play-offs"), (RED, "Relegation")), CL: ((GREEN, "Round of 16"), (BLUE, "Play-off round"), (RED, "Eliminated"))}.get(lg, ())
    x = 24
    for c, v in L:
        if c in zs: d.rectangle([s(x), s(y + 9), s(x + 16), s(y + 25)], fill=c); d.text((s(x + 23), s(y + 17)), v, font=BB(22), fill=WHITE, anchor="lm"); x += 23 + d.textlength(v, font=BB(22)) / K + 24
    if hot: d.rectangle([s(x), s(y + 9), s(x + 16), s(y + 25)], fill=YEL); d.text((s(x + 23), s(y + 17)), "Premier League clubs", font=BB(22), fill=YEL, anchor="lm")
    return im.convert("RGB")


def draw_fixtures(lg, ms, mw, hot=(), progress=False):
    im = Image.new("RGBA", (s(W), s(H)), (0, 0, 0, 255)); emblem(im, lg, 100, 92, 148); d = ImageDraw.Draw(im); tz, zl = ZoneInfo(FX.TZ[lg][0]), FX.zone_label(lg, ms[0]["t"])
    t = NAME[lg].upper(); d.text((s(196), s(66)), t, font=fit(d, t, BC, 88, 850), fill=WHITE, anchor="lm")
    if progress: d.text((s(198), s(136)), (f"MATCHWEEK {mw} " if mw else "THIS MATCHWEEK ") + ("SO FAR" if any(not m.get("score") for m in ms) else "RESULTS"), font=BC(50), fill=YEL, anchor="lm")
    else: d.text((s(198), s(136)), f"{'MATCHDAY' if lg == CL else 'MATCHWEEK'} {mw} FIXTURES" if mw else "THIS WEEK'S FIXTURES", font=BC(50), fill=YEL, anchor="lm")
    d.text((s(1054), s(184)), f"Kick-off times: {zl}", font=BB(26), fill=(200, 200, 205), anchor="rm")
    if hot: d.text((s(26), s(184)), "Premier League clubs in yellow", font=BB(26), fill=YEL, anchor="lm")
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    y, dh = 206, 42; rh = min(196, (1298 - y - (dh + 6) * len(days)) / len(ms)); z = min(56, rh * .56)
    for k, lst in days:
        d.rectangle([s(16), s(y), s(1064), s(y + dh)], fill=YEL); d.text((s(540), s(y + dh / 2)), f"{k:%A} {k.day} {k:%B}".upper(), font=BC(32), fill=(0, 0, 0), anchor="mm"); y += dh + 2
        for m in lst:
            cy = y + rh / 2; cw = min(112, rh * .74); hh, ah = m["h"] in hot, m["a"] in hot
            if hh or ah: d.rectangle([s(16), s(y + 1), s(1064), s(y + rh - 1)], fill=(44, 38, 0))
            for x, u, n, a, tx, o in ((26 + cw / 2, m["hl"], m["h"], "lm", 40 + cw, hh), (1054 - cw / 2, m["al"], m["a"], "rm", 1040 - cw, ah)):
                crest(im, u, x, cy, min(112, rh * .74), n); d = ImageDraw.Draw(im); f = fit(d, n, BC, z, 415 - cw); d.text((s(tx), s(cy)), n, font=f, fill=YEL if o else WHITE, anchor=a)
                if o:
                    b = d.textbbox((s(tx), s(cy)), n, font=f, anchor=a); uy = min(b[3] + s(4), s(y + rh - 5)); d.line([(b[0], uy), (b[2], uy)], fill=YEL, width=s(3))
            bh = min(68, rh * .70)
            if m.get("score"):      # finished game (matchweek so far): yellow score box
                d.rounded_rectangle([s(470), s(cy - bh / 2), s(610), s(cy + bh / 2)], s(8), fill=YEL)
                d.text((s(540), s(cy)), m["score"].replace(" - ", "-"), font=BC(bh * .80), fill=(0, 0, 0), anchor="mm")
            else:
                d.rounded_rectangle([s(470), s(cy - bh / 2), s(610), s(cy + bh / 2)], s(8), fill=WHITE)
                d.text((s(540), s(cy)), "TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}", font=BC(bh * .80), fill=(0, 0, 0), anchor="mm")
            d.line([(s(16), s(y + rh)), (s(1064), s(y + rh))], fill=(80, 80, 84), width=s(1)); y += rh
        y += 4
    mark(im); return im.convert("RGB")


# ---------------------------------------------------------------- captions
def line(m): return f"{m['h']} {m['hs']}-{m['as_']} {m['a']}"


def cap_table(lg, rows, ms, m, club, hot):
    out = []; N = lambda r: nm(r["full"], r["team"]); r0, r1 = rows[0], rows[1]; g = r0["pts"] - r1["pts"]
    if lg == CL:
        out = ["⭐ Champions League table: how are the Premier League clubs doing?", ""] + [f"• {N(r)}: {nth(r['pos'])}, {r['pts']} pts" for r in rows if r["tid"] in hot]
        out += ["", "Top 8 go straight to the round of 16, 9th to 24th play the play-off round.", "Places 19–36 are in the comments 👇", "", "Which English club goes furthest this season?"]
    else:
        if m:
            r = next((r for r in rows if r["tid"] == club["tid"]), None); lose = m["a"] if club["name"] == m["h"] else m["h"]
            out.append(f"🔥 {club['name']} beat {lose} {max(m['hs'], m['as_'])}-{min(m['hs'], m['as_'])}" if m["hs"] != m["as_"] else f"🤝 {line(m)}")
            if r: out[-1] += f" and are {nth(r['pos'])} on {r['pts']} points" if m["hs"] != m["as_"] else f": {club['name']} are {nth(r['pos'])} on {r['pts']} points"
            if lg == CH and (m.get("hg") or m.get("ag")): out.append("⚽ " + "; ".join(g for g in (m.get("hg"), m.get("ag")) if g))
            rest = [x for x in ms if x is not m]
            if rest: out += ["", "Other results:"] + [f"• {line(x)}" + (f" ({'; '.join(g for g in (x.get('hg'), x.get('ag')) if g)})" if lg == CH and (x.get("hg") or x.get("ag")) else "") for x in rest[:11]]
            out.append("")
        out += [f"📊 Updated {NAME[lg]} table", f"1️⃣ {N(r0)} – {r0['pts']} pts", f"2️⃣ {N(r1)} – {r1['pts']} pts", f"3️⃣ {N(rows[2])} – {rows[2]['pts']} pts", "",
                f"{N(r0)} lead by {g} point{'s' if g != 1 else ''}." if g else f"{N(r0)} and {N(r1)} are level at the top.", ""]
        out.append("Who wins the title this season? 👇" if lg == PL else "Who is going up to the Premier League? 👇")
    return "\n".join(out + ["", TAG[lg]])


def cap_fix(lg, ms, mw, hot):
    tz = ZoneInfo(FX.TZ[lg][0]); f = lambda m: f"{m['h']} vs {m['a']} – {m['t'].astimezone(tz):%a} " + ("TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}")
    if lg == CL:
        e = [m for m in ms if m["h"] in hot or m["a"] in hot]
        out = [(f"⭐ Champions League Matchday {mw}" if mw else "⭐ Champions League this week") + (": the Premier League clubs in action" if e else ""), ""] + [f"• {f(m)}" for m in (e or ms)] + ["", f"{len(ms)} games in total."]
    else: out = [f"📅 {NAME[lg]}" + (f" Matchweek {mw}" if mw else "") + " fixtures", ""] + [f"• {f(m)}" for m in ms]
    return "\n".join(out + [f"Kick-off times in {FX.zone_label(lg, ms[0]['t'])}.", "", "Your score predictions? 👇", "", TAG[lg]])


TOP = ("Arsenal", "Manchester City", "Liverpool", "Chelsea", "Manchester United")


def cap_prog(lg, ms, mw):
    """Matchweek so far (Amisha, 2 Jan 2027): opens with a top club's result (else the first result), then the rest, then the games still to play."""
    tz = ZoneInfo(FX.TZ[lg][0]); done = [m for m in ms if m.get("score")]; left = [m for m in ms if not m.get("score")]
    done.sort(key=lambda m: (0 if {m["h"], m["a"]} & set(TOP) else 1, m["t"]))
    def res(m):
        hs, as_ = (int(x) for x in m["score"].split(" - "))
        if hs == as_: return f"🤝 {m['h']} {hs}-{as_} {m['a']}"
        w, l = (m["h"], m["a"]) if hs > as_ else (m["a"], m["h"]); return f"🔥 {w} beat {l} {max(hs, as_)}-{min(hs, as_)}"
    wk = f"Matchweek {mw}" if mw else "This matchweek"
    out = [res(done[0]), "", f"⚽ {NAME[lg]} {wk} {'so far' if left else 'results'}"]
    if done[1:]: out += ["", "Other results:"] + [f"• {m['h']} {m['score'].replace(' - ', '-')} {m['a']}" for m in done[1:]]
    if left: out += ["", "⏳ Still to play:"] + [f"• {m['h']} vs {m['a']} – {m['t'].astimezone(tz):%a} " + ("TBC" if m["tbd"] else f"{m['t'].astimezone(tz):%H:%M}") for m in left] + [f"Kick-off times in {FX.zone_label(lg, left[0]['t'])}."]
    out += ["", "Your score predictions? 👇" if left else "Which result surprised you most? 👇", "", TAG[lg]]
    return "\n".join(out)


def progress(only, dry, force=False):
    now = dt.datetime.now(UTC); ok = True
    for lg in only:
        if lg == CL: continue
        try:
            ms = FX.progress_round(lg, now)
            if not ms or not any(m.get("score") for m in ms): print(f"[{lg}] no finished games in this matchweek yet"); continue
            mw = FX.matchweek(lg, ms, progress=True)
            L = lambda n: nm(ALIAS.get(n, n), n); ms = [dict(m, h=L(m["h"]), a=L(m["a"])) for m in ms]
            k = f"progress {lg} {now.astimezone(ZoneInfo('Asia/Kathmandu')):%Y-%m-%d}" + (" again" if force else "")
            if not force and k in state(): print(f"[{lg}] {k} already posted"); continue
            ok &= publish(k, draw_fixtures(lg, ms, mw, progress=True), cap_prog(lg, ms, mw), dry)
        except Exception as e: ok = False; print(f"[{lg}] ERROR: {type(e).__name__}: {str(e)[:200]}")
    return ok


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
        git("reset", "-q", "--mixed", "origin/main"); git("add", STATE); git("commit", "-qm", f"plt: {key}")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0: return
        time.sleep(3 + 2 * i)
    print(f"WARNING: could not record {key}")


def key():
    t = os.environ.get("FB_PAGE_TOKEN_PLT", "").strip()
    if not t: return None
    try:
        with urllib.request.urlopen(f"{G}{PAGE}?" + urllib.parse.urlencode(dict(fields="access_token", access_token=t)), timeout=30) as r: return json.load(r).get("access_token") or t
    except Exception as e: print("page-key lookup:", type(e).__name__, getattr(e, "code", "")); return t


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
    os.makedirs("out", exist_ok=True); fn = "out/plt_" + re.sub(r"[^\w.]+", "_", k); im.save(fn + ".jpg", quality=95); open(fn + ".txt", "w", encoding="utf-8").write(cap); print(f"--- {k}\n{cap}\n")
    if rest is not None: rest.save(fn + "_rest.jpg", quality=95)
    if dry: return True
    t = key()
    if not t: print(f"[{k}] NOT POSTED: FB_PAGE_TOKEN_PLT is not set"); return False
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
    m, club = main_game(lg, rows, ms); print("featured:", club and club["name"], "photos:", len(photos(club["name"])) if club else 0)
    return publish(k, draw_table(lg, rows, club, res=None), cap_table(lg, rows, ms, m, club, ()), dry)


def upcoming(lg, now):
    """Games of the next days that have not started (used so the Champions League table waits for the last day of the week)."""
    return [m for m in FX.fixtures(lg, now)] if lg != CL else [m for m in FX.fixtures(CL, now) if m["t"] - now < dt.timedelta(days=2)]


def due(lg, now):
    st = state(); posted = {k.split(" ")[2] for k in st if k.startswith(f"table {lg} ")}
    days = MD.ready_days(lg, MD.fetch_events(lg, now), now, posted)
    if days and lg == CL and (now >= FX.KO_FROM or upcoming(CL, now)): return None
    return days[-1] if days else None


def tables(now, only, dry, early=False, again=False):
    """early=True: before 4:15 am Nepal only the Premier League goes out."""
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
    playing = {lg: sum(e["competitions"][0]["status"]["type"]["state"] in ("in", "pre") and e["date"][:10] == d for e in MD.fetch_events(lg, now)) for lg in (PL, CH)}
    for lg in (CL, CH, PL):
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
    for lg in (CL, CH, PL):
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
    fixtures([PL, CH], True, True)
    try:   # next Champions League week, however far away it is
        for k in range(40):
            t = now + dt.timedelta(days=k); ms = FX.fixtures(CL, t)
            if ms and ms[0]["t"] - t < dt.timedelta(days=2): break
        real = FX.fixtures; FX.fixtures = lambda lg, n, *a: ms; fixtures([CL], True, True); FX.fixtures = real
    except Exception: import traceback; traceback.print_exc()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tables", "night", "check", "fixtures", "fixtures10", "demo", "key", "showcase", "progress"]); ap.add_argument("--only", default=",".join(ORDER)); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(); only = [x for x in a.only.split(",") if x in ORDER]; now = dt.datetime.now(UTC)
    if a.mode == "demo": demo(now); ok = True
    elif a.mode == "key":
        raw = os.environ.get("FB_PAGE_TOKEN_PLT", "").strip(); t = key(); ok = bool(t); print("saved key length:", len(raw))
        for lab, tok in (("saved key", raw), ("page key used for posting", t)):
            try:   # kind, expiry and permissions only - the key is never printed
                with urllib.request.urlopen(G + "debug_token?" + urllib.parse.urlencode(dict(input_token=tok, access_token=raw)), timeout=30) as r: x = json.load(r)["data"]
                e = x.get("expires_at", 0); print(f"{lab}: {x.get('type')}, valid {x.get('is_valid')}, for this page {x.get('profile_id') == PAGE}, expires {'never' if not e else dt.datetime.fromtimestamp(e, UTC).date()}, permissions {sorted(x.get('scopes') or [])}")
            except Exception as e: print(lab, "check:", why(e))
        try:
            with urllib.request.urlopen(f"{G}{PAGE}?" + urllib.parse.urlencode(dict(fields="name", access_token=t)), timeout=30) as r: print("key works for:", json.load(r)["name"])
        except Exception as e: ok = False; print("key does not work:", why(e) if t else "not set")
    else: ok = {"tables": lambda: tables(now, only, a.dry_run, again=a.force), "night": lambda: night(only, a.dry_run), "check": lambda: check(only, a.dry_run), "showcase": lambda: showcase(now, a.dry_run), "fixtures": lambda: fixtures(only, a.dry_run, a.force), "fixtures10": lambda: fixtures(only, a.dry_run, wait=True), "progress": lambda: progress(only, a.dry_run, a.force)}[a.mode]()
    sys.exit(0 if ok else 1)
