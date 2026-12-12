"""Poster-style league table (Dec 2026): the league's trophy photo strip on the left, big title + season | matchweek on top,
one clean table panel (# / club / P / GD / Pts) with live data. Backgrounds/strips live in poster_bg.py (one per league).
render_poster(lg, rows, fetch, season, matchweek) -> RGB 1080x1350, or None if the league has no strip yet."""
import base64, io, os, re, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance
import stadium as S

W, H = 1080, 1350
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "fonts") + os.sep
GOLDY = (255, 236, 0)
ORANGE = dict(acc=(255, 150, 40), hi=(168, 84, 8), c1=(10, 6, 4), c2=(52, 26, 6), ray=(70, 36, 8), hue=0.075)
TEAL = dict(acc=(40, 205, 200), hi=(12, 120, 125), c1=(3, 10, 14), c2=(6, 44, 54), ray=(10, 70, 80), hue=0.5)
GREEN = dict(acc=(70, 215, 105), hi=(24, 130, 60), c1=(3, 10, 6), c2=(8, 46, 24), ray=(12, 76, 40), hue=0.33)
CFG = {
    "eng.1": dict(title=["Premier League"], style="up", sw=300, sep=318, tx=352, ty=[108], sy=192, tag="MORE THAN A LEAGUE", name="PREMIER LEAGUE",
                  panel=(256, 246, 1054, 1262), cols=(306, 392, 452, 790, 893, 995),
                  acc=(120, 70, 255), hi=(88, 40, 190), c1=(8, 6, 40), c2=(28, 12, 88), ray=(70, 24, 150)),
    "tur.1": dict(title=["TURKISH", "SÜPER LIG"], style="it", sw=372, sep=416, tx=464, ty=[70, 150], sy=219, tag="DAHA FAZLASI İÇİN", name="TRENDYOL SÜPER LİG",
                  panel=(344, 272, 1064, 1242), cols=(398, 481, 535, 802, 895, 1001), **ORANGE),
    "esp.1": dict(title=["LALIGA"], style="it", sw=340, sep=368, tx=424, ty=[92], sy=190, tag="MORE THAN A LEAGUE", name="LALIGA",
                  panel=(329, 247, 1064, 1239), cols=(384, 462, 517, 802, 897, 1001), **TEAL),
    "ger.1": dict(title=["BUNDESLIGA"], style="it", sw=335, sep=358, tx=395, ty=[101], sy=183, tag="MORE THAN FOOTBALL", name="BUNDESLIGA",
                  panel=(299, 258, 1056, 1239), cols=(346, 424, 481, 795, 893, 996), **GREEN),
}
ALIAS = {"Manchester City": "Man City", "Manchester United": "Man United", "Wolverhampton Wanderers": "Wolves",
         "Brighton & Hove Albion": "Brighton", "Tottenham Hotspur": "Tottenham", "AFC Bournemouth": "Bournemouth",
         "Nottingham Forest": "Nottm Forest", "Borussia Mönchengladbach": "Borussia M'gladbach", "Atlético Madrid": "Atlético Madrid"}


SHORT = {"Borussia M'gladbach": "M'gladbach", "Istanbul Basaksehir": "Basaksehir", "Newcastle United": "Newcastle", "Caykur Rizespor": "Rizespor", "Racing Santander": "Santander", "Eintracht Frankfurt": "Frankfurt", "Borussia Dortmund": "Dortmund", "Bayern Munich": "Bayern", "Bayer Leverkusen": "Leverkusen", "Genclerbirligi": "Genclerbirligi", "Atletico Madrid": "Atletico Madrid"}


def F(name, s): return ImageFont.truetype(FD + name, s)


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
    try:
        import poster_bg
        raw = poster_bg.BG.get(lg)
    except Exception:
        raw = None
    if not raw: return None
    st = Image.open(io.BytesIO(base64.b64decode(raw))).convert("RGB").resize((cfg["sw"], H), Image.BICUBIC)
    st = st.filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
    if cfg.get("hue"):  # move only the red pixels of the photo to this league's colour (gold/silver trophy stays)
        sh = int(cfg["hue"] * 256); hh, ss, vv = st.convert("HSV").split()
        lut = [(i + sh) % 256 if (i < 14 or i > 238) else i for i in range(256)]
        hh = Image.composite(hh.point(lut), hh, ss.point([255 if i > 70 else 0 for i in range(256)]))
        st = Image.merge("HSV", (hh, ss, vv)).convert("RGB")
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
    d = ImageDraw.Draw(im); n = len(rows); mw = matchweek or max(r["mp"] for r in rows)
    # ---- header
    d.line([(cfg["sep"], 48), (cfg["sep"], 226)], fill=(255, 255, 255, 235), width=4)
    tf = (lambda s: F("InterDisplay-BlackItalic.otf", s)) if cfg["style"] == "it" else (lambda s: F("Poppins-Bold.ttf", s))
    maxw = 1050 - cfg["tx"]
    for t, ty in zip(cfg["title"], cfg["ty"]):
        sz = 98 if len(cfg["title"]) > 1 else 112
        while d.textlength(t, font=tf(sz)) > maxw and sz > 40: sz -= 2
        d.text((cfg["tx"], ty), t, font=tf(sz), fill=(255, 255, 255), anchor="lm")
    st = season_text(season); sf = F("Poppins-Bold.ttf", 46); sy = cfg["sy"]
    d.text((cfg["tx"], sy), st, font=sf, fill=(255, 255, 255), anchor="lm")
    sx = cfg["tx"] + d.textlength(st, font=sf) + 24
    d.line([(sx, sy - 24), (sx, sy + 24)], fill=(255, 255, 255), width=3)
    mt = f"Matchweek {mw}"; mf = F("Poppins-Bold.ttf", 46)
    while sx + 24 + d.textlength(mt, font=mf) > 1062 and mf.size > 28: mf = F("Poppins-Bold.ttf", mf.size - 2)
    d.text((sx + 24, sy), mt, font=mf, fill=GOLDY, anchor="lm")
    # ---- panel
    X0, Y0, X1, Y1 = cfg["panel"]
    pn = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pn)
    pd.rounded_rectangle([X0, Y0, X1, Y1], 20, fill=(5, 5, 22, 246), outline=cfg["acc"] + (255,), width=3)
    im.alpha_composite(pn.filter(ImageFilter.GaussianBlur(8))); im.alpha_composite(pn); d = ImageDraw.Draw(im)
    cpos, clogo, cname, cP, cGD, cPTS = cfg["cols"]
    HH = 62; ry0 = Y0 + HH; RH = (Y1 - 6 - ry0) / n
    hf = F("Poppins-Bold.ttf", 30); hy = Y0 + HH // 2
    d.text((cpos, hy), "#", font=hf, fill=(255, 255, 255), anchor="mm"); d.text((cname + 8, hy), "Club", font=hf, fill=(255, 255, 255), anchor="lm")
    d.text((cP, hy), "P", font=hf, fill=(255, 255, 255), anchor="mm"); d.text((cGD, hy), "GD", font=hf, fill=(255, 255, 255), anchor="mm")
    d.text((cPTS, hy), "Pts", font=F("Poppins-Bold.ttf", 32), fill=GOLDY, anchor="mm")
    d.line([(X0 + 14, Y0 + HH), (X1 - 14, Y0 + HH)], fill=cfg["acc"], width=2)
    nsz = max(24, min(36, int(RH * 0.70))); numf = F("Poppins-Bold.ttf", nsz); lr = RH * 0.40
    namew = cP - 46 - cname
    nm = [SHORT.get(t, t) for t in (ALIAS.get(r.get("full") or r["team"], r.get("full") or r["team"]) for r in rows)]
    ufs = nsz
    while ufs > 14 and max(d.textlength(t, font=F("Poppins-Bold.ttf", ufs)) for t in nm) > namew: ufs -= 1
    for i, r in enumerate(rows):
        y = ry0 + i * RH; cy = int(y + RH / 2)
        if i == 0:
            hl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
            for k in range(int(RH)): hd.line([(X0 + 3, int(y) + k), (X1 - 3, int(y) + k)], fill=cfg["hi"] + (235,))
            im.alpha_composite(hl); d = ImageDraw.Draw(im)
        elif i: d.line([(X0 + 14, int(y)), (X1 - 14, int(y))], fill=(80, 70, 110), width=1)
        name = r.get("full") or r["team"]; name = ALIAS.get(name, name); name = SHORT.get(name, name)
        logo = fetch(r.get("logo"), 120) if (fetch and r.get("logo")) else None
        d.text((cpos, cy), str(i + 1), font=numf, fill=(255, 255, 255), anchor="mm")
        if logo is not None:
            e = S.trim(logo); k = min(lr * 2 / e.width, lr * 2 / e.height)
            e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
            im.alpha_composite(e, (int(clogo - e.width / 2), int(cy - e.height / 2)))
        else:
            S.put_logo(im, clogo, cy, lr * 0.9, None, lr, 1); d = ImageDraw.Draw(im); S.initials(d, clogo, cy, name, lr * 1.6)
        d = ImageDraw.Draw(im)
        fs = ufs
        d.text((cname, cy), name, font=F("Poppins-Bold.ttf", fs), fill=(255, 255, 255), anchor="lm")
        d.text((cP, cy), str(r["mp"]), font=numf, fill=(255, 255, 255), anchor="mm")
        gd = r["gd"]; d.text((cGD, cy), f"{gd:+d}" if gd else "0", font=numf, fill=(255, 255, 255), anchor="mm")
        d.text((cPTS, cy), str(r["pts"]), font=F("Poppins-Bold.ttf", max(26, int(nsz * 1.12))), fill=GOLDY, anchor="mm")
    # ---- footer: league tagline + brand mark
    d.line([(200, 1318), (330, 1318)], fill=(255, 255, 255), width=2); d.line([(750, 1318), (880, 1318)], fill=(255, 255, 255), width=2)
    def spaced(t, y, fnt, x0=540):
        w = sum(d.textlength(c, font=fnt) + 8 for c in t) - 8; x = x0 - w / 2
        for c in t: d.text((x, y), c, font=fnt, fill=(235, 235, 245), anchor="lm"); x += d.textlength(c, font=fnt) + 8
    spaced(cfg["name"], 1312, F("Poppins-Bold.ttf", 22)); spaced(cfg["tag"], 1338, F("Poppins-Bold.ttf", 17))
    S.infinity(d, 70, 1315, 15, S.GOLD, 5)
    d.text((97, 1305), "INFINITE", font=S.F("ExtraBold", 22), fill=(255, 255, 255), anchor="lm"); d.text((97, 1327), "SPORT", font=S.F("ExtraBold", 22), fill=S.GOLD, anchor="lm")
    return im.convert("RGB")
