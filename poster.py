"""Poster format (Dec 2026): league logo + big title, season | matchweek, one clean table (#, club, P, GD, Pts)
over a stadium-night background with the league's trophy on the left. Used for the four big leagues."""
import io, base64, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import stadium as S
W, H = S.W, S.H
F, PF = S.F, S.PF
LEAGUES = {
    "eng.1": dict(title="Premier League", base=((8, 6, 40), (26, 12, 84)), acc=(120, 60, 230), hi=(70, 28, 160), ray=(70, 20, 150)),
    "esp.1": dict(title="La Liga", base=((8, 10, 40), (24, 22, 80)), acc=(255, 110, 60), hi=(150, 50, 40), ray=(190, 60, 40)),
    "ger.1": dict(title="Bundesliga", base=((22, 6, 14), (70, 12, 24)), acc=(230, 40, 50), hi=(140, 20, 34), ray=(170, 20, 34)),
    "tur.1": dict(title="Süper Lig", base=((26, 6, 12), (80, 10, 22)), acc=(235, 40, 55), hi=(150, 18, 34), ray=(190, 20, 40)),
}
SEASON = "2026-27"
YEL = (255, 235, 0)


def background(lg, cfg):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    c1, c2 = cfg["base"]
    for y in range(H):
        k = y / H; d.line([(0, y), (W, y)], fill=S.grad(c1, c2, min(1, k * 1.1)))
    rnd = random.Random(3); bk = Image.new("RGB", (W, H)); bd = ImageDraw.Draw(bk)
    for _ in range(55):
        x, y, r = rnd.randint(0, W), rnd.randint(0, H * 2 // 3), rnd.randint(4, 18); c = rnd.randint(22, 60)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=(c, c // 2 + 8, c + 22))
    im = ImageChops.add(im, bk.filter(ImageFilter.GaussianBlur(4)))
    ac = Image.new("RGB", (W, H)); ad = ImageDraw.Draw(ac)
    for x0, w in ((780, 40), (860, 26), (930, 60)):
        ad.polygon([(x0, 0), (x0 + w, 0), (x0 + w - 170, 170), (x0 - 170, 170)], fill=cfg["ray"])
    im = ImageChops.add(im, ac.filter(ImageFilter.GaussianBlur(3)))
    try:
        from poster_assets import TROPHY
        if lg in TROPHY:
            st = Image.open(io.BytesIO(base64.b64decode(TROPHY[lg]))).convert("RGB")
            st = st.resize((250, int(st.height * 250 / st.width)), Image.LANCZOS)
            m = Image.new("L", st.size, 255); md = ImageDraw.Draw(m)
            for x in range(st.width - 60, st.width): md.line([(x, 0), (x, st.height)], fill=int(255 * (st.width - x) / 60))
            for y in range(0, 80): md.line([(0, y), (st.width, y)], fill=min(255, int(255 * y / 80)))
            im.paste(st, (0, H - st.height), m)
    except Exception:
        pass
    return im.convert("RGBA")


def paste_fit(im, logo, cx, cy, box):
    lg = S.trim(logo).convert("RGBA") if hasattr(S, "trim") else logo.convert("RGBA")
    k = box / max(lg.width, lg.height)
    lg = lg.resize((max(1, int(lg.width * k)), max(1, int(lg.height * k))), Image.LANCZOS)
    im.alpha_composite(lg, (int(cx - lg.width / 2), int(cy - lg.height / 2)))


def is_dark(logo):
    px = [p for p in logo.convert("RGBA").resize((40, 40)).getdata() if p[3] > 120]
    return bool(px) and sum(0.3 * p[0] + 0.6 * p[1] + 0.1 * p[2] for p in px) / len(px) < 110


def render(lg, rows, fetch=None, matchweek=None, stats=None):
    cfg = LEAGUES[lg]; st = S.STYLE[lg]
    im = background(lg, cfg); d = ImageDraw.Draw(im)
    n = len(rows)
    mw = matchweek or max(r["mp"] for r in rows)
    # ---- header
    elogo = fetch(S.LEAGUE_LOGO.format(id=st["emblem"]), 400) if fetch else None
    if elogo is not None:
        if is_dark(elogo):
            d.ellipse([50, 40, 230, 220], fill=(255, 255, 255)); paste_fit(im, elogo, 140, 130, 130)
        else:
            paste_fit(im, elogo, 140, 130, 180)
    else:
        d.ellipse([50, 40, 230, 220], fill=(255, 255, 255)); S.ball(d, 140, 130, 60)
    d = ImageDraw.Draw(im)
    d.line([(262, 52), (262, 208)], fill=(255, 255, 255), width=3)
    title = cfg["title"]; sz = 108
    while d.textlength(title, font=PF(sz)) > 760 and sz > 40: sz -= 2
    d.text((296, 108), title, font=PF(sz), fill=(255, 255, 255), anchor="lm")
    f1 = F("ExtraBold", 54); f2 = F("ExtraBold", 60)
    d.text((296, 190), SEASON.replace("-", " - "), font=f1, fill=(255, 255, 255), anchor="lm")
    sx = 296 + d.textlength(SEASON.replace("-", " - "), font=f1) + 26
    d.line([(sx, 160), (sx, 218)], fill=(255, 255, 255), width=3)
    d.text((sx + 26, 190), f"Matchweek {mw}", font=f2, fill=YEL, anchor="lm")
    # ---- table
    X0, X1, Y0, Y1 = 262, 1058, 252, 1302
    tb = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tb)
    td.rounded_rectangle([X0, Y0, X1, Y1], 20, fill=(6, 8, 30, 215), outline=cfg["acc"] + (255,), width=3)
    glow = tb.filter(ImageFilter.GaussianBlur(8)); im.alpha_composite(glow); im.alpha_composite(tb); d = ImageDraw.Draw(im)
    HH = 62; ry0 = Y0 + HH + 6
    RH = (Y1 - 8 - ry0) // n
    cols = dict(pos=304, P=776, GD=884, PTS=990)
    hf = F("Bold", 36)
    for k, lbl in (("pos", "#"), ("P", "P"), ("GD", "GD")): d.text((cols[k], Y0 + HH // 2 + 4), lbl, font=hf, fill=(235, 235, 255), anchor="mm")
    d.text((cols["PTS"], Y0 + HH // 2 + 4), "Pts", font=F("ExtraBold", 40), fill=YEL, anchor="mm")
    d.text((420, Y0 + HH // 2 + 4), "Club", font=hf, fill=(235, 235, 255), anchor="lm")
    got = 0
    nsz = max(26, min(40, int(RH * 0.72)))
    for i, r in enumerate(rows):
        y = ry0 + i * RH; cy = y + RH // 2
        if i == 0:
            hl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hl)
            for x in range(X0 + 6, X1 - 6):
                a = 200 - int(90 * abs((x - (X0 + X1) / 2)) / ((X1 - X0) / 2)); hd.line([(x, y), (x, y + RH - 1)], fill=cfg["hi"] + (a,))
            im.alpha_composite(hl); d = ImageDraw.Draw(im)
            d.line([(X0 + 6, y), (X1 - 6, y)], fill=cfg["acc"], width=2); d.line([(X0 + 6, y + RH - 1), (X1 - 6, y + RH - 1)], fill=cfg["acc"], width=2)
        elif i: d.line([(X0 + 12, y), (X1 - 12, y)], fill=(70, 70, 120), width=1)
        name = S.ALIAS.get(r.get("full") or r["team"], r.get("full") or r["team"]) if hasattr(S, "ALIAS") else (r.get("full") or r["team"])
        d.text((cols["pos"], cy), str(i + 1), font=F("ExtraBold", nsz), fill=(255, 255, 255), anchor="mm")
        lr = min(RH - 8, 46)
        logo = fetch(r.get("logo"), 200) if (fetch and r.get("logo")) else None
        if logo is None or is_dark(logo):
            d.ellipse([372 - lr / 2 - 3, cy - lr / 2 - 3, 372 + lr / 2 + 3, cy + lr / 2 + 3], fill=(255, 255, 255))
        if logo is not None: paste_fit(im, logo, 372, cy, lr); got += 1
        else: S.initials(d, 372, cy, name, lr)
        d = ImageDraw.Draw(im)
        fs = nsz
        while d.textlength(name, font=F("Bold", fs)) > 330 and fs > 16: fs -= 1
        d.text((420, cy), name, font=F("Bold", fs), fill=(255, 255, 255), anchor="lm")
        gd = r["gd"]
        d.text((cols["P"], cy), str(r["mp"]), font=F("Bold", nsz), fill=(255, 255, 255), anchor="mm")
        d.text((cols["GD"], cy), f"{gd:+d}" if gd else "0", font=F("Bold", nsz), fill=(255, 255, 255), anchor="mm")
        d.text((cols["PTS"], cy), str(r["pts"]), font=F("ExtraBold", nsz + 6), fill=YEL, anchor="mm")
    # ---- footer
    S.infinity(d, 420, 1326, 12, S.GOLD, 4)
    d.text((446, 1326), "FOLLOW INFINITE SPORT FOR MORE UPDATES", font=F("Bold", 22), fill=(215, 215, 240), anchor="lm")
    if stats is not None: stats["rows"] = n; stats["logos"] = got
    return im.convert("RGB")
