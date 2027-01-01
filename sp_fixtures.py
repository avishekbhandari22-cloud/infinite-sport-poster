"""Sports Premier (FootballforLife99) matchweek posts - Dec 2026.
Same live ESPN data as fixtures.py (Infinite Sport), but its own red-and-black look with the round
Sports Premier logo, white score boxes and its own captions, so the two pages never post the same picture.

  python sp_fixtures.py --lg esp.1 [--progress | --results] [--dry-run]
Friday: next round's fixtures.  Sunday / Monday (--progress): the matchweek so far, scores + times.
Monday with --lg uefa.champions: this week's Champions League fixtures.
Posts to FB_PAGE_ID_SP with FB_PAGE_TOKEN_SP (a long-lived user key is swapped for the page key);
likes its own post only - no comments on or from other pages."""
import argparse, datetime as dt, json, os, sys, urllib.request
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import standings_post as sp
import stadium as S
import poster as P
import fixtures as FX

W, H, K = 1080, 1350, 2
HERE = os.path.dirname(os.path.abspath(__file__))
TAG = {"eng.1": "PremierLeague", "esp.1": "LaLiga", "ita.1": "SerieA", "ger.1": "Bundesliga", "fra.1": "Ligue1",
       "ksa.1": "SaudiProLeague", "tur.1": "SuperLig", "uefa.champions": "ChampionsLeague"}
NICE = {"eng.1": "Premier League", "esp.1": "LaLiga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1",
        "ksa.1": "Saudi Pro League", "tur.1": "Süper Lig", "uefa.champions": "Champions League"}
TITLE = {"eng.1": "PREMIER LEAGUE", "esp.1": "LALIGA", "ita.1": "SERIE A", "ger.1": "BUNDESLIGA", "fra.1": "LIGUE 1",
         "ksa.1": "SAUDI PRO LEAGUE", "tur.1": "SÜPER LIG", "uefa.champions": "CHAMPIONS LEAGUE"}
YEL, CREAM, NAVY = (255, 214, 40), (235, 225, 210), (16, 18, 44)


def s(v): return int(round(v * K))
def FT(name, z): return P.F(name, max(6, s(z)))
def grad(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def fit(d, text, name, size, maxw):
    while size > 14 and d.textlength(text, font=FT(name, size)) > s(maxw): size -= 1
    return FT(name, size)


def crest(im, url, cx, cy, hh, name):
    logo = sp.fetch_logo(url, 300) if url else None
    if logo is None:
        d = ImageDraw.Draw(im); d.ellipse([s(cx - hh / 2), s(cy - hh / 2), s(cx + hh / 2), s(cy + hh / 2)], fill=(245, 245, 248))
        S.initials(d, s(cx), s(cy), name, s(hh * 0.8)); return
    e = S.trim(logo.convert("RGBA")); k = min(s(hh) / e.width, s(hh) / e.height)
    e = e.resize((max(1, int(e.width * k)), max(1, int(e.height * k))), Image.LANCZOS)
    im.alpha_composite(e, (int(s(cx) - e.width / 2), int(s(cy) - e.height / 2)))


def render(lg, ms, mw=None, results=False, progress=False):
    tz, zone = ZoneInfo(FX.TZ[lg][0]), FX.zone_label(lg, ms[0]["t"])
    im = Image.new("RGB", (s(W), s(H))); d0 = ImageDraw.Draw(im)
    for y in range(s(H)): d0.line([(0, y), (s(W), y)], fill=grad((60, 4, 12), (8, 8, 18), min(1, y / s(H) * 1.5)))
    g = Image.new("RGB", im.size); ImageDraw.Draw(g).ellipse([s(220), s(-160), s(860), s(260)], fill=(140, 12, 24))
    im = ImageChops.add(im, g.filter(ImageFilter.GaussianBlur(s(90)))).convert("RGBA")
    # header: league emblem (left), round Sports Premier logo (centre), league name (right)
    try:
        lg_logo = Image.open(os.path.join(HERE, "sp_logo.png")).convert("RGBA").resize((s(176), s(176)), Image.LANCZOS)
        m = Image.new("L", lg_logo.size, 0); ImageDraw.Draw(m).ellipse([s(3), s(3), s(173), s(173)], fill=255)
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([s(540 - 98), s(4), s(540 + 98), s(200)], fill=(230, 20, 30, 150))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(s(14)))); im.paste(lg_logo, (s(452), s(14)), m)
    except Exception as e:
        print(f"sp logo missing ({e})", file=sys.stderr)
    d = ImageDraw.Draw(im)
    d.ellipse([s(70), s(30), s(210), s(170)], fill=(250, 250, 252), outline=(220, 40, 50), width=s(4))
    try:
        crest(im, S.LEAGUE_LOGO.format(id=S.STYLE[lg]["emblem"]), 140, 100, 104, TITLE[lg])
    except Exception as e:
        print(f"[{lg}] emblem: {e}", file=sys.stderr)
    d = ImageDraw.Draw(im); words = TITLE[lg].split(" ")
    lines = [" ".join(words[:len(words) // 2 or 1]), " ".join(words[len(words) // 2 or 1:])] if len(words) > 1 else words
    lines = [t for t in lines if t]
    for i, t in enumerate(lines):
        f = fit(d, t, "InterDisplay-BlackItalic.otf", 58, 300)
        d.text((s(800), s(100 + (i - (len(lines) - 1) / 2) * 58)), t, font=f, fill=(255, 255, 255), anchor="mm")
    # red banner: MATCHWEEK 17 FIXTURES / SO FAR / RESULTS
    done = sum(1 for m in ms if m.get("score"))
    kind = "RESULTS" if results or (progress and done == len(ms)) else ("SO FAR" if progress else "FIXTURES")
    head = (f"MATCHWEEK {mw} " if mw else ("KNOCKOUT " if FX.knockout(lg, ms[0]["t"]) else "MATCHWEEK "))
    by = 206
    b = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    for k in range(s(56)): bd.line([(s(70), s(by) + k), (s(1010), s(by) + k)], fill=grad((150, 8, 20), (235, 32, 44), abs(k / s(56) - .5) * 2) + (255,))
    mk = Image.new("L", im.size, 0); ImageDraw.Draw(mk).polygon([(s(92), s(by)), (s(1010), s(by)), (s(988), s(by + 56)), (s(70), s(by + 56))], fill=255)
    b.putalpha(mk); im.alpha_composite(b); d = ImageDraw.Draw(im)
    f = FT("InterDisplay-BlackItalic.otf", 40); w1 = d.textlength(head, font=f); w2 = d.textlength(kind, font=f); x = s(540) - (w1 + w2) / 2
    d.text((x, s(by + 28)), head, font=f, fill=(255, 255, 255), anchor="lm"); d.text((x + w1, s(by + 28)), kind, font=f, fill=YEL, anchor="lm")
    d.text((s(540), s(by + 78)), (f"DATES IN {zone.upper()}" if results else f"KICK-OFF TIMES: {zone.upper()}"),
           font=FT("BarlowCondensed-Bold.ttf", 28), fill=CREAM, anchor="mm")
    # rows grouped by day
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    Y0, Y1, DH = by + 104, H - 16, 40
    RH = min(118, (Y1 - Y0 - (DH + 8) * len(days)) / len(ms) - 6)
    y = Y0
    for k, lst in days:
        d.rounded_rectangle([s(360), s(y), s(720), s(y + DH - 6)], s(17), fill=(250, 250, 252))
        d.text((s(540), s(y + (DH - 6) / 2)), k.strftime("%A %d %B").upper(), font=FT("BarlowCondensed-ExtraBold.ttf", 28), fill=(150, 10, 22), anchor="mm")
        y += DH + 2
        for m in lst:
            cy = y + RH / 2
            r = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(r).rounded_rectangle([s(26), s(y), s(1054), s(y + RH)], s(14), fill=(12, 12, 22, 230), outline=(90, 40, 50, 255), width=s(2))
            im.alpha_composite(r)
            ch = min(86, RH * 0.74)
            crest(im, m["hl"], 76, cy, ch, m["h"]); crest(im, m["al"], 1004, cy, ch, m["a"])
            d = ImageDraw.Draw(im); nf = min(40, RH * 0.40)
            d.text((s(132), s(cy)), m["h"], font=fit(d, m["h"], "Poppins-Bold.ttf", nf, 300), fill=(255, 255, 255), anchor="lm")
            d.text((s(948), s(cy)), m["a"], font=fit(d, m["a"], "Poppins-Bold.ttf", nf, 300), fill=(255, 255, 255), anchor="rm")
            bh = min(66, RH * 0.66); x0, x1 = 462, 618
            if m.get("score"):  # white score box, dark digits
                sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([s(x0), s(cy - bh / 2 + 4), s(x1), s(cy + bh / 2 + 4)], s(10), fill=(0, 0, 0, 160))
                im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s(3))))
                wb = Image.new("RGBA", im.size, (0, 0, 0, 0)); wd = ImageDraw.Draw(wb)
                for kk in range(s(bh)): wd.line([(s(x0), s(cy - bh / 2) + kk), (s(x1), s(cy - bh / 2) + kk)], fill=grad((255, 255, 255), (214, 218, 232), kk / s(bh)) + (255,))
                mm = Image.new("L", im.size, 0); ImageDraw.Draw(mm).rounded_rectangle([s(x0), s(cy - bh / 2), s(x1), s(cy + bh / 2)], s(10), fill=255)
                wb.putalpha(mm); im.alpha_composite(wb); d = ImageDraw.Draw(im)
                hs, as_ = [t.strip() for t in m["score"].split("-")]
                d.text((s(540), s(cy + 1)), f"{hs} - {as_}", font=FT("InterDisplay-Black.otf", bh * 0.72), fill=NAVY, anchor="mm")
            else:  # red time box, yellow time
                d.rounded_rectangle([s(x0), s(cy - bh / 2), s(x1), s(cy + bh / 2)], s(10), fill=(170, 12, 26), outline=(255, 90, 90), width=s(2))
                tt = "TBC" if m["tbd"] else m["t"].astimezone(tz).strftime("%H:%M")
                d.text((s(540), s(cy + 1)), tt, font=FT("InterDisplay-Black.otf", bh * 0.6), fill=YEL, anchor="mm")
            y += RH + 6
        y += 6
    return im.convert("RGB")


def texts(lg, ms, mw, results=False, progress=False):
    tz, zone = ZoneInfo(FX.TZ[lg][0]), FX.zone_label(lg, ms[0]["t"])
    name, tag = NICE.get(lg, lg), f"#SportsPremier #{TAG.get(lg, 'Football')} #Football ⚽"
    wk = f"Matchweek {mw}" if mw else ("this week" if lg == FX.UCL else "this matchweek")
    if progress or results:
        done = [m for m in ms if m.get("score")]; left = [m for m in ms if not m.get("score")]
        head = f"⚽ {name} · {wk} " + ("results" if not left else "so far")
        cap = head + "\n\n" + "\n".join(f"{m['h']} {m['score']} {m['a']}" for m in done)
        if left:
            cap += "\n\n⏳ Still to come:\n" + "\n".join(f"{m['h']} vs {m['a']} · {m['t'].astimezone(tz):%a %H:%M}" for m in left)
            cap += f"\n(times in {zone})"
        return cap + f"\n\nBest result of the week? Tell us 👇\n\n{tag}"
    bm = FX.big_match(lg, ms)
    d1 = ms[0]["t"].astimezone(tz).strftime("%d %b"); d2 = ms[-1]["t"].astimezone(tz).strftime("%d %b")
    span = d1 if d1 == d2 else f"{d1} – {d2}"
    return (f"📅 {name} · {wk} fixtures\n\n🔥 Big game: {bm['h']} vs {bm['a']} · {bm['t'].astimezone(tz):%a %H:%M}\n\n"
            f"{len(ms)} games, {span}. Kick-off times in {zone}.\n\n"
            f"Who are you backing {'this weekend' if lg != FX.UCL and ms[0]['t'].astimezone(tz).weekday() >= 4 else 'this week'}? 👇\n\n{tag}")


def page_key():
    page, token = os.environ.get("FB_PAGE_ID_SP"), os.environ.get("FB_PAGE_TOKEN_SP")
    if page and token:
        try:
            r = json.load(urllib.request.urlopen(f"https://graph.facebook.com/v21.0/{page}?fields=access_token&access_token={token}", timeout=30))
            token = r.get("access_token") or token
        except Exception as e:
            print("page-key swap skipped:", str(e)[:60])
    return page, token


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lg", required=True); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--results", action="store_true"); ap.add_argument("--progress", action="store_true")
    a = ap.parse_args(); now = dt.datetime.now(dt.timezone.utc)
    if a.progress:
        ms = FX.progress_round(a.lg, now)
        if not ms or not any(m.get("score") for m in ms):
            print(f"[{a.lg}] no finished games in this matchweek yet"); return
    else:
        ms = FX.fixtures(a.lg, now, a.results)
        if not a.results and ms and not FX.whole_round(a.lg, ms, now): return
        if not ms:
            print(f"[{a.lg}] nothing to post"); return
    mw = FX.matchweek(a.lg, ms, a.results, a.progress)
    img = render(a.lg, ms, mw, a.results, a.progress); cap = texts(a.lg, ms, mw, a.results, a.progress)
    os.makedirs("out", exist_ok=True); img.save(f"out/{a.lg}_spfx.png"); open(f"out/{a.lg}_spfx.txt", "w", encoding="utf-8").write(cap)
    print(f"[{a.lg}] built\n{cap}")
    if a.dry_run:
        return
    page, token = page_key()
    if not (page and token):
        print("FB_PAGE_ID_SP / FB_PAGE_TOKEN_SP missing - not posted"); sys.exit(1)
    res = sp.fb_post_photo(page, token, sp.to_png(img), cap)
    pid = res.get("post_id") or res.get("id"); print(f"[{a.lg}] posted {pid}")
    try: sp.fb_like(pid, token); print(f"[{a.lg}] liked")
    except Exception as e: print(f"like failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
