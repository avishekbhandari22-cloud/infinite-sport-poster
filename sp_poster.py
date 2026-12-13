"""Sports Premier (FootballforLife99) league table picture - Dec 2026.
Own look so it never matches Infinite Sport: black + gold, table on the LEFT, league trophy photo on the RIGHT,
Sports Premier crown mark. Same live data and HD photos (strips/<league>.jpg) as poster.py.
render_sp(lg, rows, fetch, season) -> RGB 1080x1350, or None if the league has no trophy photo."""
import os, io
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
import poster as P
import stadium as S

W, H = 1080, 1350
# league -> title lines, title style, footer name, photo width, cut (where the reference table started), logo band height
SPCFG = {
    "eng.1": dict(title=["Premier League"], style="up", name="PREMIER LEAGUE", sw=300, cut=252, tb=270),
    "esp.1": dict(title=["LALIGA"], style="it", name="LALIGA", sw=340, cut=325, tb=270),
    "ger.1": dict(title=["BUNDESLIGA"], style="it", name="BUNDESLIGA", sw=335, cut=295, tb=270),
    "tur.1": dict(title=["TURKISH", "SÜPER LIG"], style="it", name="TRENDYOL SÜPER LİG", sw=372, cut=340, tb=320),
    "ita.1": dict(title=["SERIE A"], style="it", name="SERIE A", sw=335, cut=327, tb=330),
    "fra.1": dict(title=["LIGUE 1"], style="it", name="LIGUE 1", sw=339, cut=331, tb=330),
    "ksa.1": dict(title=["SAUDI PRO", "LEAGUE"], style="it", name="ROSHN SAUDI PRO LEAGUE", sw=343, cut=335, tb=300),
    "uefa.champions": dict(title=["CHAMPIONS", "LEAGUE"], style="it", name="UEFA CHAMPIONS LEAGUE", sw=331, cut=323, tb=290, cup=True),
    "uefa.europa": dict(title=["EUROPA", "LEAGUE"], style="it", name="UEFA EUROPA LEAGUE", tw=400, sw=338, cut=330, tb=390, cup=True),
    "uefa.europa.conf": dict(title=["CONFERENCE", "LEAGUE"], style="it", name="UEFA CONFERENCE LEAGUE", tw=412, sw=360, cut=352, tb=390, cup=True),
}
GOLD = (232, 184, 70); GOLD2 = (150, 104, 24); CREAM = (255, 238, 190)


def _bg(lg, sw, cut, tb=270):
    p = os.path.join(P.HERE, "sp_strips", lg + ".jpg")
    if not os.path.exists(p): return None
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=S.grad((4, 4, 6), (34, 26, 10), min(1, y / H * 1.1)))
    ac = Image.new("RGB", (W, H)); ad = ImageDraw.Draw(ac)
    for x0, w in ((60, 30), (130, 18), (190, 44)):
        ad.polygon([(x0, 0), (x0 + w, 0), (x0 + w + 170, 170), (x0 + 170, 170)], fill=(70, 52, 12))
    im = ImageChops.add(im, ac.filter(ImageFilter.GaussianBlur(5))).convert("RGBA")
    st = Image.open(p).convert("RGB")
    if st.height != H: st = st.resize((round(st.width * H / st.height), H), Image.LANCZOS)
    sw = st.width  # the photo may be wider than the body crop so the league logo above stays whole
    st = ImageEnhance.Color(st).enhance(0.55)  # calmer colours so the gold theme leads
    def feather(img, left=48):
        m = Image.new("L", img.size, 255); md = ImageDraw.Draw(m)
        for x in range(left): md.line([(x, 0), (x, img.height)], fill=int(255 * x / left))
        return m
    body = st.crop((0, 0, cut, H))  # the photo's right edge shows part of the reference table: drop it
    vb = Image.new("L", body.size, 255); vd = ImageDraw.Draw(vb)
    for y in range(tb): vd.line([(0, y), (body.width, y)], fill=0 if y < tb - 60 else int(255 * (y - tb + 60) / 60))
    for y in range(H - 170, H): vd.line([(0, y), (body.width, y)], fill=max(0, int(255 * (H - 70 - y) / 100)))  # hide the reference's footer text
    im.paste(body, (W - body.width, 0), ImageChops.multiply(feather(body), vb))
    top = st.crop((0, 0, sw, tb)); tv = Image.new("L", top.size, 255); td = ImageDraw.Draw(tv)
    for y in range(tb - 60, tb): td.line([(0, y), (sw, y)], fill=int(255 * (tb - y) / 60))
    tm = ImageChops.multiply(feather(top), tv)  # league logo kept whole, cross-fading into the photo below
    im.paste(top, (W - sw, 0), tm)
    return im


def _crown(d, cx, cy, s, fill):
    d.polygon([(cx - s, cy + s * .5), (cx - s, cy - s * .35), (cx - s * .5, cy + s * .05), (cx, cy - s * .6),
               (cx + s * .5, cy + s * .05), (cx + s, cy - s * .35), (cx + s, cy + s * .5)], fill=fill)
    for x in (-s, 0, s): d.ellipse([cx + x - s * .16, cy - s * (.6 if x == 0 else .35) - s * .3, cx + x + s * .16, cy - s * (.6 if x == 0 else .35) + s * .02], fill=fill)


def render_sp(lg, rows, fetch, season="", matchweek=None):
    cfg = SPCFG.get(lg)
    if not cfg or not rows: return None
    rows = rows[:18] if cfg.get("cup") else rows  # cups: league-phase top 18 in one picture
    im = _bg(lg, cfg["sw"], cfg["cut"], cfg["tb"])
    if im is None: return None
    sw = cfg.get("tw", cfg["sw"])
    d = ImageDraw.Draw(im); n = len(rows); mw = matchweek or max(r["mp"] for r in rows)
    sep = W - sw - 14
    # ---- header (left)
    tf = (lambda s: P.F("InterDisplay-BlackItalic.otf", s)) if cfg["style"] == "it" else (lambda s: P.F("Poppins-Bold.ttf", s))
    lines = cfg["title"]; tx = 40; maxw = sep - tx - 24
    ys = [92] if len(lines) == 1 else [66, 142]
    for t, ty in zip(lines, ys):
        sz = 98 if len(lines) > 1 else 108
        while d.textlength(t, font=tf(sz)) > maxw and sz > 40: sz -= 2
        d.text((tx, ty), t, font=tf(sz), fill=(255, 255, 255), anchor="lm")
    sy = 182 if len(lines) == 1 else 212
    stx = P.season_text(season); sf = P.F("Poppins-Bold.ttf", 42)
    d.text((tx, sy), stx, font=sf, fill=CREAM, anchor="lm")
    sx = tx + d.textlength(stx, font=sf) + 20
    d.line([(sx, sy - 22), (sx, sy + 22)], fill=GOLD, width=3)
    mt = f"League phase • Matchday {mw}" if cfg.get("cup") else f"Matchweek {mw}"; mf = P.F("Poppins-Bold.ttf", 42)
    while sx + 20 + d.textlength(mt, font=mf) > sep - 10 and mf.size > 26: mf = P.F("Poppins-Bold.ttf", mf.size - 2)
    d.text((sx + 20, sy), mt, font=mf, fill=GOLD, anchor="lm")
    # ---- table panel (left, in front)
    X0, Y0, X1, Y1 = 24, sy + 44, W - cfg["sw"] + 90, 1278
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle([X0 - 4, Y0 - 4, X1 + 4, Y1 + 4], 22, outline=GOLD + (255,), width=12)
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
    pn = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pn)
    pd.rounded_rectangle([X0, Y0, X1, Y1], 18, fill=(8, 8, 10, 252))
    im.alpha_composite(pn); pn = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pn)
    HH = 58; ry0 = Y0 + HH; RH = (Y1 - 6 - ry0) / n
    for k in range(HH): pd.line([(X0, Y0 + k), (X1, Y0 + k)], fill=S.grad(GOLD, GOLD2, k / HH) + (255,))
    for i in range(n):
        if i % 2: pd.rectangle([X0 + 3, int(ry0 + i * RH), X1 - 3, int(ry0 + (i + 1) * RH)], fill=(255, 255, 255, 12))
    cpos, clogo, cname, cP, cGD, cPTS = X0 + 42, X0 + 106, X0 + 146, X1 - 226, X1 - 138, X1 - 50
    pd.rectangle([cPTS - 44, ry0, cPTS + 44, Y1 - 8], fill=(232, 184, 70, 26))
    im.alpha_composite(pn)
    bd = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(bd).rounded_rectangle([X0, Y0, X1, Y1], 18, outline=GOLD + (255,), width=3)
    im.alpha_composite(bd); d = ImageDraw.Draw(im)
    hf = P.F("Poppins-Bold.ttf", 28); hy = Y0 + HH // 2; ink = (14, 10, 4)
    d.text((cpos, hy), "#", font=hf, fill=ink, anchor="mm"); d.text((cname, hy), "Club", font=hf, fill=ink, anchor="lm")
    d.text((cP, hy), "P", font=hf, fill=ink, anchor="mm"); d.text((cGD, hy), "GD", font=hf, fill=ink, anchor="mm"); d.text((cPTS, hy), "Pts", font=hf, fill=ink, anchor="mm")
    nsz = max(26, min(38, int(RH * 0.74))); numf = P.F("Poppins-Bold.ttf", nsz); lr = RH * 0.42
    nm = [P.SHORT.get(t, t) for t in (P.ALIAS.get(r.get("full") or r["team"], r.get("full") or r["team"]) for r in rows)]
    namew = cP - 40 - cname; ufs = nsz
    while ufs > 14 and max(d.textlength(t, font=P.F("Poppins-Bold.ttf", ufs)) for t in nm) > namew: ufs -= 1
    for i, r in enumerate(rows):
        y = ry0 + i * RH; cy = int(y + RH / 2); top = i == 0
        if top:
            hl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
            for k in range(int(RH)): hd.line([(X0 + 3, int(y) + k), (X1 - 3, int(y) + k)], fill=S.grad((255, 214, 110), GOLD, k / RH) + (255,))
            im.alpha_composite(hl); d = ImageDraw.Draw(im)
        elif i: d.line([(X0 + 12, int(y)), (X1 - 12, int(y))], fill=(58, 52, 40), width=1)
        txt = ink if top else (255, 255, 255)
        logo = fetch(r.get("logo"), 120) if (fetch and r.get("logo")) else None
        d.text((cpos, cy), str(i + 1), font=numf, fill=txt, anchor="mm")
        if logo is not None:
            e = S.trim(logo); k = min(lr * 2 / e.width, lr * 2 / e.height)
            e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
            im.alpha_composite(e, (int(clogo - e.width / 2), int(cy - e.height / 2)))
        else:
            S.put_logo(im, clogo, cy, lr * 0.9, None, lr, 1); d = ImageDraw.Draw(im); S.initials(d, clogo, cy, nm[i], lr * 1.6)
        d = ImageDraw.Draw(im)
        d.text((cname, cy), nm[i], font=P.F("Poppins-Bold.ttf", ufs), fill=txt, anchor="lm")
        d.text((cP, cy), str(r["mp"]), font=numf, fill=txt, anchor="mm")
        gd = r["gd"]; d.text((cGD, cy), f"{gd:+d}" if gd else "0", font=numf, fill=txt, anchor="mm")
        d.text((cPTS, cy), str(r["pts"]), font=P.F("Poppins-Bold.ttf", max(26, int(nsz * 1.1))), fill=ink if top else GOLD, anchor="mm")
    # ---- footer: Sports Premier mark + league name
    _crown(d, 52, 1312, 18, GOLD)
    d.text((80, 1302), "SPORTS", font=S.F("ExtraBold", 22), fill=(255, 255, 255), anchor="lm")
    d.text((80, 1326), "PREMIER", font=S.F("ExtraBold", 22), fill=GOLD, anchor="lm")
    d.text(((X0 + X1) // 2 + 60, 1314), cfg["name"] + "  •  LIVE TABLE", font=P.F("Poppins-Bold.ttf", 20), fill=CREAM, anchor="mm")
    return im.convert("RGB")
