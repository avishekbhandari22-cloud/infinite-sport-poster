"""Draws the STANDINGS picture (stadium template) from live table rows.

render_standings(lg, rows, fetch) -> PIL RGB image 1080x1350.
rows: list of dicts with team/full, logo (url), mp, w, d, l, gd, pts (already sorted).
fetch(url, size) -> RGBA logo image or None (supplied by standings_post.py).
Nothing here is pre-made: the picture is drawn at post time, so it always matches the live table.

Layout (Nov 2026): compact one-line header (emblem far left, league name on one line),
STANDINGS ribbon right under it, table fills everything down to a 40 px bottom strip
(small legend left, follow line right). Row height grows when a league has fewer teams.
"""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "fonts") + os.sep
W, H = 1080, 1350
GOLD = (255, 214, 0); WHITE = (255, 255, 255)
STRIP = 40  # bottom strip height
BRAND = None  # league_pages.py: footer text instead of the Infinite Sport mark


def F(w, s): return ImageFont.truetype(FD + "BarlowCondensed-" + w + ".ttf", s)
def PF(s): return ImageFont.truetype(FD + "Poppins-Bold.ttf", s)


STYLE = {
    "eng.1": dict(lines=["Premier", "League"], zones=dict(ucl=4, uel=5, conf=0, po=None, rel=18), emblem=23),
    "esp.1": dict(lines=["La Liga"], zones=dict(ucl=4, uel=5, conf=6, po=None, rel=18), emblem=15),
    "ita.1": dict(lines=["Serie A"], zones=dict(ucl=4, uel=6, conf=0, po=None, rel=18), emblem=12),
    "ger.1": dict(lines=["Bundesliga"], zones=dict(ucl=4, uel=5, conf=6, po=16, rel=17), emblem=10),
    "fra.1": dict(lines=["Ligue 1"], zones=dict(ucl=4, uel=6, conf=0, po=16, rel=17), emblem=9),
    "ksa.1": dict(lines=["Saudi Pro", "League"], zones=dict(ucl=0, uel=0, conf=0, po=None, rel=16), emblem=2488),
    "tur.1": dict(lines=["Süper Lig"], zones=dict(ucl=2, uel=3, conf=4, po=None, rel=16), emblem=18),
    "ned.1": dict(lines=["Eredivisie"], zones=dict(ucl=2, uel=3, conf=0, po=16, rel=17), emblem=11),
    "por.1": dict(lines=["Liga Portugal"], zones=dict(ucl=3, uel=4, conf=5, po=16, rel=17), emblem=14),
    "usa.1": dict(lines=["MLS", "Eastern"], zones=dict(ucl=7, uel=9, conf=0, po=None, rel=None),
                  labels=dict(ucl="Playoffs", uel="Play-in"), emblem=19),
    # cups (posted by cups.py)
    "uefa.champions": dict(lines=["Champions", "League"], zones=dict(ucl=8, uel=24, conf=0, po=None, rel=25),
                           labels=dict(ucl="Round of 16", uel="Knockout play-off", rel="Eliminated"), emblem=2),
    "uefa.europa": dict(lines=["Europa", "League"], zones=dict(ucl=8, uel=24, conf=0, po=None, rel=25),
                        labels=dict(ucl="Round of 16", uel="Knockout play-off", rel="Eliminated"), emblem=2310),
    "uefa.europa.conf": dict(lines=["Conference", "League"], zones=dict(ucl=8, uel=24, conf=0, po=None, rel=25),
                             labels=dict(ucl="Round of 16", uel="Knockout play-off", rel="Eliminated"), emblem=20296),
    "afc.champions": dict(lines=["AFC Champions", "League Elite"], zones=dict(ucl=8, uel=0, conf=0, po=None, rel=None),
                          labels=dict(ucl="Round of 16"), emblem=2283),
}
ALIAS = {"Internazionale": "Inter", "Inter Milan": "Inter", "AS Roma": "Roma", "Stade Rennais": "Rennes",
         "AS Monaco": "Monaco", "AJ Auxerre": "Auxerre", "Le Havre AC": "Le Havre", "Milan": "AC Milan"}
LEAGUE_LOGO = "https://a.espncdn.com/i/leaguelogos/soccer/500/{id}.png"


def grad(c1, c2, t): return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


_BG = None
def background():
    global _BG
    if _BG is not None:
        return _BG.copy()
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        c = grad((10, 8, 64), (64, 26, 160), min(1, k / 0.30)) if k < 0.30 else grad((64, 26, 160), (16, 8, 56), min(1, (k - 0.30) / 0.5))
        d.line([(0, y), (W, y)], fill=c)
    rays = Image.new("RGB", (W, H)); rd = ImageDraw.Draw(rays)
    for lx, ly in [(70, 30), (1010, 30)]:
        for ang in range(-8, 60, 9):
            a = math.radians(80 + ang * (1 if lx < 500 else -1) * 0.9)
            rd.polygon([(lx, ly),
                        (lx + math.cos(a - 0.05) * 1000 * (1 if lx < 500 else -1), ly + abs(math.sin(a - 0.05)) * 1000),
                        (lx + math.cos(a + 0.05) * 1000 * (1 if lx < 500 else -1), ly + abs(math.sin(a + 0.05)) * 1000)], fill=(34, 26, 80))
    im = ImageChops.add(im, rays.filter(ImageFilter.GaussianBlur(10)))
    _BG = im
    return im.copy()


def infinity(d, cx, cy, r, col, w):
    pts = []
    for i in range(0, 361, 3):
        t = math.radians(i); s = 1 + math.sin(t) ** 2
        pts.append((cx + r * 1.6 * math.cos(t) / s, cy + r * 1.6 * math.sin(t) * math.cos(t) / s))
    d.line(pts, fill=col, width=w, joint="curve")


def ball(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 255), outline=(40, 20, 90), width=4)
    d.ellipse([cx - r * 0.32, cy - r * 0.32, cx + r * 0.32, cy + r * 0.32], fill=(30, 20, 60))


def trim(e):
    """Crop transparent / plain-white margins so a logo sits centred in its circle."""
    e = e.convert("RGBA")
    a = e.getchannel("A")
    if a.getextrema()[0] > 240:  # opaque picture: treat near-white as background
        px = e.convert("RGB").point(lambda v: 255 if v < 238 else 0).convert("L")
        bb = px.getbbox()
    else:
        bb = a.point(lambda v: 255 if v > 12 else 0).getbbox()
    return e.crop(bb) if bb else e


def put_logo(im, cx, cy, r, logo, box, outline=2):
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255), outline=(170, 120, 255), width=outline)
    if logo is None:
        return False
    e = trim(logo)
    k = min(box / e.width, box / e.height)
    e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
    im.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))
    return True


def initials(d, cx, cy, name, size):
    t = "".join(w[0] for w in name.replace("-", " ").split()[:2]).upper() or "?"
    d.text((cx, cy), t, font=F("ExtraBold", int(size * 0.7)), fill=(40, 20, 90), anchor="mm")



HERO_B = 556  # table starts below the match banner


def short_name(n):
    t = (n or "").replace(".", ". ").split()
    t = [x for x in " ".join(t).split()]
    if not t: return ""
    if t[-1].lower().rstrip(".") in ("jr", "junior", "j\u00fanior"):
        return ("Vini" if t[0].lower().startswith("vin") else t[0]) + " Jr."
    if len(t) >= 3 and t[-2].lower() in ("van", "de", "da", "di", "dos", "del", "von", "ter", "ten", "el", "al", "le", "la"):
        return " ".join(t[-2:])
    return t[-1]


def scorer_lines(goals, tid, hid, aid):
    """goals: dicts with tid, player, own, pen, minute -> up to 4 'Name 12' 67'' lines for the team that scored."""
    by = {}
    for g in goals:
        t = str(g.get("tid", ""))
        if g.get("own"):  # an own goal counts for the other side
            t = aid if t == hid else hid
        if t != tid: continue
        nm = short_name(g.get("player", "")) or "Own goal"
        m = (g.get("minute") or "").replace("\u2019", "'")
        tag = (" (OG)" if g.get("own") else "") + (" (P)" if g.get("pen") else "")
        by.setdefault(nm, []).append(m + tag if m else tag.strip())
    return [f"{nm} " + ", ".join(x for x in ms if x) for nm, ms in by.items()][:4]


def hero_bg(im, fetch):
    """Champions League look for the match banner: electric-blue night sky, light rays, bokeh, big faint star-ball badge, gold corner flashes."""
    import random
    Hh = HERO_B + 6
    lay = Image.new("RGBA", (W, Hh), (0, 0, 0, 255)); ld = ImageDraw.Draw(lay)
    for y in range(Hh):
        k = y / Hh
        c = grad((6, 14, 76), (24, 66, 196), k / 0.55) if k < 0.55 else grad((24, 66, 196), (8, 18, 92), (k - 0.55) / 0.45)
        ld.line([(0, y), (W, y)], fill=c + (255,))
    ry = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); rd = ImageDraw.Draw(ry)
    for x0, xs in ((90, (-420, -160, 120, 380)), (990, (-380, -120, 160, 420))):
        for dx in xs:
            rd.polygon([(x0, 0), (x0 + dx - 45, Hh), (x0 + dx + 45, Hh)], fill=(120, 170, 255, 34))
    lay.alpha_composite(ry.filter(ImageFilter.GaussianBlur(14)))
    bk = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); bd = ImageDraw.Draw(bk); rnd = random.Random(7)
    for _ in range(34):
        x, y, r = rnd.randint(0, W), rnd.randint(0, Hh), rnd.randint(5, 22)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=(170, 210, 255, rnd.randint(25, 70)))
    lay.alpha_composite(bk.filter(ImageFilter.GaussianBlur(3)))
    big = fetch(LEAGUE_LOGO.format(id=2), 600) if fetch else None
    bl = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    if big is not None:
        e = trim(big).convert("RGBA"); e = e.crop((0, 0, e.width, int(e.height * 0.66)))  # the star-ball only, not the wording
        k = 440 / max(e.width, e.height)
        e = e.resize((int(e.width * k), int(e.height * k)), Image.LANCZOS)
        a = e.getchannel("A").point(lambda v: int(v * 0.20))
        e = Image.new("RGBA", e.size, (190, 215, 255, 0)); e.putalpha(a)  # light-blue ghost, not the dark original
        bl.alpha_composite(e, (W // 2 - e.width // 2, 240 - e.height // 2))
    else:
        bdr = ImageDraw.Draw(bl)
        for r, wd in ((250, 10), (200, 4), (120, 6)):
            bdr.ellipse([W // 2 - r, 262 - r, W // 2 + r, 262 + r], outline=(200, 225, 255, 70), width=wd)
    lay.alpha_composite(bl)
    gl = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    gd.polygon([(0, 480), (90, 480), (0, 545)], fill=GOLD + (235,)); gd.polygon([(W, 480), (W - 90, 545), (W, 545)], fill=GOLD + (235,))
    lay.alpha_composite(gl)
    im.alpha_composite(lay, (0, 0))


def draw_hero(im, hero, fetch):
    """Match banner for the table post: both badges, big score, FULL TIME pill, scorers under each side."""
    hero_bg(im, fetch)
    d = ImageDraw.Draw(im)
    # brand row
    ecx, ecy, er = 70, 56, 38
    elogo = fetch(LEAGUE_LOGO.format(id=2), 300) if fetch else None
    if elogo is not None: put_logo(im, ecx, ecy, er, elogo, 58, 3)
    else: d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er], fill=WHITE); ball(d, ecx, ecy, 26)
    d = ImageDraw.Draw(im)
    d.line([(124, 22), (124, 90)], fill=WHITE, width=4)
    d.text((146, 58), "Champions League", font=PF(50), fill=WHITE, anchor="lm")
    if BRAND is None:
        infinity(d, 880, 56, 18, GOLD, 6)
        d.text((914, 42), "INFINITE", font=F("ExtraBold", 28), fill=WHITE, anchor="lm"); d.text((914, 70), "SPORT", font=F("ExtraBold", 28), fill=GOLD, anchor="lm")
    # badges + score
    lcx, rcx, cy, R = 190, 890, 232, 92
    for cx, key in ((lcx, "hlogo"), (rcx, "alogo")):
        lg_ = fetch(hero.get(key), 300) if (fetch and hero.get(key)) else None
        put_logo(im, cx, cy, R, lg_, R * 1.5, 4)
    d = ImageDraw.Draw(im)
    for cx, key, nm in ((lcx, "hlogo", hero["home"]), (rcx, "alogo", hero["away"])):
        if not hero.get(key) or fetch is None or fetch(hero.get(key), 300) is None:
            initials(d, cx, cy, nm, R * 1.5)
    sc = f"{hero['hs']} - {hero['as_']}"
    d.text((W // 2, cy - 4), sc, font=F("ExtraBold", 170), fill=WHITE, anchor="mm", stroke_width=3, stroke_fill=(20, 10, 70))
    # FULL TIME pill
    d.rounded_rectangle([W // 2 - 110, cy + 72, W // 2 + 110, cy + 122], 25, fill=GOLD)
    d.text((W // 2, cy + 98), hero.get("status", "FULL TIME"), font=F("ExtraBold", 40), fill=(15, 10, 25), anchor="mm")
    # team name ribbons
    for cx, nm, col in ((lcx, hero["home"], (205, 25, 50)), (rcx, hero["away"], (30, 95, 230))):
        ry0, ry1 = 340, 392
        d.rounded_rectangle([cx - 165, ry0, cx + 165, ry1], 12, fill=col)
        sz = 46
        while d.textlength(nm, font=F("ExtraBold", sz)) > 310 and sz > 20: sz -= 2
        d.text((cx, (ry0 + ry1) // 2 + 1), nm, font=F("ExtraBold", sz), fill=WHITE, anchor="mm")
    # scorers
    for cx, lines in ((lcx, hero.get("hgoals", [])), (rcx, hero.get("agoals", []))):
        for i, t in enumerate(lines[:4]):
            sz = 32
            while d.textlength("\u26bd " + t, font=F("Bold", sz)) > 340 and sz > 16: sz -= 1
            d.text((cx, 420 + i * 32), t, font=F("Bold", sz), fill=WHITE, anchor="mm")
    d.line([(W // 2, 410), (W // 2, 520)], fill=(120, 100, 220), width=2)
    # LEAGUE TABLE ribbon
    by0, by1 = 504, 552
    for y in range(by0, by1):
        k = (y - by0) / (by1 - by0); c = grad((255, 236, 90), (240, 180, 0), k)
        d.line([(230 - 30 * k, y), (850 + 30 * k, y)], fill=c)
    d.text((W // 2, (by0 + by1) // 2 + 2), "LEAGUE TABLE", font=F("ExtraBold", 46), fill=(15, 10, 25), anchor="mm")


def render_standings(lg, rows, fetch=None, stats=None, start=1, title=None, zones=None, labels=None, hero=None):
    """start: number of the first row (19 for the second half of a 36-team table); title overrides the header text."""
    st = STYLE[lg]; z = dict(zones or st["zones"]); n = len(rows)
    names = []
    for r in rows:
        nm = r.get("full") or r["team"]
        names.append(ALIAS.get(nm, nm))
    im = background().convert("RGBA"); d = ImageDraw.Draw(im)
    if hero:
        draw_hero(im, hero, fetch); d = ImageDraw.Draw(im)
    else:
        # ---- header: emblem far left, league name on ONE line, brand mark right
        ecx, ecy, er = 86, 62, 46
        elogo = fetch(LEAGUE_LOGO.format(id=st["emblem"]), 300) if fetch else None
        if elogo is not None:
            put_logo(im, ecx, ecy, er, elogo, 70, 3)
        else:
            d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er], fill=(255, 255, 255), outline=(170, 120, 255), width=3); ball(d, ecx, ecy, 32)
        d = ImageDraw.Draw(im)
        d.line([(150, 22), (150, 102)], fill=WHITE, width=4)
        title = title or " ".join(st["lines"]); sz = 66
        while d.textlength(title, font=PF(sz)) > 640 and sz > 30: sz -= 2
        d.text((172, 66), title, font=PF(sz), fill=WHITE, anchor="lm")
        if BRAND is None:
            infinity(d, 872, 60, 20, GOLD, 6)
            d.text((910, 46), "INFINITE", font=F("ExtraBold", 30), fill=WHITE, anchor="lm"); d.text((910, 76), "SPORT", font=F("ExtraBold", 30), fill=GOLD, anchor="lm")
        # ---- STANDINGS ribbon directly under the title
        by0, by1 = 116, 168
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon([(230, by0 + 6), (850, by0 + 6), (885, by1 + 6), (195, by1 + 6)], fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); d = ImageDraw.Draw(im)
        for y in range(by0, by1):
            k = (y - by0) / (by1 - by0); c = grad((255, 236, 90), (240, 180, 0), k)
            d.line([(230 - 35 * k, y), (850 + 35 * k, y)], fill=c)
        d.text((W // 2, (by0 + by1) // 2 + 2), "STANDINGS", font=F("ExtraBold", 54), fill=(15, 10, 25), anchor="mm")
    # ---- table: fills everything down to the bottom strip
    TX0, TX1, TY0 = 30, W - 30, (HERO_B + 6 if hero else 178); HH = 46
    avail = (H - STRIP - 6) - TY0 - HH - 8; RH = avail // n; TY1 = TY0 + HH + RH * n + 8
    tb = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tb)
    td.rounded_rectangle([TX0, TY0, TX1, TY1], 18, fill=(8, 10, 30, 225), outline=(120, 90, 220, 255), width=2)
    im.alpha_composite(tb); d = ImageDraw.Draw(im)
    d.rounded_rectangle([TX0, TY0, TX1, TY0 + HH], 18, fill=(70, 30, 150)); d.rectangle([TX0, TY0 + 20, TX1, TY0 + HH], fill=(70, 30, 150))
    P0 = 962
    d.rectangle([P0, TY0, TX1 - 2, TY0 + HH], fill=(50, 20, 100))
    nsz = max(30, min(50, int(RH * 0.80))); nf = F("Bold", nsz); sf = F("Bold", nsz)
    maxw = max(d.textlength(nm, font=nf) for nm in names)
    px = int(min(640, max(480, 232 + maxw + 50))); step = (920 - px) / 4
    cols = {"pos": 82, "P": px, "W": int(px + step), "D": int(px + 2 * step), "L": int(px + 3 * step), "GD": 920, "PTS": 1003}
    NAMEMAX = px - 40 - 232
    zb = Image.new("RGBA", (W, H), (0, 0, 0, 0)); zd = ImageDraw.Draw(zb)
    for i in range(1, n, 2):
        yy = TY0 + HH + 4 + i * RH; zd.rectangle([TX0 + 4, yy + 1, P0 - 3, yy + RH - 1], fill=(160, 150, 255, 16))
    im.alpha_composite(zb); d = ImageDraw.Draw(im)
    hf = F("ExtraBold", 34)
    for k, lbl in [("pos", "#"), ("P", "P"), ("W", "W"), ("D", "D"), ("L", "L"), ("GD", "GD"), ("PTS", "PTS")]:
        d.text((cols[k], TY0 + HH // 2), lbl, font=hf, fill=GOLD if k == "PTS" else WHITE, anchor="mm")
    d.text((232, TY0 + HH // 2), "TEAM", font=hf, fill=WHITE, anchor="lm")

    def zc(p):
        if p <= z["ucl"]: return ((60, 220, 60), (0, 130, 20))
        if p <= z["uel"]: return ((60, 160, 255), (0, 80, 200))
        if p <= z.get("conf", 0): return ((175, 115, 255), (105, 45, 205))
        if z["rel"] and p >= z["rel"]: return ((255, 70, 70), (170, 0, 10))
        if z["po"] and p == z["po"]: return ((255, 170, 40), (200, 100, 0))
        return ((190, 195, 225), (110, 115, 150))

    got = 0
    lr = min(32, round(RH * 0.46))
    for i, r in enumerate(rows):
        name = names[i]; Pp, Wn, Dn, Ln, GD, PT = r["mp"], r["w"], r["d"], r["l"], r["gd"], r["pts"]
        pos = start + i; y = TY0 + HH + 4 + i * RH; cy = y + RH // 2
        bad = (z["rel"] and pos >= z["rel"]) or (z["po"] and pos == z["po"])
        if bad:
            tint = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tdd = ImageDraw.Draw(tint)
            for x in range(TX0 + 4, P0):
                a = int(120 * (1 - (x - TX0) / (P0 - TX0))); tdd.line([(x, y + 1), (x, y + RH - 2)], fill=(200, 20, 40, a) if pos >= (z["rel"] or 99) else (220, 120, 0, a))
            im.alpha_composite(tint); d = ImageDraw.Draw(im)
        if i: d.line([(TX0 + 8, y), (P0 - 4, y)], fill=(60, 55, 110), width=1)
        top, bot = zc(pos)
        for yy in range(y + 4, y + RH - 4):
            k = (yy - y) / RH; d.line([(42, yy), (122, yy)], fill=grad(top, bot, k))
        d.rounded_rectangle([42, y + 4, 122, y + RH - 5], 8, outline=(255, 255, 255), width=1)
        d.text((82, cy), str(pos), font=F("ExtraBold", min(48, RH - 10)), fill=WHITE, anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
        logo = fetch(r.get("logo"), 200) if (fetch and r.get("logo")) else None
        if put_logo(im, 180, cy, lr, logo, lr * 1.6):
            got += 1
        else:
            initials(d, 180, cy, name, lr * 1.6)
        d = ImageDraw.Draw(im)
        fsz = nf.size
        while d.textlength(name, font=F("Bold", fsz)) > NAMEMAX and fsz > 14: fsz -= 1
        d.text((232, cy), name, font=F("Bold", fsz), fill=WHITE, anchor="lm")
        for k, v in [("P", Pp), ("W", Wn), ("D", Dn), ("L", Ln)]: d.text((cols[k], cy), str(v), font=sf, fill=WHITE, anchor="mm")
        d.text((cols["GD"], cy), f"{GD:+d}" if GD else "0", font=sf, fill=(60, 230, 60) if GD > 0 else ((255, 60, 60) if GD < 0 else WHITE), anchor="mm")
        for yy in range(y + 4, y + RH - 4):
            k = (yy - y) / RH; d.line([(970, yy), (1038, yy)], fill=grad((255, 236, 60), (240, 190, 0), k))
        d.rounded_rectangle([970, y + 4, 1038, y + RH - 5], 8, outline=(255, 250, 200), width=1)
        d.text((1004, cy), str(PT), font=F("ExtraBold", min(48, RH - 8)), fill=(15, 10, 25), anchor="mm")
    if stats is not None:
        stats["logos"] = got; stats["rows"] = n
    # ---- bottom strip (40 px): small legend left, follow line right
    lb = dict(st.get("labels", {}), **(labels or {})); items = []
    if z["ucl"] > 0 and start <= z["ucl"]: items.append(((60, 220, 60), lb.get("ucl", "Champions League")))
    if z["uel"] > z["ucl"] and start + n - 1 > z["ucl"] and start <= z["uel"]: items.append(((60, 160, 255), lb.get("uel", "Europa League")))
    if z.get("conf", 0) > z["uel"]: items.append(((175, 115, 255), "Conference League"))
    if z["po"]: items.append(((255, 170, 40), "Relegation play-off"))
    if z["rel"] and start + n - 1 >= z["rel"]: items.append(((255, 70, 70), lb.get("rel", "Relegation")))
    fy0 = H - STRIP; fcy = fy0 + STRIP // 2
    d.rectangle([0, fy0, W, H], fill=(90, 30, 200))
    ft = BRAND or "FOLLOW INFINITE SPORT FOR MORE UPDATES"
    lsz = 22
    while True:
        lf = F("Bold", lsz)
        tot = sum(22 + d.textlength(t, font=lf) for _, t in items) + 16 * max(0, len(items) - 1)
        if tot + d.textlength(ft, font=lf) + 80 <= W or lsz <= 15: break
        lsz -= 1
    x = 28
    for c, t in items:
        d.ellipse([x, fcy - 7, x + 14, fcy + 7], fill=c); d.text((x + 20, fcy), t, font=lf, fill=WHITE, anchor="lm")
        x += 22 + d.textlength(t, font=lf) + 16
    d.text((W - 28, fcy), ft, font=lf, fill=WHITE, anchor="rm")
    return im.convert("RGB")
