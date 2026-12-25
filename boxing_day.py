"""One-off, 25 Dec 2026 (Amisha): Premier League fixtures poster with a special Boxing Day top, for both pages.
Only the top of the picture differs; the match rows are each page's normal design. The regular scripts are not changed.
  python boxing_day.py --page is|sp [--dry-run]"""
import argparse, datetime as dt, os, sys
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import standings_post as sp, stadium as S, fixtures as FX, sp_fixtures as X

LG = "eng.1"
BIG = "BOXING DAY  •  26 DECEMBER 2026"


def top_is(im, ms, mw):
    """Infinite Sport: purple top, wide gold Boxing Day banner."""
    k = 2; z = lambda v: int(round(v * k)); WW = im.width; F, PF = FX.F, FX.PF
    bg = FX.background().resize(im.size, Image.LANCZOS).convert("RGBA")
    out = im.convert("RGBA"); out.paste(bg.crop((0, 0, WW, z(219))), (0, 0)); d = ImageDraw.Draw(out)
    FX.put_logo(out, z(78), z(56), z(44), sp.fetch_logo(FX.LEAGUE_LOGO.format(id=FX.STYLE[LG]["emblem"]), 500), z(66), z(3))
    d = ImageDraw.Draw(out)
    a, b, s = "Premier League ", "RETURNS", 60
    while d.textlength(a + b, font=PF(z(s))) > z(700): s -= 1
    d.text((z(140), z(58)), a, font=PF(z(s)), fill=(255, 255, 255), anchor="lm")
    d.text((z(140) + d.textlength(a, font=PF(z(s))), z(58)), b, font=PF(z(s)), fill=FX.GOLD, anchor="lm")
    FX.infinity(d, z(893), z(56), z(17), FX.GOLD, z(5))
    d.text((z(928), z(43)), "INFINITE", font=F("ExtraBold", z(28)), fill=(255, 255, 255), anchor="lm")
    d.text((z(928), z(71)), "SPORT", font=F("ExtraBold", z(28)), fill=FX.GOLD, anchor="lm")
    y0, y1 = z(108), z(178)
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0); d.line([(z(40) + z(28) * t, y), (WW - z(40) - z(28) * t, y)], fill=FX.grad((255, 236, 90), (240, 180, 0), t))
    s = 66
    while d.textlength(BIG, font=F("ExtraBold", z(s))) > z(900): s -= 1
    d.text((WW // 2, (y0 + y1) // 2 + z(2)), BIG, font=F("ExtraBold", z(s)), fill=(15, 10, 25), anchor="mm")
    line = f"MATCHWEEK {mw} FIXTURES  •  KICK-OFF TIMES: {FX.zone_label(LG, ms[0]['t']).upper()}"
    d.text((WW // 2, z(200)), line, font=F("ExtraBold", z(29)), fill=(225, 215, 255), anchor="mm")
    return out.convert("RGB")


def top_sp(im, ms, mw):
    """Sports Premier: red-black top, round logo in the centre, wide red Boxing Day banner."""
    s, W, H, YEL = X.s, X.W, X.H, X.YEL; T = s(308)
    bg = Image.new("RGB", im.size); d = ImageDraw.Draw(bg)
    for y in range(T): d.line([(0, y), (s(W), y)], fill=X.grad((60, 4, 12), (8, 8, 18), min(1, y / s(H) * 1.5)))
    g = Image.new("RGB", im.size); ImageDraw.Draw(g).ellipse([s(220), s(-160), s(860), s(260)], fill=(140, 12, 24))
    bg = ImageChops.add(bg, g.filter(ImageFilter.GaussianBlur(s(90))))
    out = im.convert("RGBA"); out.paste(bg.crop((0, 0, im.width, T)), (0, 0))
    lg = Image.open(os.path.join(X.HERE, "sp_logo.png")).convert("RGBA").resize((s(176), s(176)), Image.LANCZOS)
    m = Image.new("L", lg.size, 0); ImageDraw.Draw(m).ellipse([s(3), s(3), s(173), s(173)], fill=255); out.paste(lg, (s(452), s(8)), m)
    d = ImageDraw.Draw(out)
    d.ellipse([s(24), s(38), s(140), s(154)], fill=(250, 250, 252), outline=(220, 40, 50), width=s(4))
    X.crest(out, S.LEAGUE_LOGO.format(id=S.STYLE[LG]["emblem"]), 82, 96, 86, "PREMIER LEAGUE"); d = ImageDraw.Draw(out)
    f = X.fit(d, "PREMIER", "InterDisplay-BlackItalic.otf", 60, 280)
    d.text((s(156), s(70)), "PREMIER", font=f, fill=(255, 255, 255), anchor="lm")
    d.text((s(156), s(126)), "LEAGUE", font=f, fill=(255, 255, 255), anchor="lm")
    d.text((s(846), s(98)), "RETURNS", font=X.fit(d, "RETURNS", "InterDisplay-BlackItalic.otf", 90, 380), fill=YEL, anchor="mm")
    by, bh = 194, 72
    b = Image.new("RGBA", out.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    for k in range(s(bh)): bd.line([(0, s(by) + k), (out.width, s(by) + k)], fill=X.grad((150, 8, 20), (235, 32, 44), abs(k / s(bh) - .5) * 2) + (255,))
    mk = Image.new("L", out.size, 0); ImageDraw.Draw(mk).polygon([(s(52), s(by)), (s(1054), s(by)), (s(1028), s(by + bh)), (s(26), s(by + bh))], fill=255)
    b.putalpha(mk); out.alpha_composite(b); d = ImageDraw.Draw(out)
    a, c = "BOXING DAY ", "26 DECEMBER 2026"; f = X.fit(d, a + c, "InterDisplay-BlackItalic.otf", 58, 900)
    w1, w2 = d.textlength(a, font=f), d.textlength(c, font=f); x = s(540) - (w1 + w2) / 2
    d.text((x, s(by + bh / 2)), a, font=f, fill=(255, 255, 255), anchor="lm"); d.text((x + w1, s(by + bh / 2)), c, font=f, fill=YEL, anchor="lm")
    d.text((s(540), s(288)), f"MATCHWEEK {mw} FIXTURES  •  KICK-OFF TIMES: {FX.zone_label(LG, ms[0]['t']).upper()}",
           font=X.FT("BarlowCondensed-Bold.ttf", 30), fill=X.CREAM, anchor="mm")
    return out.convert("RGB")


def caption(page, ms, mw):
    tz = ZoneInfo("Europe/London"); box = [m for m in ms if m["t"].astimezone(tz).day == 26]; rest = [m for m in ms if m not in box]
    row = lambda m: f"{m['t'].astimezone(tz):%H:%M}  {m['h']} vs {m['a']}"
    if page == "is":
        return (f"🎁 The Premier League returns on Boxing Day!\n\n📅 Saturday 26 December: {len(box)} games\n" + "\n".join(map(row, box)) +
                (f"\n\n📅 Sunday 27 December: {len(rest)} games\n" + "\n".join(map(row, rest)) if rest else "") +
                "\n\n(Kick-off times in UK time, GMT)\n\nWhich Boxing Day game are you watching first? 👇\n\n#PremierLeague #BoxingDay #InfiniteSport")
    first, last = box[0], box[-1]
    return (f"⚽ Boxing Day football is back! Premier League Matchweek {mw} starts on Saturday 26 December.\n\n"
            f"▶️ First up: {first['h']} vs {first['a']} at {first['t'].astimezone(tz):%H:%M}\n🌙 Late game: {last['h']} vs {last['a']} at {last['t'].astimezone(tz):%H:%M}\n"
            f"➕ {len(rest)} more games on Sunday\n\nAll times UK (GMT).\n\nDrop your Boxing Day score predictions 👇\n\n#SportsPremier #PremierLeague #BoxingDay #Football")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--page", required=True, choices=["is", "sp"]); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(); now = dt.datetime.now(dt.timezone.utc)
    ms = FX.fixtures(LG, now)
    if len(ms) != 10 or ms[0]["t"].date() != dt.date(2026, 12, 26):
        sys.exit(f"unexpected fixtures ({len(ms)} games) - not posting")
    mw = FX.matchweek(LG, ms) or 17
    for m in ms:
        for k in ("h", "a"): m[k] = {"C Palace": "Crystal Palace"}.get(m[k], m[k])
    plain = X.crest
    def crest(im, url, cx, cy, hh, name):  # the navy Spurs crest needs a white disc on the dark rows
        if name in ("Spurs", "Tottenham"):
            r = hh / 2 + 3; ImageDraw.Draw(im).ellipse([X.s(cx - r), X.s(cy - r), X.s(cx + r), X.s(cy + r)], fill=(250, 250, 252)); hh *= 0.84
        plain(im, url, cx, cy, hh, name)
    X.crest = crest
    img = top_is(FX.render(LG, ms, mw), ms, mw) if a.page == "is" else top_sp(X.render(LG, ms, mw), ms, mw)
    cap = caption(a.page, ms, mw); os.makedirs("out", exist_ok=True); png = sp.to_png(img)
    open(f"out/boxing_{a.page}.png", "wb").write(png); open(f"out/boxing_{a.page}.txt", "w", encoding="utf-8").write(cap); print(cap)
    if a.dry_run: return
    page, token = (os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]) if a.page == "is" else X.page_key()
    try: res = sp.fb_post_photo(page, token, png, cap)
    except Exception as e:
        sys.exit(f"[{a.page}] ERROR posting: {e} {e.read().decode()[:400] if hasattr(e, 'read') else ''}")
    pid = res.get("post_id") or res["id"]; print(f"[{a.page}] posted {pid}")
    try: sp.fb_like(pid, token); print(f"[{a.page}] liked")
    except Exception as e: print("like failed:", e)


if __name__ == "__main__": main()
