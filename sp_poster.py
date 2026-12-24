"""Sports Premier (FootballforLife99) league table picture - Dec 2026.
Own look so it never matches Infinite Sport: black + gold, table on the LEFT, league trophy photo on the RIGHT,
Sports Premier crown mark. Same live data and HD photos (strips/<league>.jpg) as poster.py.
render_sp(lg, rows, fetch, season) -> RGB 2160x2700 (drawn at 2x for a sharp picture; layout written in 1080x1350 units), or None if the league has no trophy photo."""
import os, io
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
import poster as P
import stadium as S

W, H = 1080, 1350
# league -> title lines, title style, footer name, photo width, cut (where the reference table started), logo band height
SPCFG = {
    "eng.1": dict(title=["Premier League"], style="up", name="PREMIER LEAGUE", sw=300, cut=252, tb=270),
    "esp.1": dict(title=["LALIGA"], style="it", name="LALIGA", sw=340, cut=325, tb=270, bot=360, sat=0.95, bg=((200, 22, 38), (112, 6, 18)), stripe=(90, 20, 10)),  # Dec 13: hide the 2nd logo at the bottom, calmer red
    "ger.1": dict(title=["BUNDESLIGA"], style="it", name="BUNDESLIGA", sw=335, cut=295, tb=270),
    "tur.1": dict(title=["TURKISH", "SÜPER LIG"], style="it", name="TRENDYOL SÜPER LİG", sw=372, cut=340, tb=320),
    "ita.1": dict(title=["SERIE A"], style="it", name="SERIE A", sw=335, cut=327, tb=330),
    "fra.1": dict(title=["LIGUE 1"], style="it", name="LIGUE 1", sw=339, cut=331, tb=330),
    "ksa.1": dict(title=["SAUDI PRO", "LEAGUE"], style="it", name="ROSHN SAUDI PRO LEAGUE", sw=343, cut=335, tb=300),
    "por.1": dict(title=["LIGA", "PORTUGAL"], style="it", name="LIGA PORTUGAL", sw=340, cut=340, tb=230, bg=((4, 60, 38), (120, 14, 24)), stripe=(10, 70, 40)),
    "uefa.champions": dict(title=["CHAMPIONS", "LEAGUE"], style="it", name="UEFA CHAMPIONS LEAGUE", sw=331, cut=323, tb=290, cup=True),
    "uefa.europa": dict(title=["EUROPA", "LEAGUE"], style="it", name="UEFA EUROPA LEAGUE", tw=400, sw=338, cut=330, tb=390, cup=True),
    "uefa.europa.conf": dict(title=["CONFERENCE", "LEAGUE"], style="it", name="UEFA CONFERENCE LEAGUE", tw=412, sw=360, cut=352, tb=390, cup=True),
}
GOLD = (255, 198, 40); GOLD2 = (210, 136, 12); CREAM = (255, 240, 200)  # Dec 13: richer, more saturated gold; CREAM = (255, 240, 200)
K = 2                      # draw everything at 2x: 2160 x 2700
W, H = 1080, 1350          # layout units
def s(v): return int(round(v * K))
def FP(name, size): return P.F(name, max(6, s(size)))


def _bg(lg, cut, tb):
    p = os.path.join(P.HERE, "sp_strips", lg + ".jpg")
    if not os.path.exists(p): return None
    im = Image.new("RGB", (s(W), s(H))); d = ImageDraw.Draw(im)
    for y in range(s(H)):  # lighter charcoal-to-bronze, not near-black
        d.line([(0, y), (s(W), y)], fill=S.grad(*SPCFG.get(lg, {}).get("bg", ((16, 16, 34), (110, 66, 6))), min(1, y / s(H) * 1.1)))
    ac = Image.new("RGB", (s(W), s(H))); ad = ImageDraw.Draw(ac)
    for x0, w in ((60, 30), (130, 18), (190, 44)):
        ad.polygon([(s(x0), 0), (s(x0 + w), 0), (s(x0 + w + 170), s(170)), (s(x0 + 170), s(170))], fill=SPCFG.get(lg, {}).get("stripe", (80, 60, 16)))
    im = ImageChops.add(im, ac.filter(ImageFilter.GaussianBlur(s(5)))).convert("RGBA")
    st = Image.open(p).convert("RGB")
    st = st.resize((round(st.width * s(H) / st.height), s(H)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    st = ImageEnhance.Contrast(ImageEnhance.Color(st).enhance(SPCFG.get(lg, {}).get("sat", 1.3))).enhance(1.08)
    sw = st.width; cut = s(cut); tb = s(tb); fe = s(48)
    def feather(img):
        m = Image.new("L", img.size, 255); md = ImageDraw.Draw(m)
        for x in range(fe): md.line([(x, 0), (x, img.height)], fill=int(255 * x / fe))
        return m
    body = st.crop((0, 0, cut, s(H)))  # the photo's right edge shows part of the reference table: drop it
    vb = Image.new("L", body.size, 255); vd = ImageDraw.Draw(vb); f6 = s(60)
    for y in range(tb): vd.line([(0, y), (body.width, y)], fill=0 if y < tb - f6 else int(255 * (y - tb + f6) / f6))
    bot = SPCFG.get(lg, {}).get("bot", 170)
    for y in range(s(H) - s(bot), s(H)): vd.line([(0, y), (body.width, y)], fill=max(0, min(255, int(255 * (s(H) - s(bot - 100) - y) / s(100)))))
    im.paste(body, (s(W) - body.width, 0), ImageChops.multiply(feather(body), vb))
    top = st.crop((0, 0, sw, tb)); tv = Image.new("L", top.size, 255); td = ImageDraw.Draw(tv)
    for y in range(tb - f6, tb): td.line([(0, y), (sw, y)], fill=int(255 * (tb - y) / f6))
    im.paste(top, (s(W) - sw, 0), ImageChops.multiply(feather(top), tv))
    return im


def _crown(d, cx, cy, r, fill):
    cx, cy, r = s(cx), s(cy), s(r)
    d.polygon([(cx - r, cy + r * .5), (cx - r, cy - r * .35), (cx - r * .5, cy + r * .05), (cx, cy - r * .6),
               (cx + r * .5, cy + r * .05), (cx + r, cy - r * .35), (cx + r, cy + r * .5)], fill=fill)
    for x, h in ((-r, .35), (0, .6), (r, .35)):
        d.ellipse([cx + x - r * .16, cy - r * h - r * .3, cx + x + r * .16, cy - r * h + r * .02], fill=fill)


def render_sp(lg, rows, fetch, season="", matchweek=None):
    cfg = SPCFG.get(lg)
    if not cfg or not rows: return None
    rows = rows[:18] if cfg.get("cup") else rows
    im = _bg(lg, cfg["cut"], cfg["tb"])
    if im is None: return None
    tw = cfg.get("tw", cfg["sw"])
    d = ImageDraw.Draw(im); n = len(rows); mw = matchweek or max(r["mp"] for r in rows)
    sep = W - tw - 14
    # ---- header (left)
    tf = (lambda z: FP("InterDisplay-BlackItalic.otf", z)) if cfg["style"] == "it" else (lambda z: FP("Poppins-Bold.ttf", z))
    lines = cfg["title"]; tx = 40; maxw = sep - tx - 24
    ys = [92] if len(lines) == 1 else [66, 142]
    for t, ty in zip(lines, ys):
        sz = 98 if len(lines) > 1 else 108
        while d.textlength(t, font=tf(sz)) / K > maxw and sz > 40: sz -= 2
        d.text((s(tx), s(ty)), t, font=tf(sz), fill=(255, 255, 255), anchor="lm")
    sy = 182 if len(lines) == 1 else 212
    stx = P.season_text(season); sf = FP("Poppins-Bold.ttf", 42)
    d.text((s(tx), s(sy)), stx, font=sf, fill=(255, 255, 255), anchor="lm")
    sx = tx + d.textlength(stx, font=sf) / K + 20
    d.line([(s(sx), s(sy - 22)), (s(sx), s(sy + 22))], fill=GOLD, width=s(3))
    mt = f"League phase • Matchday {mw}" if cfg.get("cup") else f"Matchweek {mw}"; ms = 42
    while (sx + 20 + d.textlength(mt, font=FP("Poppins-Bold.ttf", ms)) / K > sep - 10) and ms > 26: ms -= 2
    d.text((s(sx + 20), s(sy)), mt, font=FP("Poppins-Bold.ttf", ms), fill=GOLD, anchor="lm")
    # ---- table panel (left, in front)
    X0, Y0, X1, Y1 = 24, sy + 44, W - cfg["sw"] + 90, 1278
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle([s(X0 - 4), s(Y0 - 4), s(X1 + 4), s(Y1 + 4)], s(22), outline=GOLD + (255,), width=s(12))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(s(14))))
    pn = Image.new("RGBA", im.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(pn)
    pd.rounded_rectangle([s(X0), s(Y0), s(X1), s(Y1)], s(18), fill=(22, 24, 34, 248))  # slate panel, lighter than before
    im.alpha_composite(pn); pn = Image.new("RGBA", im.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(pn)
    HH = 58; ry0 = Y0 + HH; RH = (Y1 - 6 - ry0) / n
    # header bar: deep charcoal with gold letters + gold underline (so it never looks like the 1st-place row)
    pd.rounded_rectangle([s(X0), s(Y0), s(X1), s(Y0 + HH)], s(18), fill=(10, 11, 16, 255))
    pd.rectangle([s(X0), s(Y0 + HH - 20), s(X1), s(Y0 + HH)], fill=(10, 11, 16, 255))
    pd.rectangle([s(X0), s(Y0 + HH - 3), s(X1), s(Y0 + HH)], fill=GOLD + (255,))
    for i in range(n):
        if i % 2: pd.rectangle([s(X0 + 3), s(ry0 + i * RH), s(X1 - 3), s(ry0 + (i + 1) * RH)], fill=(255, 255, 255, 16))
    cpos, clogo, cname, cP, cGD, cPTS = X0 + 42, X0 + 106, X0 + 146, X1 - 226, X1 - 138, X1 - 50
    pd.rectangle([s(cPTS - 44), s(ry0 + RH), s(cPTS + 44), s(Y1 - 8)], fill=(240, 192, 74, 30))
    im.alpha_composite(pn)
    bd = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(bd).rounded_rectangle([s(X0), s(Y0), s(X1), s(Y1)], s(18), outline=GOLD + (255,), width=s(3))
    im.alpha_composite(bd); d = ImageDraw.Draw(im)
    hy = Y0 + HH / 2 - 1; hf = FP("Poppins-Bold.ttf", 27)
    for x, t, a in ((cpos, "#", "mm"), (cname, "CLUB", "lm"), (cP, "P", "mm"), (cGD, "GD", "mm"), (cPTS, "PTS", "mm")):
        d.text((s(x), s(hy)), t, font=hf, fill=GOLD, anchor=a)
    nsz = max(26, min(38, int(RH * 0.74))); lr = RH * 0.42
    nm = [P.SHORT.get(t, t) for t in (P.ALIAS.get(r.get("full") or r["team"], r.get("full") or r["team"]) for r in rows)]
    namew = cP - 40 - cname; ufs = nsz
    while ufs > 14 and max(d.textlength(t, font=FP("Poppins-Bold.ttf", ufs)) / K for t in nm) > namew: ufs -= 1
    for i, r in enumerate(rows):
        y = ry0 + i * RH; cy = y + RH / 2; top = i == 0
        if top:  # 1st place: bright gold bar with glow, dark letters, crown at the left edge
            hl = Image.new("RGBA", im.size, (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
            hd.rounded_rectangle([s(X0 + 6), s(y + 3), s(X1 - 6), s(y + RH - 2)], s(10), fill=(255, 214, 90, 255))
            glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).rounded_rectangle([s(X0 + 6), s(y + 3), s(X1 - 6), s(y + RH - 2)], s(10), fill=(255, 200, 60, 200))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(s(9))))
            g2 = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd2 = ImageDraw.Draw(g2)
            for k in range(s(RH - 5)):
                gd2.line([(s(X0 + 6), s(y + 3) + k), (s(X1 - 6), s(y + 3) + k)], fill=S.grad((255, 222, 80), (240, 150, 0), k / s(RH - 5)) + (255,))
            m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([s(X0 + 6), s(y + 3), s(X1 - 6), s(y + RH - 2)], s(10), fill=255)
            im.paste(g2, (0, 0), m); d = ImageDraw.Draw(im)
        elif i > 1:
            d.line([(s(X0 + 12), s(y)), (s(X1 - 12), s(y))], fill=(64, 66, 80), width=s(1))
        txt = (24, 16, 4) if top else (255, 255, 255)
        numf = FP("Poppins-Bold.ttf", nsz)
        logo = fetch(r.get("logo"), 240) if (fetch and r.get("logo")) else None
        d.text((s(cpos), s(cy)), str(i + 1), font=numf, fill=txt, anchor="mm")
        if logo is not None:
            e = S.trim(logo); kk = min(s(lr * 2) / e.width, s(lr * 2) / e.height)
            e = e.resize((max(1, int(e.width * kk)), max(1, int(e.height * kk))), Image.LANCZOS)
            px = [p for p in e.resize((24, 24)).getdata() if p[3] > 128]
            if px and sum(0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2] for p in px) / len(px) < 70:  # dark crest (e.g. Spurs): white disc behind it
                ImageDraw.Draw(im).ellipse([s(clogo - lr * 1.12), s(cy - lr * 1.12), s(clogo + lr * 1.12), s(cy + lr * 1.12)], fill=(242, 242, 246))
            im.alpha_composite(e, (int(s(clogo) - e.width / 2), int(s(cy) - e.height / 2)))
        else:
            S.put_logo(im, s(clogo), s(cy), s(lr * 0.9), None, s(lr), s(1)); d = ImageDraw.Draw(im); S.initials(d, s(clogo), s(cy), nm[i], s(lr * 1.6))
        d = ImageDraw.Draw(im)
        d.text((s(cname), s(cy)), nm[i], font=FP("Poppins-Bold.ttf", ufs), fill=txt, anchor="lm")
        d.text((s(cP), s(cy)), str(r["mp"]), font=numf, fill=txt, anchor="mm")
        gd = r["gd"]; d.text((s(cGD), s(cy)), f"{gd:+d}" if gd else "0", font=numf, fill=txt, anchor="mm")
        d.text((s(cPTS), s(cy)), str(r["pts"]), font=FP("Poppins-Bold.ttf", max(26, int(nsz * 1.12))), fill=(24, 16, 4) if top else GOLD, anchor="mm")
    # ---- footer: Sports Premier mark + league name
    _crown(d, 52, 1312, 18, GOLD)
    d.text((s(80), s(1302)), "SPORTS", font=S.F("ExtraBold", s(22)), fill=(255, 255, 255), anchor="lm")
    d.text((s(80), s(1326)), "PREMIER", font=S.F("ExtraBold", s(22)), fill=GOLD, anchor="lm")
    d.text((s((X0 + X1) // 2 + 60), s(1314)), cfg["name"] + "  •  LIVE TABLE", font=FP("Poppins-Bold.ttf", 20), fill=CREAM, anchor="mm")
    im = im.convert("RGB")
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.12)).enhance(1.04)  # Dec 13: final +12% colour pop
