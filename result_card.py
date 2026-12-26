"""Full-time score + league table TOP 10 picture (Dec 2026, Amisha's "match result + table" format).

render_card(theme, lg, m, rows, fetch, matchweek) -> RGB 2160x2700 (drawn at 2x, layout in 1080x1350 units)
  theme: "is" = Infinite Sport (league colours: Süper Lig orange, Serie A blue), "sp" = Sports Premier (black + gold)
  m: dict(home, away, hs, as_, hlogo, alogo, hcol, acol, hgoals=[str], agoals=[str], hid, aid)
  rows: live table rows (sorted), each with team, logo, mp, gd, pts, tid
Every number on the picture comes from the live data passed in; nothing is pre-made.
"""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "fonts") + os.sep
W, H = 1080, 1350
K = 2
MARK = True  # Infinite Sport mark top-right; league_pages.py turns it off for the league pages
WHITE = (255, 255, 255)
LEAGUE_LOGO = "https://a.espncdn.com/i/leaguelogos/soccer/500/{id}.png"

TR = {"Fenerbahce": "Fenerbahçe", "Kasimpasa": "Kasımpaşa", "Besiktas": "Beşiktaş", "Basaksehir": "Başakşehir",
      "Istanbul Basaksehir": "Başakşehir", "Goztepe": "Göztepe", "Caykur Rizespor": "Çaykur Rizespor", "Rizespor": "Rizespor",
      "Genclerbirligi": "Gençlerbirliği", "Genclerbirli": "Gençlerbirliği", "Istanbul BB": "Başakşehir", "Fatih Karagumruk": "Karagümrük", "Karagumruk": "Karagümrük", "Eyupspor": "Eyüpspor",
      "Amed SFK": "Amedspor", "Amedspor": "Amedspor", "Gaziantep FK": "Gaziantep", "Kayserispor": "Kayserispor"}
IT = {"Internazionale": "Inter", "Inter Milan": "Inter", "AS Roma": "Roma", "Milan": "Milan", "AC Milan": "Milan",
      "Hellas Verona": "Verona"}

LEAGUE = {
    "tur.1": dict(name="SÜPER LİG", full="TRENDYOL SÜPER LİG", emblem=18),
    "ita.1": dict(name="SERIE A", full="SERIE A", emblem=12),
    "eng.1": dict(name="PREMIER LEAGUE", full="PREMIER LEAGUE", emblem=23),
    "ger.1": dict(name="BUNDESLIGA", full="BUNDESLIGA", emblem=10),
    "esp.1": dict(name="LALIGA", full="LALIGA EA SPORTS", emblem=15),
    "ksa.1": dict(name="SAUDI PRO LEAGUE", full="ROSHN SAUDI LEAGUE", emblem=2488),
    "fra.1": dict(name="LIGUE 1", full="LIGUE 1 McDONALD'S", emblem=9),
    "ned.1": dict(name="EREDIVISIE", full="VriendenLoterij EREDIVISIE", emblem=11),
}
EN = {"Tottenham Hotspur": "Tottenham", "Manchester United": "Man United", "Manchester City": "Man City",
      "Wolverhampton Wanderers": "Wolves", "Brighton & Hove Albion": "Brighton", "Nottingham Forest": "Nott'm Forest",
      "AFC Bournemouth": "Bournemouth", "West Ham United": "West Ham", "Newcastle United": "Newcastle"}
DE = {"Borussia Dortmund": "Dortmund", "Bayern Munich": "Bayern", "Bayer Leverkusen": "Leverkusen",
      "Eintracht Frankfurt": "Frankfurt", "Borussia Mönchengladbach": "Gladbach", "Borussia Monchengladbach": "Gladbach",
      "VfB Stuttgart": "Stuttgart", "SC Freiburg": "Freiburg", "FC Cologne": "Köln", "Hamburg SV": "Hamburg"}
# flag colours for the sweep at the bottom of Infinite Sport cards
FLAG = {"ita.1": [(0, 146, 70), (255, 255, 255), (206, 43, 55)], "tur.1": [(227, 10, 23), (255, 255, 255), (227, 10, 23)],
        "ger.1": [(20, 20, 20), (221, 0, 0), (255, 206, 0)], "esp.1": [(198, 11, 30), (255, 196, 0), (198, 11, 30)], "eng.1": [(255, 255, 255), (206, 17, 36), (255, 255, 255)],
        "ksa.1": [(0, 108, 53), (255, 255, 255), (0, 108, 53)],
        "fra.1": [(0, 35, 149), (255, 255, 255), (237, 41, 57)], "ned.1": [(174, 28, 40), (255, 255, 255), (33, 70, 139)]}
# Infinite Sport colours per league; Sports Premier is always black + gold
PAL = {
    ("is", "tur.1"): dict(top=(30, 6, 0), bot=(120, 36, 0), glow=(255, 120, 10), acc=(255, 140, 30), acc2=(214, 70, 10),
                          panel=(18, 10, 8), row=(32, 18, 12), row2=(26, 14, 10), lead=(232, 110, 20), pts=(255, 196, 40),
                          line=(255, 150, 60), head=(52, 26, 10)),
    ("is", "ita.1"): dict(top=(0, 14, 60), bot=(0, 64, 170), glow=(40, 140, 255), acc=(255, 214, 0), acc2=(20, 90, 200),
                          panel=(6, 16, 50), row=(14, 30, 80), row2=(10, 24, 66), lead=(24, 96, 220), pts=(255, 214, 0),
                          line=(90, 150, 255), head=(16, 40, 110), tricolor=True),
    ("is", "eng.1"): dict(top=(22, 0, 46), bot=(70, 0, 110), glow=(190, 70, 255), acc=(0, 255, 140), acc2=(230, 0, 110),
                          panel=(26, 4, 52), row=(46, 10, 86), row2=(38, 8, 72), lead=(140, 30, 230), pts=(255, 220, 0),
                          line=(200, 110, 255), head=(70, 14, 120)),
    ("is", "ger.1"): dict(top=(36, 0, 4), bot=(120, 6, 16), glow=(255, 50, 50), acc=(255, 206, 0), acc2=(225, 10, 25),
                          panel=(40, 4, 8), row=(70, 10, 16), row2=(58, 8, 13), lead=(225, 20, 35), pts=(255, 214, 0),
                          line=(255, 90, 90), head=(110, 10, 20)),
    ("is", "esp.1"): dict(top=(40, 0, 10), bot=(140, 10, 30), glow=(255, 80, 40), acc=(255, 196, 0), acc2=(200, 10, 30),
                          panel=(44, 4, 10), row=(78, 10, 20), row2=(64, 8, 16), lead=(220, 30, 40), pts=(255, 214, 0),
                          line=(255, 120, 90), head=(120, 10, 24)),
    ("is", "ksa.1"): dict(top=(30, 20, 0), bot=(110, 78, 0), glow=(255, 196, 40), acc=(255, 204, 40), acc2=(0, 120, 60),
                          panel=(26, 18, 4), row=(48, 34, 8), row2=(38, 27, 6), lead=(196, 140, 10), pts=(255, 214, 0),
                          line=(255, 200, 80), head=(70, 50, 8)),
    ("is", "fra.1"): dict(top=(0, 10, 40), bot=(0, 46, 120), glow=(60, 160, 255), acc=(0, 230, 255), acc2=(237, 41, 57),
                          panel=(4, 14, 44), row=(10, 28, 78), row2=(8, 22, 64), lead=(0, 110, 230), pts=(255, 214, 0),
                          line=(90, 170, 255), head=(12, 36, 100)),
    ("is", "ned.1"): dict(top=(40, 12, 0), bot=(150, 56, 0), glow=(255, 130, 20), acc=(255, 150, 20), acc2=(33, 70, 139),
                          panel=(30, 12, 4), row=(58, 26, 8), row2=(46, 20, 6), lead=(230, 100, 0), pts=(255, 214, 0),
                          line=(255, 160, 70), head=(90, 36, 6)),
    ("sp", None): dict(top=(10, 8, 6), bot=(56, 40, 6), glow=(255, 196, 30), acc=(255, 198, 40), acc2=(200, 20, 30),
                       panel=(12, 12, 14), row=(26, 24, 20), row2=(18, 17, 15), lead=(150, 104, 10), pts=(255, 198, 40),
                       line=(210, 160, 40), head=(46, 36, 10)),
}


def s(v): return int(round(v * K))
def BC(w, z): return ImageFont.truetype(FD + "BarlowCondensed-" + w + ".ttf", max(6, s(z)))
def PO(z): return ImageFont.truetype(FD + "Poppins-Bold.ttf", max(6, s(z)))
def IN(z, it=False): return ImageFont.truetype(FD + ("InterDisplay-BlackItalic.otf" if it else "InterDisplay-Black.otf"), max(6, s(z)))
def lift(c, k=1.45, add=14): return tuple(min(255, int(v * k + add)) for v in c[:3])
def grad(a, b, t): return tuple(int(x + (y - x) * max(0, min(1, t))) for x, y in zip(a, b))


def nice(lg, name):
    return {"tur.1": TR, "ita.1": IT, "eng.1": EN, "ger.1": DE, "esp.1": {"Atlético Madrid": "Atlético", "Athletic Club": "Athletic", "Real Sociedad": "R. Sociedad", "Deportivo La Coruña": "Deportivo"},
            "ksa.1": {"Al Qadsiah": "Al Qadsiah", "Al Ittihad Jeddah": "Al Ittihad"}}.get(lg, {}).get(name, name)


def hexcol(h, fb):
    try:
        h = (h or "").strip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) == 6 else fb
    except ValueError:
        return fb


def lum(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


class D:
    """Draw in layout units on the 2x canvas."""
    def __init__(self, im): self.im = im; self.d = ImageDraw.Draw(im)
    def P(self, xy): return [s(v) for v in xy]
    def rect(self, xy, **k): self.d.rectangle(self.P(xy), **k)
    def rrect(self, xy, r, **k):
        if "width" in k: k["width"] = s(k["width"])
        self.d.rounded_rectangle(self.P(xy), s(r), **k)
    def poly(self, pts, **k): self.d.polygon([(s(x), s(y)) for x, y in pts], **k)
    def line(self, xy, fill, width=1): self.d.line(self.P(xy), fill=fill, width=max(1, s(width)))
    def text(self, xy, t, font, fill, anchor="la", stroke=0, sfill=None):
        self.d.text((s(xy[0]), s(xy[1])), t, font=font, fill=fill, anchor=anchor, stroke_width=s(stroke), stroke_fill=sfill)
    def tl(self, t, font): return self.d.textlength(t, font=font) / K
    def fit(self, t, maker, z, maxw, minz=14):
        while z > minz and self.tl(t, maker(z)) > maxw: z -= 1
        return maker(z)


def trim(im):
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def paste_logo(im, logo, cx, cy, box, shadow=True, glow=None):
    if logo is None:
        return False
    e = trim(logo.convert("RGBA"))
    k = min(s(box) / e.width, s(box) / e.height)
    e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
    x, y = int(s(cx) - e.width / 2), int(s(cy) - e.height / 2)
    if shadow:
        a = e.split()[3]
        sh = Image.new("RGBA", e.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * 0.65)))
        pad = s(24); big = Image.new("RGBA", (e.width + 2 * pad, e.height + 2 * pad), (0, 0, 0, 0))
        big.alpha_composite(sh, (pad, pad)); big = big.filter(ImageFilter.GaussianBlur(s(9)))
        im.alpha_composite(big, (x - pad + s(4), y - pad + s(8)))
    if glow:
        a = e.split()[3]
        g = Image.new("RGBA", e.size, glow + (0,)); g.putalpha(a)
        pad = s(30); big = Image.new("RGBA", (e.width + 2 * pad, e.height + 2 * pad), (0, 0, 0, 0))
        big.alpha_composite(g, (pad, pad)); big = big.filter(ImageFilter.GaussianBlur(s(16)))
        im.alpha_composite(big, (x - pad, y - pad))
    im.alpha_composite(e, (x, y))
    return True


def initials(dr, cx, cy, name, box, col):
    dr.d.ellipse(dr.P([cx - box / 2, cy - box / 2, cx + box / 2, cy + box / 2]), fill=col, outline=WHITE, width=s(4))
    t = "".join(w[0] for w in name.replace("-", " ").split()[:2]).upper() or "?"
    dr.text((cx, cy), t, BC("ExtraBold", box * 0.42), WHITE, "mm")


def stadium_extras(im, theme, lg, pal):
    """Floodlights, crowd speckle, a striped pitch and (Infinite Sport) a flag sweep, like a stadium photo."""
    import random
    rnd = random.Random(7)
    lay = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); ld = ImageDraw.Draw(lay)
    for _ in range(900):  # crowd: tiny dim dots across the stands
        x, y = rnd.uniform(0, W), rnd.uniform(110, 560)
        c = rnd.choice([(60, 60, 70), (80, 70, 60), (50, 60, 90), (90, 90, 100)])
        r = rnd.uniform(1.2, 2.6)
        ld.ellipse([s(x - r), s(y - r), s(x + r), s(y + r)], fill=c)
    im = ImageChops.add(im, lay.filter(ImageFilter.GaussianBlur(s(0.8))))
    fl = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); fd = ImageDraw.Draw(fl)
    for bx, by in ((20, 40), (110, 70), (200, 30), (700, 34), (790, 64)) if theme == "is" else ((560, 40), (650, 70), (740, 30), (830, 70)):  # floodlight banks
        for i in range(4):
            for j in range(2):
                x, y = bx + i * 16 - 24, by + j * 16
                fd.ellipse([s(x - 6), s(y - 6), s(x + 6), s(y + 6)], fill=(255, 255, 255))
    glow = fl.filter(ImageFilter.GaussianBlur(s(26)))
    im = ImageChops.add(im, ImageChops.add(glow, glow))
    im = ImageChops.add(im, fl.filter(ImageFilter.GaussianBlur(s(2))))
    # pitch with mowing stripes along the bottom
    pt = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); pd = ImageDraw.Draw(pt)
    for y in range(1160, H):
        k = (y - 1160) / (H - 1160)
        for x0 in range(0, W, 90):
            g = (20, int(90 + 50 * k), 30) if (x0 // 90) % 2 == 0 else (16, int(72 + 42 * k), 24)
            pd.line([(s(x0), s(y)), (s(x0 + 90), s(y))], fill=g)
    mask = Image.new("L", (s(W), s(H)), 0); md = ImageDraw.Draw(mask)
    for y in range(1160, H):
        md.line([(0, s(y)), (s(W), s(y))], fill=int(255 * min(1, (y - 1160) / 60)))
    im = Image.composite(pt, im, mask)
    if theme == "is" and lg in FLAG:  # flag sweep in the bottom-left corner
        fg = Image.new("RGBA", (s(W), s(H)), (0, 0, 0, 0)); gd = ImageDraw.Draw(fg)
        cols = FLAG[lg]
        for i, c in enumerate(cols):
            pts = []
            for x in range(0, W + 20, 20):
                yy = 1290 + 34 * i - 70 * math.sin(math.pi * x / W) + 0.06 * x
                pts.append((s(x), s(yy)))
            pts += [(s(W + 20), s(1400)), (0, s(1400))] if i == len(cols) - 1 else [(s(W + 20), s(1290 + 34 * (i + 1) + 0.06 * (W + 20) - 70 * math.sin(math.pi * (W + 20) / W))), (0, s(1290 + 34 * (i + 1)))]
            gd.polygon(pts, fill=c + (235,))
        im = Image.alpha_composite(im.convert("RGBA"), fg.filter(ImageFilter.GaussianBlur(s(1.5)))).convert("RGB")
    return im


def background(theme, lg, pal):
    im = Image.new("RGB", (s(W), s(H))); d = ImageDraw.Draw(im)
    for y in range(s(H)):
        d.line([(0, y), (s(W), y)], fill=grad(pal["top"], pal["bot"], (y / s(H)) ** 1.1))
    # stadium-light glow behind the score card + soft rays
    gl = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); gd = ImageDraw.Draw(gl)
    for cx, cy, r, k in ((540, 250, 430, 0.55), (90, 40, 170, 0.5), (990, 40, 170, 0.5)):
        gd.ellipse([s(cx - r), s(cy - r * 0.62), s(cx + r), s(cy + r * 0.62)], fill=tuple(int(c * k) for c in pal["glow"]))
    gl = gl.filter(ImageFilter.GaussianBlur(s(120)))
    ray = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); rd = ImageDraw.Draw(ray)
    for i in range(9):
        a = math.radians(-60 + i * 15)
        x1, y1 = 540 + 1500 * math.sin(a), 120 + 1500 * math.cos(a)
        a2 = a + math.radians(3.2)
        x2, y2 = 540 + 1500 * math.sin(a2), 120 + 1500 * math.cos(a2)
        rd.polygon([(s(540), s(120)), (s(x1), s(y1)), (s(x2), s(y2))], fill=tuple(int(c * 0.16) for c in pal["glow"]))
    ray = ray.filter(ImageFilter.GaussianBlur(s(14)))
    im = ImageChops.add(ImageChops.add(im, gl), ray)
    im = stadium_extras(im, theme, lg, pal)
    if theme == "sp":  # Sports Premier: gold diagonal stripes, top-left
        st = Image.new("RGB", (s(W), s(H)), (0, 0, 0)); sd = ImageDraw.Draw(st)
        for x0, w in ((700, 26), (760, 14), (810, 40)):
            sd.polygon([(s(x0), 0), (s(x0 + w), 0), (s(x0 + w + 260), s(260)), (s(x0 + 260), s(260))], fill=(90, 66, 10))
        im = ImageChops.add(im, st.filter(ImageFilter.GaussianBlur(s(4))))
    return im.convert("RGBA")


def infinite_mark(dr, x, y, col):
    pts = []
    for i in range(0, 361, 3):
        t = math.radians(i); q = 1 + math.sin(t) ** 2
        pts.append((s(x + 28 * math.cos(t) / q), s(y + 28 * math.sin(t) * math.cos(t) / q)))
    dr.d.line(pts, fill=col, width=s(5), joint="curve")
    dr.text((x + 36, y - 12), "INFINITE", BC("ExtraBold", 25), WHITE, "lm")
    dr.text((x + 36, y + 13), "SPORT", BC("ExtraBold", 25), col, "lm")


def chrome_text(im, cx, cy, text, font):
    """Big metallic (chrome) text with a dark edge and a drop shadow, centred on (cx, cy)."""
    W2, H2 = im.size
    mask = Image.new("L", (W2, H2), 0); md = ImageDraw.Draw(mask)
    md.text((s(cx), s(cy)), text, font=font, fill=255, anchor="mm")
    edge = Image.new("L", (W2, H2), 0); ed = ImageDraw.Draw(edge)
    ed.text((s(cx), s(cy)), text, font=font, fill=255, anchor="mm", stroke_width=s(7))
    bb = edge.getbbox() or (0, 0, W2, H2)
    sh = edge.filter(ImageFilter.GaussianBlur(s(10)))
    shadow = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); shadow.putalpha(ImageChops.offset(sh, s(6), s(10)).point(lambda v: int(v * 0.85)))
    im.alpha_composite(shadow)
    dark = Image.new("RGBA", (W2, H2), (16, 18, 26, 255)); dark.putalpha(edge)
    im.alpha_composite(dark)
    g = Image.new("RGB", (1, 256))
    stops = [(0, (255, 255, 255)), (0.42, (226, 230, 238)), (0.5, (128, 134, 148)), (0.62, (206, 212, 222)), (1, (255, 255, 255))]
    for y in range(256):
        t = y / 255
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= t <= b:
                g.putpixel((0, y), grad(ca, cb, (t - a) / (b - a))); break
    top, bot = bb[1], bb[3]
    fill = g.resize((W2, max(1, bot - top)))
    full = Image.new("RGB", (W2, H2), (255, 255, 255)); full.paste(fill, (0, top))
    full = full.convert("RGBA"); full.putalpha(mask)
    im.alpha_composite(full)


def score_card(im, dr, theme, lg, m, fetch, pal):
    acc = pal["acc"]
    top = 40 if theme == "is" else 150
    # league badge
    if theme == "is":
        lc = (540, 86)
        dr.rrect([lc[0] - 66, lc[1] - 70, lc[0] + 66, lc[1] + 70], 26, fill=WHITE, outline=acc, width=5)
        if not paste_logo(im, fetch(LEAGUE_LOGO.format(id=LEAGUE[lg]["emblem"]), 400) if fetch else None, lc[0], lc[1], 100, shadow=False):
            dr.text(lc, LEAGUE[lg]["name"][:2], BC("ExtraBold", 50), (20, 20, 30), "mm")
        if MARK:
            infinite_mark(dr, 930, 52, acc)
        cy = 275
    else:  # Sports Premier: crown logo top-left, league name top-right, score card in a gold frame
        sp = os.path.join(HERE, "sp_logo.png")
        if os.path.exists(sp):
            paste_logo(im, Image.open(sp), 92, 84, 132, shadow=True)
        dr.text((176, 62), "SPORTS PREMIER", IN(40, True), WHITE, "lm")
        dr.text((178, 104), "FULL-TIME RESULT", BC("ExtraBold", 28), acc, "lm")
        lgl = fetch(LEAGUE_LOGO.format(id=LEAGUE[lg]["emblem"]), 400) if fetch else None
        dr.d.ellipse(dr.P([946, 30, 1050, 134]), fill=WHITE, outline=acc, width=s(4))
        if not paste_logo(im, lgl, 998, 82, 72, shadow=False):
            dr.text((998, 82), LEAGUE[lg]["name"][:2], BC("ExtraBold", 40), (20, 20, 30), "mm")
        dr.rrect([28, 160, 1052, 590], 26, fill=(0, 0, 0, 0), outline=acc, width=4)
        cy = 300
    lx, rx = 200, 880
    for cx, key, nm, col in ((lx, "hlogo", m["home"], m["hcol"]), (rx, "alogo", m["away"], m["acol"])):
        lg_img = fetch(m.get(key), 500) if (fetch and m.get(key)) else None
        if not paste_logo(im, lg_img, cx, cy - (26 if theme == "is" else 20), 204 if theme == "is" else 190, shadow=True, glow=None):  # clear of the name ribbon
            initials(dr, cx, cy - 20, nm, 170, col)
    # score
    sc = f"{m['hs']} - {m['as_']}"
    dr.text((540, cy - 36), sc, IN(176), WHITE, "mm")  # solid flat pure white (no chrome, glow or shadow)
    dr = type(dr)(im)
    pill_y = cy + 74
    if theme == "is":
        bar = Image.new("RGB", (1, 64))
        for y in range(64):
            t = y / 63
            bar.putpixel((0, y), grad((250, 250, 252), (150, 156, 168), t * 1.6) if t < 0.6 else grad((150, 156, 168), (225, 228, 235), (t - 0.6) / 0.4))
        bar = bar.resize((s(300), s(62))).convert("RGBA")
        bm = Image.new("L", bar.size, 0); ImageDraw.Draw(bm).rounded_rectangle([0, 0, bar.size[0] - 1, bar.size[1] - 1], s(12), fill=255)
        bar.putalpha(bm); im.alpha_composite(bar, (s(390), s(pill_y - 31)))
        dr.rrect([390, pill_y - 31, 690, pill_y + 31], 12, outline=(40, 44, 56), width=2)
        dr.text((540, pill_y + 1), "FULL-TIME", BC("ExtraBold", 44), (18, 20, 30), "mm")
    else:
        dr.rrect([400, pill_y - 30, 680, pill_y + 30], 8, fill=acc)
        dr.text((540, pill_y + 1), "FULL-TIME", BC("ExtraBold", 40), (16, 10, 6), "mm")
    # team names on ribbons in the club's own colour
    ny = cy + 118
    for cx, nm, col in ((lx, m["home"], m["hcol"]), (rx, m["away"], m["acol"])):
        if theme == "is":
            dr.poly([(cx - 170, ny - 28), (cx + 182, ny - 28), (cx + 170, ny + 28), (cx - 182, ny + 28)], fill=col)
        else:
            dr.rrect([cx - 150, ny - 27, cx + 150, ny + 27], 6, fill=(16, 16, 18), outline=col, width=3)
        tc = WHITE if (theme == "sp" or lum(col) < 170) else (14, 14, 20)
        dr.text((cx, ny + 1), nm.upper(), dr.fit(nm.upper(), lambda z: IN(z, True), 40, 320 if theme == "is" else 280), tc, "mm")
    # scorers
    gy = ny + 52
    hg, ag = pack_goals(m.get("hgoals", [])), pack_goals(m.get("agoals", []))
    for cx, lines in ((lx + 30, hg), (rx - 30, ag)):
        for i, t in enumerate(lines[:3]):
            dr.text((cx, gy + i * 34), t, dr.fit(t, lambda z: BC("Bold", z), 31, 380), WHITE, "mt")
    n = max(len(hg[:3]), len(ag[:3]), 1)
    dr.line([540, gy + 2, 540, gy + n * 34 - 2], fill=pal["line"], width=2)
    return gy + n * 34



def pack_goals(lines):
    """Up to 3 lines show as they are; with more scorers, two short names share a line so every goal shows."""
    if len(lines) <= 3:
        return lines
    def short(t):
        import re
        mm = re.match(r"^(.*?) (\d.*)$", t)
        nm, rest = (mm.group(1), mm.group(2)) if mm else (t, "")
        parts = nm.split()
        if len(parts) > 1:
            nm = parts[0] if parts[-1].rstrip(".") in ("Júnior", "Junior", "Jr", "Neto", "Filho") else parts[-1]
        return f"{nm} {rest}".strip()
    sh = [short(t) for t in lines]
    return ["  ·  ".join(sh[i:i + 2]) for i in range(0, len(sh), 2)]


def table(im, dr, theme, lg, rows, fetch, pal, y0, hl):
    acc = pal["acc"]
    name = LEAGUE[lg]["name"]
    # heading
    hy = max(y0 + 20, 588 if theme == "is" else 600)
    if theme == "is":
        if pal.get("tricolor"):
            for i, c in enumerate(((0, 146, 70), WHITE, (206, 43, 55))):
                dr.rect([60 + i * 40, hy - 4, 100 + i * 40, hy + 4], fill=c); dr.rect([900 + i * 40, hy - 4, 940 + i * 40, hy + 4], fill=c)
        else:
            dr.line([60, hy, 180, hy], fill=acc, width=4); dr.line([900, hy, 1020, hy], fill=acc, width=4)
        a, b = f"{name} — ", "LEAGUE TABLE"
        z = 46
        while z > 28 and dr.tl(a + b, IN(z, True)) > 700:
            z -= 2
        f = IN(z, True); wa, wb = dr.tl(a, f), dr.tl(b, f); x = 540 - (wa + wb) / 2
        dr.text((x, hy), a, f, WHITE, "lm"); dr.text((x + wa, hy), b, f, acc, "lm")
    else:
        dr.rrect([28, hy - 30, 1052, hy + 30], 8, fill=acc)
        dr.text((540, hy + 1), f"{name} STANDINGS · TOP 10", IN(38, True), (16, 12, 4), "mm")
    # panel
    px0, px1 = 26, 1054
    ty = hy + 40
    rh = 61
    hh = 50
    # Dec 2026 (Amisha): the table must stand out, not sit in the background -> drop shadow + solid panel + bright frame
    ph = hh + rh * 10 + 12
    shp = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(shp).rounded_rectangle(
        [s(px0 - 4), s(ty + 4), s(px1 + 4), s(ty + ph + 16)], s(22), fill=(0, 0, 0, 200))
    im.alpha_composite(shp.filter(ImageFilter.GaussianBlur(s(14))))
    dr = D(im)
    dr.rrect([px0, ty, px1, ty + ph], 18, fill=pal["panel"] + (255,), outline=pal["line"] + (255,), width=3)
    cols = dict(pos=78, logo=156, team=200, p=736, gd=852, pts=970)
    dr.rrect([px0 + 6, ty + 6, px1 - 6, ty + hh], 12, fill=pal["head"])
    hf = BC("ExtraBold", 34)
    hcol = acc if theme == "sp" else WHITE
    for k, t, an in (("pos", "#", "mm"), ("team", "TEAM" if theme == "is" else "CLUB", "lm"), ("p", "P", "mm"), ("gd", "GD", "mm"), ("pts", "PTS", "mm")):
        dr.text((cols[k], ty + 6 + (hh - 6) / 2), t, hf, hcol, an)
    y = ty + hh + 4
    for i, r in enumerate(rows[:10]):
        lead = i == 0
        fill = pal["lead"] if lead else lift(pal["row"] if i % 2 == 0 else pal["row2"])
        dr.rrect([px0 + 8, y + 3, px1 - 8, y + rh - 3], 10, fill=fill)
        dr.line([px0 + 18, y + 5, px1 - 18, y + 5], fill=lift(fill, 1.6, 40), width=1)  # glossy top edge
        if r.get("tid") in hl:  # tonight's two clubs: thin accent edge
            dr.rrect([px0 + 8, y + 3, px1 - 8, y + rh - 3], 10, outline=acc if not lead else WHITE, width=3)
        cyr = y + rh / 2
        dr.text((cols["pos"], cyr), str(r["pos"]), IN(36), WHITE, "mm")
        logo = fetch(r.get("logo"), 160) if (fetch and r.get("logo")) else None
        if not paste_logo(im, logo, cols["logo"], cyr, 54, shadow=False):
            initials(dr, cols["logo"], cyr, r["team"], 42, (90, 90, 100))
        nm = nice(lg, r["team"])
        dr.text((cols["team"], cyr), nm, dr.fit(nm, lambda z: PO(z), 38, 480), WHITE, "lm")
        dr.text((cols["p"], cyr), str(r["mp"]), PO(37), WHITE, "mm")
        gd = r["gd"]; dr.text((cols["gd"], cyr), f"+{gd}" if gd > 0 else str(gd), PO(37), WHITE, "mm")
        dr.text((cols["pts"], cyr), str(r["pts"]), IN(46), WHITE if lead and theme == "sp" else pal["pts"], "mm")
        y += rh
    return ty + ph


def render_card(theme, lg, m, rows, fetch=None, matchweek=None):
    if theme == "is" and MARK:      # Infinite Sport: stadium-photo look (stadium_card.py); league pages keep the plain card
        import stadium_card
        return stadium_card.render(lg, m, rows, fetch, matchweek)
    pal = PAL[(theme, lg if theme == "is" else None)]
    im = background(theme, lg, pal)
    dr = D(im)
    m = dict(m)
    m["home"], m["away"] = nice(lg, m["home"]), nice(lg, m["away"])
    end = score_card(im, dr, theme, lg, m, fetch, pal)
    dr = D(im)
    bottom = table(im, dr, theme, lg, rows, fetch, pal, end, {m.get("hid"), m.get("aid")})
    dr = D(im)
    fy = (bottom + H) / 2
    mw = f" • MATCHWEEK {matchweek}" if matchweek else ""
    if theme == "is":
        if pal.get("tricolor"):
            for i, c in enumerate(((0, 146, 70), WHITE, (206, 43, 55))):
                dr.rect([i * 360, H - 8, (i + 1) * 360, H], fill=c)
        ft = LEAGUE[lg]["full"] + mw; ff = BC("ExtraBold", 32); tw = dr.tl(ft, ff)
        dr.rrect([540 - tw / 2 - 24, fy - 24, 540 + tw / 2 + 24, fy + 22], 22, fill=(10, 10, 14))
        dr.text((540, fy), ft, ff, pal["acc"], "mm")
    else:
        dr.text((540, fy), LEAGUE[lg]["full"] + mw + " • FOLLOW SPORTS PREMIER", BC("ExtraBold", 30), pal["acc"], "mm")
    im = ImageEnhance.Color(im.convert("RGB")).enhance(1.3)  # vivid, saturated colours
    return ImageEnhance.Contrast(im).enhance(1.06)
