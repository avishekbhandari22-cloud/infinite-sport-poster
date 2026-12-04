"""Matchweek FIXTURES picture + post (Infinite sport style), kick-off times in the league's own country time.

python fixtures.py --lg esp.1 [--dry-run]
Takes the next round from ESPN: every scheduled match within 4 days of the first upcoming kick-off.
Caption in English; comments in the league's local language (if any) and always in Turkish.
"""
import argparse, datetime as dt, os, sys
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFilter
import standings_post as sp
from stadium import (W, H, STRIP, GOLD, WHITE, F, PF, STYLE, ALIAS, LEAGUE_LOGO, grad,
                     background, infinity, put_logo, initials, ball)

TZ = {"eng.1": ("Europe/London", "UK time"), "esp.1": ("Europe/Madrid", "Spain time"),
      "ita.1": ("Europe/Rome", "Italy time"), "ger.1": ("Europe/Berlin", "Germany time"),
      "fra.1": ("Europe/Paris", "France time"), "ksa.1": ("Asia/Riyadh", "Saudi time"),
      "tur.1": ("Europe/Istanbul", "Turkey time")}


def zone_label(lg, when):
    """'Spain time (GMT+1)' - the country's own clock, with its offset so readers anywhere can convert."""
    off = when.astimezone(ZoneInfo(TZ[lg][0])).utcoffset().total_seconds() / 3600
    return f"{TZ[lg][1]} (GMT{'+' if off >= 0 else '-'}{abs(off):g})" if off else f"{TZ[lg][1]} (GMT)"
HASH = {"eng.1": "#PremierLeague", "esp.1": "#LaLiga", "ita.1": "#SerieA", "ger.1": "#Bundesliga",
        "fra.1": "#Ligue1", "ksa.1": "#RSL", "tur.1": "#SüperLig"}
LOC = {  # one comment line per language: {lg} league, {n} games, {h} {a} big match
    "es": "📅 Jornada de {lg}: {n} partidos. Partido clave: {h} vs {a}. ¿Quién gana? 👇",
    "it": "📅 Giornata di {lg}: {n} partite. Big match: {h} vs {a}. Chi vince? 👇",
    "de": "📅 {lg}-Spieltag: {n} Spiele. Topspiel: {h} gegen {a}. Wer gewinnt? 👇",
    "fr": "📅 Journée de {lg} : {n} matchs. Choc : {h} vs {a}. Qui va gagner ? 👇",
    "ar": "📅 جولة {lg}: {n} مباريات. القمة: {h} ضد {a}. من سيفوز؟ 👇",
    "tr": "📅 {lg} haftanın maçları: {n} maç. Haftanın maçı: {h} - {a}. Sizce kim kazanır? 👇",
}
LGNAME = {"ar": {"ksa.1": "دوري روشن السعودي"}}


def nm(t):
    n = t.get("shortDisplayName") or t.get("displayName") or t.get("name") or "?"
    return ALIAS.get(n, n)


def fixtures(lg, now):
    evs, seen = [], set()
    for k in range(8):  # one day at a time (ESPN refuses long date ranges)
        day = (now + dt.timedelta(days=k)).strftime("%Y%m%d")
        try:
            for ev in sp.http_json(sp.ESPN_SB.format(lg=lg, d=day)).get("events", []):
                if ev["id"] not in seen:
                    seen.add(ev["id"]); evs.append(ev)
        except Exception as e:
            print(f"[{lg}] {day}: {e}", file=sys.stderr)
    ms = []
    for ev in evs:
        c = ev["competitions"][0]
        if c["status"]["type"]["state"] != "pre":
            continue
        t = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
        if t < now:
            continue
        h = next(x for x in c["competitors"] if x["homeAway"] == "home")["team"]
        w = next(x for x in c["competitors"] if x["homeAway"] == "away")["team"]
        ms.append(dict(t=t, h=nm(h), a=nm(w), hl=h.get("logo"), al=w.get("logo"),
                       tbd=c["status"]["type"].get("detail", "").upper().startswith("TBD")))
    ms.sort(key=lambda m: m["t"])
    if not ms:
        return []
    end = ms[0]["t"] + dt.timedelta(days=4)
    return [m for m in ms if m["t"] <= end][:12]


def render(lg, ms):
    tz, zone = ZoneInfo(TZ[lg][0]), zone_label(lg, ms[0]["t"])
    st = STYLE[lg]
    im = background().convert("RGBA"); d = ImageDraw.Draw(im)
    ecx, ecy, er = 86, 62, 46
    elogo = sp.fetch_logo(LEAGUE_LOGO.format(id=st["emblem"]), 300)
    if elogo is not None:
        put_logo(im, ecx, ecy, er, elogo, 70, 3)
    else:
        d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er], fill=WHITE, outline=(170, 120, 255), width=3); ball(d, ecx, ecy, 32)
    d = ImageDraw.Draw(im)
    d.line([(150, 22), (150, 102)], fill=WHITE, width=4)
    title = " ".join(st["lines"]); sz = 66
    while d.textlength(title, font=PF(sz)) > 640 and sz > 30: sz -= 2
    d.text((172, 66), title, font=PF(sz), fill=WHITE, anchor="lm")
    infinity(d, 872, 60, 20, GOLD, 6)
    d.text((910, 46), "INFINITE", font=F("ExtraBold", 30), fill=WHITE, anchor="lm"); d.text((910, 76), "SPORT", font=F("ExtraBold", 30), fill=GOLD, anchor="lm")
    by0, by1 = 116, 168
    for y in range(by0, by1):
        k = (y - by0) / (by1 - by0); d.line([(230 - 35 * k, y), (850 + 35 * k, y)], fill=grad((255, 236, 90), (240, 180, 0), k))
    d.text((W // 2, (by0 + by1) // 2 + 2), "MATCHWEEK FIXTURES", font=F("ExtraBold", 50), fill=(15, 10, 25), anchor="mm")
    d.text((W // 2, 192), f"KICK-OFF TIMES: {zone.upper()}", font=F("Bold", 30), fill=(210, 200, 255), anchor="mm")
    # group by local day
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    Y0, Y1 = 216, H - STRIP - 10
    DH = 50; n = len(ms); RH = min(104, (Y1 - Y0 - DH * len(days) - 8 * len(days)) // n)
    y = Y0
    lr = min(36, int(RH * 0.40)); nf = min(46, int(RH * 0.48))
    for k, lst in days:
        d.rounded_rectangle([250, y + 4, W - 250, y + DH - 4], 14, fill=(70, 30, 150), outline=(170, 120, 255), width=2)
        d.text((W // 2, y + DH // 2), k.strftime("%A %d %B").upper(), font=F("ExtraBold", 34), fill=WHITE, anchor="mm")
        y += DH + 4
        for m in lst:
            box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(box).rounded_rectangle([30, y + 3, W - 30, y + RH - 3], 16, fill=(8, 10, 30, 215), outline=(120, 90, 220, 255), width=2)
            im.alpha_composite(box); d = ImageDraw.Draw(im); cy = y + RH // 2
            for (x, logo, name) in ((86, m["hl"], m["h"]), (W - 86, m["al"], m["a"])):
                lg_im = sp.fetch_logo(logo, 200) if logo else None
                if not put_logo(im, x, cy, lr, lg_im, lr * 1.6):
                    initials(d, x, cy, name, lr * 1.6)
                d = ImageDraw.Draw(im)
            for (x, name, anc) in ((140, m["h"], "lm"), (W - 140, m["a"], "rm")):
                s = nf
                while d.textlength(name, font=F("Bold", s)) > 300 and s > 18: s -= 1
                d.text((x, cy), name, font=F("Bold", s), fill=WHITE, anchor=anc)
            tt = "TBC" if m["tbd"] else m["t"].astimezone(tz).strftime("%H:%M")
            d.rounded_rectangle([W // 2 - 82, cy - RH * 0.33, W // 2 + 82, cy + RH * 0.33], 12, fill=(255, 214, 0))
            d.text((W // 2, cy + 2), tt, font=F("ExtraBold", int(RH * 0.5)), fill=(15, 10, 25), anchor="mm")
            y += RH
        y += 8
    d.rectangle([0, H - STRIP, W, H], fill=(10, 6, 40))
    d.text((W // 2, H - STRIP // 2), "FOLLOW INFINITE SPORT FOR MORE UPDATES", font=F("ExtraBold", 26), fill=GOLD, anchor="mm")
    return im.convert("RGB")


def big_match(lg, ms):
    try:
        rows = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]
        pos = {}
        for i, r in enumerate(rows):
            for key in (r.get("team"), r.get("full")):
                if key: pos[ALIAS.get(key, key)] = i + 1
        return min(ms, key=lambda m: pos.get(m["h"], 30) + pos.get(m["a"], 30))
    except Exception as e:
        print(f"[{lg}] standings unavailable ({e})", file=sys.stderr)
        return ms[0]


def texts(lg, ms):
    tz, zone = ZoneInfo(TZ[lg][0]), zone_label(lg, ms[0]["t"])
    name = sp.LEAGUES[lg]["name"]; bm = big_match(lg, ms)
    d1 = ms[0]["t"].astimezone(tz).strftime("%d %b"); d2 = ms[-1]["t"].astimezone(tz).strftime("%d %b")
    bt = bm["t"].astimezone(tz).strftime("%a %H:%M")
    cap = (f"📅 {name} matchweek fixtures\n\n{len(ms)} games from {d1} to {d2} (kick-off times in {zone}).\n"
           f"🔥 Game of the week: {bm['h']} vs {bm['a']} ({bt})\n\n"
           f"Who are you backing this weekend? Drop your predictions 👇\n{HASH[lg]} #InfiniteSport")
    langs = [l for l in (sp.LOCAL_LANG.get(lg), "tr") if l]
    langs = list(dict.fromkeys(langs))
    com = [(l, LOC[l].format(lg=LGNAME.get(l, {}).get(lg, name), n=len(ms), h=bm["h"], a=bm["a"])) for l in langs]
    return cap, com


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lg", required=True); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    ms = fixtures(a.lg, now)
    if not ms:
        print(f"[{a.lg}] no upcoming fixtures found"); return
    img = render(a.lg, ms); cap, com = texts(a.lg, ms)
    os.makedirs("out", exist_ok=True); img.save(f"out/{a.lg}_fixtures.png")
    print(f"[{a.lg}] {len(ms)} fixtures\n{cap}\n" + "\n".join(f"[{l}] {t}" for l, t in com))
    if a.dry_run:
        return
    page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
    res = sp.fb_post_photo(page, token, sp.to_png(img), cap)
    pid = res.get("post_id") or res.get("id"); print(f"[{a.lg}] posted {pid}")
    try: sp.fb_like(pid, token)
    except Exception as e: print(f"like failed: {e}", file=sys.stderr)
    for l, t in com:
        try: sp.fb_comment_text(pid, token, t); print(f"[{a.lg}] comment [{l}] posted")
        except Exception as e: print(f"[{a.lg}] comment [{l}] failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
