"""Futbol Arena (facebook.com/futbolarena.tables) picture - Dec 2026.
Look modelled on the "match result + league table" graphic Amisha sent: deep-blue stadium night, the day's top
match on top (crests, big score, FULL TIME, scorers), then a framed LEAGUE TABLE (# / crest / team / P W D L / PTS).
No other page's logo on it: only a small Futbol Arena mark top right.
render_fa(lg, rows, match, fetch, mw, start=1, n=10) -> RGB 2160x2700 (layout in 1080x1350 units, drawn at 2x).
render_fa_rest(lg, rows, fetch, start, mw) -> the remaining places (for the comment)."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import poster as P

K = 2
W, H = 1080, 1350
def s(v): return int(round(v * K))
def FT(name, size): return P.F(name, max(6, s(size)))

BLACK = "InterDisplay-Black.otf"; COND = "BarlowCondensed-ExtraBold.ttf"; CONDB = "BarlowCondensed-Bold.ttf"; POP = "Poppins-Bold.ttf"
GOLD = (255, 214, 64); WHITE = (255, 255, 255); SILVER = (214, 222, 240)
NAVY = (8, 20, 74); ROW = (14, 32, 104); ROW2 = (10, 25, 86); HEAD = (22, 52, 150); HI = (34, 76, 190)
PTS = (255, 222, 0)   # bright yellow points, like the reference
HOME_C = (196, 22, 52); AWAY_C = (34, 110, 230)

NAME = {"eng.1": "PREMIER LEAGUE", "esp.1": "LALIGA", "ita.1": "SERIE A", "ger.1": "BUNDESLIGA", "fra.1": "LIGUE 1",
        "ksa.1": "SAUDI PRO LEAGUE", "tur.1": "SÜPER LIG", "uefa.champions": "UEFA CHAMPIONS LEAGUE",
        "uefa.europa": "UEFA EUROPA LEAGUE", "uefa.europa.conf": "UEFA CONFERENCE LEAGUE"}
# per-league glow colour so the pages don't all look the same
GLOW = {"eng.1": (120, 60, 220), "esp.1": (230, 70, 90), "ita.1": (40, 140, 255), "ger.1": (235, 50, 50),
        "fra.1": (60, 120, 255), "ksa.1": (40, 190, 120), "tur.1": (255, 90, 40), "uefa.champions": (60, 120, 255),
        "uefa.europa": (255, 140, 30), "uefa.europa.conf": (40, 200, 120)}
ZONES = {"eng.1": (4, 5, 3), "esp.1": (4, 5, 3), "ita.1": (4, 5, 3), "ger.1": (4, 5, 3), "fra.1": (3, 4, 2),
         "ksa.1": (3, 0, 3), "tur.1": (2, 3, 3), "uefa.champions": (8, 24, 0), "uefa.europa": (8, 24, 0), "uefa.europa.conf": (8, 24, 0)}


def _bg(lg):
    im = Image.new("RGB", (s(W), s(H)))
    d = ImageDraw.Draw(im)
    for y in range(s(H)):
        t = y / s(H)
        d.line([(0, y), (s(W), y)], fill=(int(6 + 10 * t), int(16 + 18 * t), int(70 + 50 * (1 - abs(t - .45) * 1.6))))
    gl = GLOW.get(lg, (60, 120, 255))
    lay = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); ld = ImageDraw.Draw(lay)
    # stadium light beams from the top corners
    for cx, sgn in ((s(-60), 1), (s(W + 60), -1)):
        for k in range(5):
            a = math.radians(58 + k * 7); ln = s(1500)
            x2 = cx + sgn * ln * math.cos(a); y2 = ln * math.sin(a)
            ld.polygon([(cx, s(40)), (x2 - s(40), y2), (x2 + s(40), y2)], fill=(28, 44, 95))
    # crowd bokeh along the stands
    rnd = random.Random(7)
    for _ in range(420):
        x = rnd.randint(0, s(W)); y = rnd.randint(s(120), s(640)); r = rnd.randint(1, s(3))
        v = rnd.randint(60, 170); ld.ellipse([x - r, y - r, x + r, y + r], fill=(v // 2, v // 2 + 20, v + 40))
    # floodlights
    for x, y in ((s(70), s(90)), (s(200), s(60)), (s(880), s(60)), (s(1010), s(90))):
        ld.ellipse([x - s(26), y - s(10), x + s(26), y + s(10)], fill=(255, 255, 255))
    lay = lay.filter(ImageFilter.GaussianBlur(s(8)))
    im = ImageChops.add(im, lay)
    # coloured glow behind the score and side arcs (like the reference's pink/blue light)
    g = Image.new("RGB", (s(W) // 4, s(H) // 4), (0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.ellipse([s(300) // 4, s(150) // 4, s(780) // 4, s(520) // 4], fill=tuple(int(c * .55) for c in gl))
    gd.ellipse([-s(160) // 4, s(560) // 4, s(120) // 4, s(1050) // 4], fill=tuple(int(c * .7) for c in gl))
    gd.ellipse([s(960) // 4, s(560) // 4, s(1240) // 4, s(1050) // 4], fill=tuple(int(c * .7) for c in gl))
    g = g.filter(ImageFilter.GaussianBlur(s(60) // 4)).resize((s(W), s(H)), Image.BILINEAR)
    im = ImageChops.add(im, g)
    # pitch glow at the bottom
    p = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); pd = ImageDraw.Draw(p)
    pd.ellipse([-s(200), s(1270), s(W + 200), s(1560)], fill=(20, 110, 40))
    im = ImageChops.add(im, p.filter(ImageFilter.GaussianBlur(s(40))))
    return im.convert("RGBA")


def _shadow_text(im, xy, txt, f, fill, anchor="mm", sh=6, blur=6, grad=None):
    x, y = xy
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).text((x, y + s(sh)), txt, font=f, anchor=anchor, fill=200)
    im.paste((0, 0, 20), (0, 0), m.filter(ImageFilter.GaussianBlur(s(blur))))
    if grad:  # vertical silver gradient fill (the big score)
        tm = Image.new("L", im.size, 0); ImageDraw.Draw(tm).text((x, y), txt, font=f, anchor=anchor, fill=255)
        bb = tm.getbbox() or (0, 0, 1, 1)
        gi = Image.new("RGB", im.size, grad[1]); gd = ImageDraw.Draw(gi)
        for yy in range(bb[1], bb[3]):
            t = (yy - bb[1]) / max(1, bb[3] - bb[1])
            c = tuple(int(grad[0][i] * (1 - t) + grad[1][i] * t) for i in range(3)) if t < .55 else tuple(int(grad[1][i] * (1 - (t - .55)) + grad[0][i] * (t - .55)) for i in range(3))
            gd.line([(bb[0], yy), (bb[2], yy)], fill=c)
        im.paste(gi, (0, 0), tm)
    else:
        ImageDraw.Draw(im).text((x, y), txt, font=f, anchor=anchor, fill=fill)


def _brush(im, cx, cy, w, h, col, label):
    """Painted name banner under each crest."""
    b = Image.new("RGBA", (s(w + 40), s(h + 20)), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    rnd = random.Random(label)
    for k in range(9):
        y0 = s(10 + k * h / 9); y1 = s(10 + (k + 1.4) * h / 9)
        x0 = s(rnd.randint(0, 26)); x1 = s(w + 40 - rnd.randint(0, 26))
        bd.rectangle([x0, y0, x1, y1], fill=col + (255,))
    b = b.filter(ImageFilter.GaussianBlur(1))
    im.alpha_composite(b, (s(cx - (w + 40) / 2), s(cy - (h + 20) / 2)))
    f = FT(POP, 34)
    while ImageDraw.Draw(im).textlength(label, font=f) > s(w - 10) and f.size > s(20):
        f = P.F(POP, f.size - 2)
    _shadow_text(im, (s(cx), s(cy + 2)), label, f, WHITE, sh=2, blur=2)


def _crest(im, fetch, url, cx, cy, size, name=""):
    lg = fetch(url, s(size)) if url else None
    if lg is None:
        lg = Image.new("RGBA", (s(size), s(size)), (0, 0, 0, 0)); d = ImageDraw.Draw(lg)
        d.ellipse([0, 0, s(size) - 1, s(size) - 1], fill=(40, 70, 160, 255), outline=WHITE, width=s(3))
        t = "".join(w[0] for w in name.split()[:2]).upper() or "?"
        d.text((s(size) / 2, s(size) / 2), t, font=FT(BLACK, size * .36), anchor="mm", fill=WHITE)
    lg = lg.convert("RGBA")
    # soft white halo so dark crests still read on navy
    a = lg.split()[3].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(s(size) * .04))
    halo = Image.new("RGBA", lg.size, (255, 255, 255, 0)); halo.putalpha(a.point(lambda v: int(v * .45)))
    x, y = s(cx) - lg.width // 2, s(cy) - lg.height // 2
    im.alpha_composite(halo, (x, y)); im.alpha_composite(lg, (x, y))


def _match(im, lg, m, fetch, mw):
    d = ImageDraw.Draw(im)
    if not m:  # no game today: big matchweek title instead
        _shadow_text(im, (s(540), s(300)), NAME.get(lg, ""), FT(BLACK, 62), WHITE)
        _shadow_text(im, (s(540), s(390)), f"MATCHWEEK {mw}", FT(COND, 78), GOLD)
        return 470
    _crest(im, fetch, m.get("hlogo"), 215, 300, 200, m["home"]); _crest(im, fetch, m.get("alogo"), 865, 300, 200, m["away"])
    _shadow_text(im, (s(540), s(308)), f"{m['hs']} - {m['as_']}", FT(BLACK, 170), WHITE, sh=10, blur=10, grad=((255, 255, 255), (150, 160, 185)))
    # FULL TIME plate
    pl = Image.new("RGBA", (s(270), s(62)), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
    pd.polygon([(s(20), 0), (s(250), 0), (s(270), s(62)), (0, s(62))], fill=(236, 240, 248, 255))
    pd.line([(s(22), s(4)), (s(248), s(4))], fill=(255, 255, 255, 255), width=s(3))
    im.alpha_composite(pl, (s(540 - 135), s(420)))
    d.text((s(540), s(452)), "FULL TIME", font=FT(POP, 34), anchor="mm", fill=(12, 22, 60))
    _brush(im, 215, 452, 300, 62, HOME_C, m["home"]); _brush(im, 865, 452, 300, 62, AWAY_C, m["away"])
    # scorers
    sc = {m["hid"]: [], m["aid"]: []}
    for g in m.get("goals", []):
        if not g.get("player"): continue
        side = g["tid"] if not g.get("own") else (m["aid"] if g["tid"] == m["hid"] else m["hid"])
        side = side if side in sc else (m["hid"] if g["tid"] == m["hid"] else m["aid"])
        nm = P.__dict__.get("last_name", None)
        sc.setdefault(side, []).append(f"{_short(g['player'])}{' (OG)' if g.get('own') else ' (P)' if g.get('pen') else ''} {g.get('minute', '')}".strip())
    f = FT(POP, 27); y0 = 512
    hl, al = sc[m["hid"]][:4], sc[m["aid"]][:4]
    for i, t in enumerate(hl): _shadow_text(im, (s(498), s(y0 + i * 36)), t, f, WHITE, anchor="rm", sh=2, blur=2)
    for i, t in enumerate(al): _shadow_text(im, (s(582), s(y0 + i * 36)), t, f, WHITE, anchor="lm", sh=2, blur=2)
    n = max(len(hl), len(al), 1)
    d.line([(s(522), s(y0 - 20)), (s(522), s(y0 + n * 36 - 14))], fill=(200, 210, 235), width=s(2))
    d.line([(s(558), s(y0 - 20)), (s(558), s(y0 + n * 36 - 14))], fill=(200, 210, 235), width=s(2))
    _ball(im, 540, y0 + (n - 1) * 18, 13)
    return y0 + n * 36 + 6


def _short(name):
    parts = name.split()
    return name if len(parts) < 2 else f"{parts[0][0]}. {' '.join(parts[1:])}" if len(name) > 13 else name


def _ball(im, cx, cy, r):
    d = ImageDraw.Draw(im)
    d.ellipse([s(cx - r), s(cy - r), s(cx + r), s(cy + r)], fill=WHITE, outline=(20, 30, 70), width=s(1.5))
    pts = [(s(cx + r * .45 * math.cos(-math.pi / 2 + k * 2 * math.pi / 5)), s(cy + r * .45 * math.sin(-math.pi / 2 + k * 2 * math.pi / 5))) for k in range(5)]
    d.polygon(pts, fill=(20, 30, 70))


def _mark(im):
    """Futbol Arena mark, top right (in place of the other page's logo)."""
    d = ImageDraw.Draw(im)
    _ball(im, 905, 52, 20)
    _shadow_text(im, (s(935), s(46)), "FUTBOL", FT(COND, 34), WHITE, anchor="lm", sh=2, blur=2)
    _shadow_text(im, (s(935), s(76)), "ARENA", FT(COND, 26), GOLD, anchor="lm", sh=2, blur=2)


def _league_head(im, lg, y, fetch):
    """League emblem on a white badge (left), league name + LEAGUE TABLE (centre), like the reference."""
    import stadium as ST
    d = ImageDraw.Draw(im)
    em = ST.STYLE.get(lg, {}).get("emblem")
    logo = fetch(ST.LEAGUE_LOGO.format(id=em), s(84)) if (fetch and em) else None
    bx, by, br = 150, y + 26, 54
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([s(bx - br), s(by - br + 6), s(bx + br), s(by + br + 6)], fill=(0, 0, 30, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s(6))))
    d.ellipse([s(bx - br), s(by - br), s(bx + br), s(by + br)], fill=WHITE, outline=GOLD, width=s(4))
    if logo is not None:
        logo = logo.convert("RGBA"); im.alpha_composite(logo, (s(bx) - logo.width // 2, s(by) - logo.height // 2))
    else:
        _ball(im, bx, by, 34)
    _shadow_text(im, (s(560), s(y)), NAME.get(lg, ""), FT(BLACK, 46), WHITE, sh=3, blur=3)
    f = FT(COND, 46); txt = "LEAGUE TABLE" if not lg.startswith("uefa") else "LEAGUE PHASE TABLE"
    tw = d.textlength(txt, font=f) / K
    _shadow_text(im, (s(560), s(y + 52)), txt, f, PTS, sh=2, blur=2)
    for x0, x1 in ((560 - tw / 2 - 80, 560 - tw / 2 - 18), (560 + tw / 2 + 18, 560 + tw / 2 + 80)):
        d.line([(s(x0), s(y + 54)), (s(x1), s(y + 54))], fill=PTS, width=s(4))


def _table(im, lg, rows, fetch, top, bottom, start=1):
    """Bright, crisp table (Dec 15: Amisha wanted it clear and in front, not dark/pushed back)."""
    d = ImageDraw.Draw(im)
    x0, x1 = 40, 1040
    # strong outer glow so the table sits IN FRONT of the background
    fr = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle([s(x0 - 10), s(top - 10), s(x1 + 10), s(bottom + 10)], radius=s(30), fill=(0, 0, 25, 200))
    im.alpha_composite(fr.filter(ImageFilter.GaussianBlur(s(14))))
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle([s(x0 - 4), s(top - 4), s(x1 + 4), s(bottom + 4)], radius=s(28), outline=(110, 170, 255, 255), width=s(5))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(s(6))))
    pan = Image.new("RGB", (s(x1 - x0), s(bottom - top))); pd = ImageDraw.Draw(pan)
    for yy in range(pan.height):
        t = yy / pan.height; pd.line([(0, yy), (pan.width, yy)], fill=(int(20 - 6 * t), int(44 - 12 * t), int(140 - 30 * t)))
    m = Image.new("L", pan.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pan.width - 1, pan.height - 1], radius=s(24), fill=255)
    im.paste(pan, (s(x0), s(top)), m)
    d.rounded_rectangle([s(x0), s(top), s(x1), s(bottom)], radius=s(24), outline=(150, 195, 255), width=s(3))
    _league_head(im, lg, top + 44, fetch)
    hy = top + 128
    d.rectangle([s(x0 + 3), s(hy), s(x1 - 3), s(hy + 56)], fill=(30, 70, 190))
    d.line([(s(x0 + 3), s(hy + 56)), (s(x1 - 3), s(hy + 56))], fill=(150, 195, 255), width=s(2))
    cols = {"#": 92, "P": 600, "W": 692, "D": 782, "L": 870, "PTS": 968}
    fh = FT(POP, 31)
    for k, x in cols.items(): d.text((s(x), s(hy + 30)), k, font=fh, anchor="mm", fill=WHITE)
    d.text((s(240), s(hy + 30)), "TEAM", font=fh, anchor="lm", fill=WHITE)
    ry = hy + 58; rh = (bottom - 6 - ry) / max(1, len(rows))
    ucl, uel, rel = ZONES.get(lg, (0, 0, 0))
    fn = FT(POP, min(40, rh * .56)); fnum = FT(POP, min(42, rh * .6)); fpts = FT(BLACK, min(46, rh * .64))
    for i, r in enumerate(rows):
        y = ry + i * rh; cy = y + rh / 2; pos = r["pos"]
        if pos == 1:
            hl = Image.new("RGB", (s(x1 - x0 - 6), s(rh - 2))); hd = ImageDraw.Draw(hl)
            for xx in range(hl.width):
                t = xx / hl.width; hd.line([(xx, 0), (xx, hl.height)], fill=(int(50 + 10 * t), int(105 - 20 * t), int(235 - 30 * t)))
            im.paste(hl, (s(x0 + 3), s(y)))
        else:
            d.rectangle([s(x0 + 3), s(y), s(x1 - 3), s(y + rh - 2)], fill=(24, 52, 150) if i % 2 == 0 else (18, 42, 128))
        d.line([(s(x0 + 3), s(y + rh - 1)), (s(x1 - 3), s(y + rh - 1))], fill=(70, 115, 215), width=s(1.5))
        z = (0, 210, 120) if ucl and pos <= ucl else (255, 150, 40) if uel and pos <= uel else (235, 55, 65) if rel and pos > r.get("total", 99) - rel else None
        if z: d.rectangle([s(x0 + 3), s(y), s(x0 + 10), s(y + rh - 2)], fill=z)
        d.text((s(cols["#"]), s(cy)), str(pos), font=fnum, anchor="mm", fill=WHITE)
        _crest(im, fetch, r.get("logo"), 180, cy, min(60, rh * .84), r["team"])
        name = r["team"]; f = fn
        while d.textlength(name, font=f) > s(330) and f.size > s(18): f = P.F(POP, f.size - 2)
        _shadow_text(im, (s(240), s(cy)), name, f, WHITE, anchor="lm", sh=1.5, blur=1.5)
        for k, v in (("P", r["mp"]), ("W", r["w"]), ("D", r["d"]), ("L", r["l"])):
            d.text((s(cols[k]), s(cy)), str(v), font=fnum, anchor="mm", fill=WHITE)
        _shadow_text(im, (s(cols["PTS"]), s(cy)), str(r["pts"]), fpts, PTS, sh=1.5, blur=1.5)


def render_fa(lg, rows, match, fetch, mw, n=10):
    for r in rows: r["total"] = len(rows)
    im = _bg(lg)
    _mark(im)
    top = _match(im, lg, match, fetch, mw) + 26
    _table(im, lg, rows[:n], fetch, max(top, 590), 1326)
    return im.convert("RGB")


def render_fa_rest(lg, rows, fetch, start, mw):
    """Places start..end (for the pinned comment), same look, table only."""
    for r in rows: r["total"] = len(rows)
    im = _bg(lg); _mark(im)
    _shadow_text(im, (s(540), s(150)), f"PLACES {start}-{len(rows)}", FT(COND, 70), GOLD)
    _table(im, lg, rows[start - 1:], fetch, 220, 1326, start)
    return im.convert("RGB")
