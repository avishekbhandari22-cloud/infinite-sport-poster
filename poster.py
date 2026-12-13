"""Poster-style league table (Dec 2026): the league's trophy photo strip on the left, big title + season | matchweek on top,
one clean table panel (# / club / P / GD / Pts) with live data. Backgrounds/strips live in poster_bg.py (one per league).
render_poster(lg, rows, fetch, season, matchweek) -> RGB 2160x2700 (drawn at 2x for HD; layout in 1080x1350 units), or None if the league has no strip yet."""
import base64, io, os, re, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance
import stadium as S

W, H = 1080, 1350
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "fonts") + os.sep
GOLDY = (255, 236, 0)
MODE = "front"  # "front" = table over a faded trophy; "trophy" = trophy fully visible on the left
ORANGE = dict(acc=(255, 150, 40), hi=(168, 84, 8), c1=(10, 6, 4), c2=(52, 26, 6), ray=(70, 36, 8), hue=0.075)
RED = dict(acc=(240, 40, 50), hi=(200, 20, 34), c1=(8, 3, 6), c2=(60, 6, 14), ray=(110, 12, 22))
PURPLE = dict(acc=(120, 70, 255), hi=(88, 40, 190), c1=(8, 6, 40), c2=(28, 12, 88), ray=(70, 24, 150), hue=0.76)
CFG = {
    "eng.1": dict(title=["Premier League"], style="up", sw=300, sep=318, tx=352, ty=[108], sy=192, tag="MORE THAN A LEAGUE", name="PREMIER LEAGUE",
                  panel=(256, 246, 1054, 1262), cols=(306, 392, 452, 790, 893, 995),
                  acc=(120, 70, 255), hi=(88, 40, 190), c1=(8, 6, 40), c2=(28, 12, 88), ray=(70, 24, 150)),
    "tur.1": dict(title=["TURKISH", "SÜPER LIG"], style="it", sw=372, sep=416, tx=464, ty=[70, 150], sy=219, tag="DAHA FAZLASI İÇİN", name="TRENDYOL SÜPER LİG",
                  panel=(344, 272, 1064, 1242), cols=(398, 481, 535, 802, 895, 1001), **ORANGE),
    "esp.1": dict(title=["LALIGA"], style="it", sw=340, sep=368, tx=424, ty=[92], sy=190, tag="MORE THAN A LEAGUE", name="LALIGA",
                  panel=(329, 247, 1064, 1239), cols=(384, 462, 517, 802, 897, 1001), **RED),  # Dec 13: LaLiga back to its own red
    "ger.1": dict(title=["BUNDESLIGA"], style="it", sw=335, sep=358, tx=395, ty=[101], sy=183, tag="MORE THAN FOOTBALL", name="BUNDESLIGA",
                  panel=(299, 258, 1056, 1239), cols=(346, 424, 481, 795, 893, 996), **RED),
}
ALIAS = {"Manchester City": "Man City", "Manchester United": "Man United", "Wolverhampton Wanderers": "Wolves",
         "Brighton & Hove Albion": "Brighton", "Tottenham Hotspur": "Tottenham", "AFC Bournemouth": "Bournemouth",
         "Nottingham Forest": "Nottm Forest", "Borussia Mönchengladbach": "Borussia M'gladbach", "Atlético Madrid": "Atlético Madrid"}


SHORT = {"Borussia M'gladbach": "M'gladbach", "Istanbul Basaksehir": "Basaksehir", "Newcastle United": "Newcastle", "Caykur Rizespor": "Rizespor", "Racing Santander": "Santander", "Eintracht Frankfurt": "Frankfurt", "Borussia Dortmund": "Dortmund", "Bayern Munich": "Bayern", "Bayer Leverkusen": "Leverkusen", "Genclerbirligi": "Genclerbirligi", "Atletico Madrid": "Atletico Madrid"}


def F(name, s): return ImageFont.truetype(FD + name, s)


K = 2  # pictures are drawn at 2x (2160x2700) so they stay sharp on Facebook; same design
def s2(v): return int(round(v * K))
def FF(name, z): return F(name, max(6, s2(z)))


class SD:
    """ImageDraw that takes 1080x1350 layout units and draws on the 2x canvas."""
    def __init__(self, im): self.d = ImageDraw.Draw(im)
    @staticmethod
    def _xy(xy):
        if isinstance(xy, (int, float)): return s2(xy)
        return [SD._xy(v) for v in xy]
    def line(self, xy, fill=None, width=1): self.d.line([tuple(p) for p in self._xy(xy)], fill=fill, width=max(1, s2(width)))
    def rectangle(self, xy, **k): self.d.rectangle(self._xy(xy), **self._w(k))
    def rounded_rectangle(self, xy, r, **k): self.d.rounded_rectangle(self._xy(xy), s2(r), **self._w(k))
    def ellipse(self, xy, **k): self.d.ellipse(self._xy(xy), **self._w(k))
    def polygon(self, xy, **k): self.d.polygon([tuple(p) for p in self._xy(xy)], **k)
    def text(self, xy, t, **k): self.d.text(tuple(self._xy(xy)), t, **k)
    def textlength(self, t, font): return self.d.textlength(t, font=font) / K
    @staticmethod
    def _w(k):
        if "width" in k: k = dict(k, width=max(1, s2(k["width"])))
        return k


def background(lg, cfg):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=S.grad(cfg["c1"], cfg["c2"], min(1, y / H * 1.15)))
    rnd = random.Random(5); bk = Image.new("RGB", (W, H)); bd = ImageDraw.Draw(bk)
    for _ in range(60):
        x, y, r = rnd.randint(0, W), rnd.randint(0, H * 2 // 3), rnd.randint(4, 20); c = rnd.randint(18, 52)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=(c, c // 2, c))
    im = ImageChops.add(im, bk.filter(ImageFilter.GaussianBlur(4)))
    ac = Image.new("RGB", (W, H)); ad = ImageDraw.Draw(ac)
    for x0, w in ((820, 38), (900, 24), (960, 56)):
        ad.polygon([(x0, 0), (x0 + w, 0), (x0 + w - 190, 190), (x0 - 190, 190)], fill=cfg["ray"])
    for x0, w in ((850, 40), (950, 26)):
        ad.polygon([(x0, H), (x0 + w, H), (x0 + w - 160, H - 160), (x0 - 160, H - 160)], fill=tuple(v // 2 for v in cfg["ray"]))
    im = ImageChops.add(im, ac.filter(ImageFilter.GaussianBlur(4)))
    im = im.convert("RGBA")
    p = os.path.join(HERE, "strips", lg + ".jpg")  # HD trophy photo (Dec 2026)
    if os.path.exists(p): data = open(p, "rb").read()
    else:
        try:
            import poster_bg
            raw = poster_bg.BG.get(lg)
        except Exception:
            raw = None
        if not raw: return None
        data = base64.b64decode(raw)
    st = Image.open(io.BytesIO(data)).convert("RGB")
    if st.size != (cfg["sw"], H): st = st.resize((cfg["sw"], H), Image.LANCZOS)
    if cfg.get("hue"):  # move only the red pixels of the photo to this league's colour (gold/silver trophy stays)
        sh = int(cfg["hue"] * 256); hh, ss, vv = st.convert("HSV").split()
        lut = [(i + sh) % 256 if (i < 14 or i > 238) else i for i in range(256)]
        hh = Image.composite(hh.point(lut), hh, ss.point([255 if i > 70 else 0 for i in range(256)]))
        st = Image.merge("HSV", (hh, ss, vv)).convert("RGB")
    if MODE == "trophy": st = st.convert("RGBA"); m = Image.new("L", st.size, 255); md = ImageDraw.Draw(m)
    if MODE == "trophy":
        for x in range(st.width - 40, st.width): md.line([(x, 0), (x, H)], fill=int(255 * (st.width - x) / 40))
        im.paste(st, (0, 0), m); return im
    top = st.crop((0, 0, st.width, 250))
    st = ImageEnhance.Brightness(st.filter(ImageFilter.GaussianBlur(1.5))).enhance(0.42)
    st.paste(top, (0, 0), Image.linear_gradient("L").rotate(180).resize((st.width, 250)).point(lambda v: min(255, v * 3)))
    st = st.convert("RGBA")
    m = Image.new("L", st.size, 255); md = ImageDraw.Draw(m)
    for x in range(st.width - 40, st.width): md.line([(x, 0), (x, H)], fill=int(255 * (st.width - x) / 40))
    im.paste(st, (0, 0), m)
    return im


def season_text(season, now=None):
    m = re.search(r"(20\d\d)\D{1,3}(\d\d)", season or "")
    if m: return f"{m.group(1)}-{m.group(2)}"
    import datetime as dt
    n = now or dt.datetime.now(); y = n.year if n.month >= 7 else n.year - 1
    return f"{y}-{(y + 1) % 100:02d}"


def render_poster(lg, rows, fetch, season="", matchweek=None):
    cfg = CFG.get(lg)
    if not cfg or not rows: return None
    im = background(lg, cfg)
    if im is None: return None
    im = im.convert("RGB").resize((s2(W), s2(H)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2)).convert("RGBA")
    d = SD(im); n = len(rows); mw = matchweek or max(r["mp"] for r in rows)
    # ---- header
    d.line([(cfg["sep"], 48), (cfg["sep"], 226)], fill=(255, 255, 255, 235), width=4)
    tf = (lambda s: FF("InterDisplay-BlackItalic.otf", s)) if cfg["style"] == "it" else (lambda s: FF("Poppins-Bold.ttf", s))
    maxw = 1050 - cfg["tx"]
    for t, ty in zip(cfg["title"], cfg["ty"]):
        sz = 98 if len(cfg["title"]) > 1 else 112
        while d.textlength(t, font=tf(sz)) > maxw and sz > 40: sz -= 2
        d.text((cfg["tx"], ty), t, font=tf(sz), fill=(255, 255, 255), anchor="lm")
    st = season_text(season); sf = FF("Poppins-Bold.ttf", 46); sy = cfg["sy"]
    d.text((cfg["tx"], sy), st, font=sf, fill=(255, 255, 255), anchor="lm")
    sx = cfg["tx"] + d.textlength(st, font=sf) + 24
    d.line([(sx, sy - 24), (sx, sy + 24)], fill=(255, 255, 255), width=3)
    mt = f"Matchweek {mw}"; mf = FF("Poppins-Bold.ttf", 46)
    while sx + 24 + d.textlength(mt, font=mf) > 1062 and mf.size / K > 28: mf = FF("Poppins-Bold.ttf", mf.size / K - 2)
    d.text((sx + 24, sy), mt, font=mf, fill=GOLDY, anchor="lm")
    # ---- panel
    _, Y0, _, _ = cfg["panel"]; X0, X1, Y1 = (34 if MODE == "front" else 232), 1060, 1284
    cfg = dict(cfg, cols=(X0 + 44, X0 + 112, X0 + 158, X1 - 318, X1 - 214, X1 - 70))  # Dec 13: P/GD closer to the names, wider Pts column
    pn = Image.new("RGBA", im.size, (0, 0, 0, 0)); pd = SD(pn)
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd_ = SD(gl)
    gd_.rounded_rectangle([X0 - 4, Y0 - 4, X1 + 4, Y1 + 4], 24, outline=cfg["acc"] + (255,), width=14)
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(s2(16))))  # coloured glow around the table
    pd.rounded_rectangle([X0, Y0, X1, Y1], 20, fill=(6, 6, 14, 250))
    im.alpha_composite(pn); d = SD(im)
    cpos, clogo, cname, cP, cGD, cPTS = cfg["cols"]
    HH = 62; ry0 = Y0 + HH; RH = (Y1 - 6 - ry0) / n
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = SD(ov)
    HC = tuple(int(c * 0.40) for c in cfg["hi"])  # Dec 13: header bar a deep shade of the league colour, accent line under it
    od.rounded_rectangle([X0, Y0, X1, Y0 + HH], 20, fill=HC + (255,)); od.rectangle([X0, Y0 + HH - 20, X1, Y0 + HH], fill=HC + (255,))
    od.rectangle([X0, Y0 + HH - 4, X1, Y0 + HH], fill=cfg["acc"] + (255,))
    for i in range(n):
        if i % 2: od.rectangle([X0 + 3, int(ry0 + i * RH), X1 - 3, int(ry0 + (i + 1) * RH)], fill=(255, 255, 255, 14))
    im.alpha_composite(ov); d = SD(im)
    bd = Image.new("RGBA", im.size, (0, 0, 0, 0)); SD(bd).rounded_rectangle([X0, Y0, X1, Y1], 20, outline=cfg["acc"] + (255,), width=4)
    im.alpha_composite(bd); d = SD(im)
    # gold Pts column: solid gold band from the header down, dark numbers on it (drawn over the 1st-place bar)
    PB0, PB1 = X1 - 136, X1 - 4
    def pts_band():
        pb = Image.new("RGBA", im.size, (0, 0, 0, 0)); pbd = SD(pb)
        for k in range(s2(Y1 - 4 - (ry0 + RH))): pbd.d.line([(s2(PB0), s2(ry0 + RH) + k), (s2(PB1), s2(ry0 + RH) + k)], fill=S.grad(cfg["acc"], cfg["hi"], ((k + s2(RH)) % s2(RH)) / s2(RH)) + (255,))  # same colour as the 1st-place cell, repeated every row
        m = Image.new("L", im.size, 0); SD(m).rounded_rectangle([PB0, ry0 + RH, PB1, Y1 - 4], 12, fill=255); pb.putalpha(m)
        im.alpha_composite(pb)
    hf = FF("Poppins-Bold.ttf", 30); hy = Y0 + HH // 2
    d.text((cpos, hy), "#", font=hf, fill=(255, 255, 255), anchor="mm"); d.text((cname + 8, hy), "Club", font=hf, fill=(255, 255, 255), anchor="lm")
    d.text((cP, hy), "P", font=hf, fill=(255, 255, 255), anchor="mm"); d.text((cGD, hy), "GD", font=hf, fill=(255, 255, 255), anchor="mm")

    nsz = max(26, min(44, int(RH * 0.82))); numf = FF("Poppins-Bold.ttf", nsz); lr = RH * 0.40
    namew = cP - 40 - cname
    nm = [SHORT.get(t, t) for t in (ALIAS.get(r.get("full") or r["team"], r.get("full") or r["team"]) for r in rows)]
    ufs = nsz
    while ufs > 14 and max(d.textlength(t, font=FF("Poppins-Bold.ttf", ufs)) for t in nm) > namew: ufs -= 1
    for i, r in enumerate(rows):
        y = ry0 + i * RH; cy = int(y + RH / 2)
        if i == 0:
            hl = Image.new("RGBA", im.size, (0, 0, 0, 0)); hd = SD(hl)
            for k in range(s2(RH)): hd.d.line([(s2(X0 + 3), s2(y) + k), (s2(X1 - 3), s2(y) + k)], fill=S.grad(cfg["acc"], cfg["hi"], k / s2(RH)) + (255,))
            im.alpha_composite(hl); pts_band(); d = SD(im)
        elif i: d.line([(X0 + 14, int(y)), (PB0 - 2, int(y))], fill=(60, 60, 78), width=1); d.line([(PB0 + 10, int(y)), (PB1 - 10, int(y))], fill=(255, 255, 255, 60), width=1)
        name = r.get("full") or r["team"]; name = ALIAS.get(name, name); name = SHORT.get(name, name)
        logo = fetch(r.get("logo"), 240) if (fetch and r.get("logo")) else None
        d.text((cpos, cy), str(i + 1), font=numf, fill=(255, 255, 255), anchor="mm")
        if logo is not None:
            e = S.trim(logo); k = min(s2(lr * 2) / e.width, s2(lr * 2) / e.height)
            e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
            px = [p for p in e.resize((24, 24)).getdata() if p[3] > 128]
            if px and sum(0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2] for p in px) / len(px) < 70:  # dark crest (Spurs, Juventus): white disc behind it
                d.ellipse([clogo - lr * 1.12, cy - lr * 1.12, clogo + lr * 1.12, cy + lr * 1.12], fill=(242, 242, 246))
            im.alpha_composite(e, (int(s2(clogo) - e.width / 2), int(s2(cy) - e.height / 2)))
        else:
            S.put_logo(im, s2(clogo), s2(cy), s2(lr * 0.9), None, s2(lr), 2); d = SD(im); S.initials(d.d, s2(clogo), s2(cy), name, s2(lr * 1.6))
        d = SD(im)
        fs = ufs
        d.text((cname, cy), name, font=FF("Poppins-Bold.ttf", fs), fill=(255, 255, 255), anchor="lm")
        d.text((cP, cy), str(r["mp"]), font=numf, fill=(255, 255, 255), anchor="mm")
        gd = r["gd"]; d.text((cGD, cy), f"{gd:+d}" if gd else "0", font=numf, fill=(255, 255, 255), anchor="mm")
        d.text((cPTS, cy), str(r["pts"]), font=FF("Poppins-Bold.ttf", max(26, int(nsz * 1.15))), fill=(255, 255, 255), anchor="mm")
    d.text((cPTS, hy), "PTS", font=FF("Poppins-Bold.ttf", 30), fill=(255, 255, 255), anchor="mm")
    # ---- footer: league tagline + brand mark
    d.line([(200, 1318), (330, 1318)], fill=(255, 255, 255), width=2); d.line([(750, 1318), (880, 1318)], fill=(255, 255, 255), width=2)
    def spaced(t, y, fnt, x0=540):
        w = sum(d.textlength(c, font=fnt) + 8 for c in t) - 8; x = x0 - w / 2
        for c in t: d.text((x, y), c, font=fnt, fill=(235, 235, 245), anchor="lm"); x += d.textlength(c, font=fnt) + 8
    spaced(cfg["name"], 1312, FF("Poppins-Bold.ttf", 22)); spaced(cfg["tag"], 1338, FF("Poppins-Bold.ttf", 17))
    S.infinity(d.d, s2(70), s2(1315), s2(15), S.GOLD, s2(5))
    d.text((97, 1305), "INFINITE", font=S.F("ExtraBold", s2(22)), fill=(255, 255, 255), anchor="lm"); d.text((97, 1327), "SPORT", font=S.F("ExtraBold", s2(22)), fill=S.GOLD, anchor="lm")
    return im.convert("RGB")
