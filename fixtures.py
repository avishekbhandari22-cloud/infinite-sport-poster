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
      "tur.1": ("Europe/Istanbul", "Turkey time"), "ned.1": ("Europe/Amsterdam", "Netherlands time"),
      "uefa.champions": ("Europe/Paris", "Central European time")}
UCL = "uefa.champions"
BRAND = None  # league_pages.py: footer text instead of the Infinite Sport mark
KO_FROM = dt.datetime(2027, 1, 29, tzinfo=dt.timezone.utc)  # Champions League knockout rounds start after the league phase


def knockout(lg, when):
    return lg == UCL and when >= KO_FROM


def zone_label(lg, when):
    """'Spain time (GMT+1)' - the country's own clock, with its offset so readers anywhere can convert."""
    off = when.astimezone(ZoneInfo(TZ[lg][0])).utcoffset().total_seconds() / 3600
    return f"{TZ[lg][1]} (GMT{'+' if off >= 0 else '-'}{abs(off):g})" if off else f"{TZ[lg][1]} (GMT)"
HASH = {"eng.1": "#PremierLeague", "esp.1": "#LaLiga", "ita.1": "#SerieA", "ger.1": "#Bundesliga",
        "fra.1": "#Ligue1", "ksa.1": "#RSL", "tur.1": "#SüperLig", "ned.1": "#Eredivisie", "uefa.champions": "#UCL #ChampionsLeague"}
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


def same_round(lg, ms):
    """All games of the matchweek that the latest finished game belongs to, or None when the numbers do not add up (then the old way is used)."""
    try:
        if lg == UCL or not any(m["score"] for m in ms): return None
        mp = {}
        for r in sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]:
            for key in (r.get("team"), r.get("full")):
                if key: mp[ALIAS.get(key, key)] = r["mp"]
        no = {}
        for t in {x for m in ms for x in (m["h"], m["a"])}:
            g = [m for m in ms if t in (m["h"], m["a"])]
            for j, m in enumerate(sorted((m for m in g if m["score"]), key=lambda m: m["t"], reverse=True)): no.setdefault(id(m), []).append(mp[t] - j)
            for j, m in enumerate(sorted((m for m in g if not m["score"]), key=lambda m: m["t"])): no.setdefault(id(m), []).append(mp[t] + 1 + j)
        cur = max(no[id(max((m for m in ms if m["score"]), key=lambda m: m["t"]))])
        rnd = sorted((m for m in ms if max(no[id(m)]) == cur), key=lambda m: m["t"]); clubs = [x for m in rnd for x in (m["h"], m["a"])]
        print(f"[{lg}] matchweek {cur}: {len(rnd)} games")
        return rnd if len(clubs) == len(set(clubs)) and len(rnd) >= 5 else None
    except Exception as e:
        print(f"[{lg}] matchweek by number not possible ({type(e).__name__}: {e})", file=sys.stderr); return None


def progress_round(lg, now):
    """This matchweek so far: finished games with their score, the rest with their kick-off time."""
    evs, seen = [], set()
    for k in range(-5, 6):
        day = (now + dt.timedelta(days=k)).strftime("%Y%m%d")
        try:
            for ev in sp.http_json(sp.ESPN_SB.format(lg=lg, d=day)).get("events", []):
                if ev["id"] not in seen:
                    seen.add(ev["id"]); evs.append(ev)
        except Exception as e:
            print(f"[{lg}] {day}: {e}", file=sys.stderr)
    ms = []
    for ev in evs:
        c = ev["competitions"][0]; state = c["status"]["type"]["state"]
        t = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
        hc = next(x for x in c["competitors"] if x["homeAway"] == "home")
        wc = next(x for x in c["competitors"] if x["homeAway"] == "away")
        ms.append(dict(t=t, h=nm(hc["team"]), a=nm(wc["team"]), hl=hc["team"].get("logo"), al=wc["team"].get("logo"),
                       score=f"{hc.get('score', '?')} - {wc.get('score', '?')}" if state == "post" else None,
                       tbd=c["status"]["type"].get("detail", "").upper().startswith("TBD")))
    rnd = same_round(lg, ms)      # 30 Dec 2026: midweek rounds (two rounds within a few days) are told apart by matchweek number
    if rnd: return rnd[:18]
    # this round = going back from the latest game, every team plays once; a team seen again belongs to the previous round
    ms = [m for m in ms if m["t"] <= now + dt.timedelta(days=3)]
    ms.sort(key=lambda m: m["t"], reverse=True)
    seen_t, rnd = set(), []
    for m in ms:
        clash = [r for r in rnd if {r["h"], r["a"]} & {m["h"], m["a"]}]
        if clash:
            # a finished game beats a not-yet-played game of the same team that belongs to the NEXT round
            if m["score"] is not None and all(r["score"] is None for r in clash):
                for r in clash:
                    rnd.remove(r)
                seen_t = {x for r in rnd for x in (r["h"], r["a"])}
            else:
                continue
        if rnd and max(r["t"] for r in rnd) - m["t"] > dt.timedelta(days=5):
            break
        seen_t.update((m["h"], m["a"])); rnd.append(m)
    rnd.sort(key=lambda m: m["t"])
    return rnd[:18]


def fixtures(lg, now, results=False):
    """Upcoming matches (or, with results=True, matches finished in the last ~2 days, with scores)."""
    evs, seen = [], set()
    for k in (range(-2, 1) if results else range(12)):  # one day at a time (ESPN refuses long date ranges)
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
        state = c["status"]["type"]["state"]
        t = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
        if results:
            if state != "post" or now - t > dt.timedelta(hours=60):
                continue
        elif state != "pre" or t < now:
            continue
        hc = next(x for x in c["competitors"] if x["homeAway"] == "home")
        wc = next(x for x in c["competitors"] if x["homeAway"] == "away")
        h, w = hc["team"], wc["team"]
        ms.append(dict(t=t, h=nm(h), a=nm(w), hl=h.get("logo"), al=w.get("logo"),
                       score=f"{hc.get('score', '?')} - {wc.get('score', '?')}" if results else None,
                       tbd=c["status"]["type"].get("detail", "").upper().startswith("TBD")))
    ms.sort(key=lambda m: m["t"])
    if not ms:
        return []
    if results:
        return ms[-18:]
    if lg == UCL and ms[0]["t"] - now > dt.timedelta(days=3):  # Monday post: only this week's Champions League games
        return []
    end = ms[0]["t"] + dt.timedelta(days=4)
    out, teams = [], set()  # 24 Dec 2026: each club once only - its second game belongs to the next matchweek
    for m in ms:
        if m["t"] <= end and not teams & {m["h"], m["a"]}:
            teams |= {m["h"], m["a"]}; out.append(m)
    return out[:18 if lg == UCL else 12]


def whole_round(lg, ms, now):
    """1 Jan 2027: a Bundesliga preview went out with 1 game of 9, a week early. A weekly preview is posted only when
    the round starts within 6.5 days and (nearly) all its games are known."""
    if lg == UCL or not ms: return bool(ms)
    ok = len(ms) >= 7 and ms[0]["t"] - now <= dt.timedelta(days=6.5)
    if not ok: print(f"[{lg}] not a full matchweek for this week ({len(ms)} games, first {ms[0]['t']:%d %b}) - nothing sent")
    return ok


def render(lg, ms, mw=None, results=False, progress=False):
    """Dec 2026 design: drawn at 2x (2160x2700) for a sharp picture; bright date bars, big crests and names."""
    S = 2
    def z(v): return int(round(v * S))
    tz, zone = ZoneInfo(TZ[lg][0]), zone_label(lg, ms[0]["t"])
    st = STYLE[lg]; WW, HH = W * S, H * S
    im = background().resize((WW, HH), Image.LANCZOS).convert("RGBA"); d = ImageDraw.Draw(im)
    ecx, ecy, er = z(86), z(62), z(46)
    elogo = sp.fetch_logo(LEAGUE_LOGO.format(id=st["emblem"]), 500)
    if elogo is not None:
        put_logo(im, ecx, ecy, er, elogo, z(70), z(3))
    else:
        d.ellipse([ecx - er, ecy - er, ecx + er, ecy + er], fill=WHITE, outline=(170, 120, 255), width=z(3)); ball(d, ecx, ecy, z(32))
    d = ImageDraw.Draw(im)
    d.line([(z(150), z(22)), (z(150), z(102))], fill=WHITE, width=z(4))
    title = " ".join(st["lines"]); sz = 66
    while d.textlength(title, font=PF(z(sz))) > z(640) and sz > 30: sz -= 2
    d.text((z(172), z(66)), title, font=PF(z(sz)), fill=WHITE, anchor="lm")
    if BRAND is None:
        infinity(d, z(872), z(60), z(20), GOLD, z(6))
        d.text((z(910), z(46)), "INFINITE", font=F("ExtraBold", z(30)), fill=WHITE, anchor="lm")
        d.text((z(910), z(76)), "SPORT", font=F("ExtraBold", z(30)), fill=GOLD, anchor="lm")
    kind = "RESULTS" if results or (progress and all(m.get("score") for m in ms)) else ("SCORES" if progress else "FIXTURES")
    banner = f"MATCHWEEK {mw} {kind}" if mw else (f"KNOCKOUT {kind}" if knockout(lg, ms[0]["t"]) else f"MATCHWEEK {kind}")
    by0, by1 = z(116), z(170)
    for y in range(by0, by1):
        k = (y - by0) / (by1 - by0); d.line([(z(230) - z(35) * k, y), (z(850) + z(35) * k, y)], fill=grad((255, 236, 90), (240, 180, 0), k))
    d.text((WW // 2, (by0 + by1) // 2 + z(2)), banner, font=F("ExtraBold", z(52)), fill=(15, 10, 25), anchor="mm")
    d.text((WW // 2, z(188 if lg == UCL else 196)), (f"DATES IN {zone.upper()}" if results else f"KICK-OFF TIMES: {zone.upper()}"), font=F("ExtraBold", z(30)), fill=(215, 205, 255), anchor="mm")
    days = []
    for m in ms:
        k = m["t"].astimezone(tz).date()
        if not days or days[-1][0] != k: days.append((k, []))
        days[-1][1].append(m)
    Y0, Y1 = (206 if lg == UCL else 222), H - STRIP - 8
    DH, GAPD = ((44, 6) if lg == UCL else (48, 6)); n = len(ms)
    RH = min(110, (Y1 - Y0 - (DH + GAPD) * len(days)) / n)
    y = Y0
    lr = min(46, RH * 0.46); nf = (min(58, RH * 0.72) if lg == UCL else min(58, RH * 0.58) - 1); tf = min(40, RH * 0.40)
    for k, lst in days:
        # bright gold date bar across the card width
        # centred yellow date tab, so it stands out from the purple background
        d.rounded_rectangle([z(230), z(y + 6), WW - z(230), z(y + DH - 2)], z(22), fill=(0, 0, 0))
        d.rounded_rectangle([z(230), z(y + 2), WW - z(230), z(y + DH - 4)], z(22), fill=(250, 214, 30))
        for yy in range(z(y + 2) + z(3), z(y + DH - 4) - z(3)):
            k2 = (yy - z(y + 2)) / max(1, z(DH - 6)); xx = z(230) + z(22)
            d.line([(xx, yy), (WW - xx, yy)], fill=grad((255, 236, 90), (240, 190, 0), k2))
        d.rounded_rectangle([z(230), z(y + 2), WW - z(230), z(y + DH - 4)], z(22), outline=(255, 245, 180), width=z(3))
        d.text((WW // 2, z(y + DH / 2) + z(1)), k.strftime("%A %d %B").upper(), font=F("ExtraBold", z(38)), fill=(10, 4, 30), anchor="mm")
        y += DH + GAPD / 2
        for m in lst:
            # Dec 2026 (Amisha): every matchweek picture uses the Champions League results look -
            # dark navy bar per game, crest at each edge, big white names, WHITE score/time box with black digits
            box = Image.new("RGBA", (WW, HH), (0, 0, 0, 0)); bd = ImageDraw.Draw(box)
            x0, x1, ya, yb = z(22), WW - z(22), z(y + 4), z(y + RH - 4)
            for yy in range(ya, yb):
                k2 = (yy - ya) / max(1, yb - ya)
                bd.line([(x0 + z(14), yy), (x1 - z(14), yy)], fill=grad((22, 26, 78), (8, 10, 40), k2) + (245,))
            bd.rounded_rectangle([x0, ya, x1, yb], z(16), outline=(140, 150, 230, 255), width=z(2))
            mask = Image.new("L", (WW, HH), 0); ImageDraw.Draw(mask).rounded_rectangle([x0, ya, x1, yb], z(16), fill=255)
            fillim = Image.new("RGBA", (WW, HH), (0, 0, 0, 0)); fd = ImageDraw.Draw(fillim)
            for yy in range(ya, yb):
                k2 = (yy - ya) / max(1, yb - ya)
                fd.line([(x0, yy), (x1, yy)], fill=grad((24, 28, 84), (8, 10, 40), k2) + (245,))
            im.paste(fillim, (0, 0), mask); im.alpha_composite(box); d = ImageDraw.Draw(im); cy = z(y + RH / 2)
            for (x, logo, name) in ((80, m["hl"], m["h"]), (W - 80, m["al"], m["a"])):
                lg_im = sp.fetch_logo(logo, 400) if logo else None
                if not put_logo(im, z(x), cy, z(lr), lg_im, z(lr * 1.72), z(3)):
                    initials(d, z(x), cy, name, z(lr * 1.6))
                d = ImageDraw.Draw(im)
            for (x, name, anc) in ((140, m["h"], "lm"), (W - 140, m["a"], "rm")):
                s = nf
                while d.textlength(name, font=F("ExtraBold", z(s))) > z(285) and s > 18: s -= 1
                d.text((z(x) + z(2), cy + z(3)), name, font=F("ExtraBold", z(s)), fill=(0, 0, 0), anchor=anc)
                d.text((z(x), cy), name, font=F("ExtraBold", z(s)), fill=WHITE, anchor=anc)
            tt = m["score"] if m.get("score") else ("TBC" if m["tbd"] else m["t"].astimezone(tz).strftime("%H:%M"))
            bw, bh = 118, min(RH * 0.36, 34)
            d.rounded_rectangle([WW // 2 - z(bw / 2 + 4), cy - z(bh) + z(4), WW // 2 + z(bw / 2 + 4), cy + z(bh) + z(4)], z(10), fill=(0, 0, 0))
            d.rounded_rectangle([WW // 2 - z(bw / 2 + 4), cy - z(bh), WW // 2 + z(bw / 2 + 4), cy + z(bh)], z(10), fill=WHITE, outline=(200, 205, 230), width=z(2))
            if m.get("score"):
                hs, as_ = [x.strip() for x in tt.split("-")]
                sf = min(64, bh * 1.75)
                for xx, tx in ((WW // 2 - z(36), hs), (WW // 2 + z(36), as_)):
                    d.text((xx, cy + z(1)), tx, font=F("ExtraBold", z(sf)), fill=(10, 10, 20), anchor="mm")
                d.text((WW // 2, cy + z(1)), "-", font=F("ExtraBold", z(sf * 0.8)), fill=(10, 10, 20), anchor="mm")
            else:
                d.text((WW // 2, cy + z(1)), tt, font=F("ExtraBold", z(min(44, bh * 1.25))), fill=(40, 20, 110), anchor="mm")
            y += RH
        y += GAPD / 2
    d.rectangle([0, HH - z(STRIP), WW, HH], fill=(10, 6, 40))
    d.text((WW // 2, HH - z(STRIP) // 2), ("WHICH TEAM WILL ULTIMATELY WIN THE CHAMPIONS LEAGUE?" if lg == UCL else (BRAND or "FOLLOW INFINITE SPORT FOR MORE UPDATES")), font=F("ExtraBold", z(26)), fill=GOLD, anchor="mm")
    return im.convert("RGB")


def matchweek(lg, ms, results=False, progress=False):
    """Round number = most common (games played + 1) among the teams in these fixtures."""
    if knockout(lg, ms[0]["t"]):
        return None
    try:
        rows = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]
        mp = {}
        for r in rows:
            for key in (r.get("team"), r.get("full")):
                if key: mp[ALIAS.get(key, key)] = r["mp"]
        add = lambda m: 0 if (results or (progress and m.get("score"))) else 1
        vals = [mp[t] + add(m) for m in ms for t in (m["h"], m["a"]) if t in mp]
        return max(set(vals), key=vals.count) if vals else None
    except Exception as e:
        print(f"[{lg}] matchweek unknown ({e})", file=sys.stderr)
        return None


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


def texts(lg, ms, results=False, progress=False, mw=None):
    tz, zone = ZoneInfo(TZ[lg][0]), zone_label(lg, ms[0]["t"])
    name = sp.LEAGUES.get(lg, {}).get("name") or ("Champions League" if lg == UCL else lg)
    if progress:
        done = [m for m in ms if m.get("score")]; left = [m for m in ms if not m.get("score")]
        wk = f"matchweek {mw}" if mw else "this matchweek"
        cap = f"⚽ {name} {wk} {'so far' if left else 'results'}\n\n" + "\n".join(f"{m['h']} {m['score']} {m['a']}" for m in done)
        if left:
            cap += "\n\n⏳ Still to play:\n" + "\n".join(
                f"{m['h']} vs {m['a']} ({m['t'].astimezone(tz):%a %H:%M})" for m in left) + f"\n(times in {zone})"
        cap += f"\n\nWhich result surprised you most? 👇\n{HASH[lg]} #InfiniteSport"
        trw = f"{mw}. hafta" if mw else "bu hafta"
        com = [("tr", f"⚽ {name} {trw}: {len(done)} maç oynandı" + (f", {len(left)} maç kaldı" if left else "") +
                ". En çok hangi sonuç sizi şaşırttı? 👇")] if lg == "tur.1" else []
        loc = sp.LOCAL_LANG.get(lg)
        PROG = {"es": "⚽ {lg}: {d} partidos jugados{l}. ¿Qué resultado te sorprendió más? 👇",
                "it": "⚽ {lg}: {d} partite giocate{l}. Quale risultato ti ha sorpreso di più? 👇",
                "de": "⚽ {lg}: {d} Spiele gespielt{l}. Welches Ergebnis hat dich am meisten überrascht? 👇",
                "fr": "⚽ {lg} : {d} matchs joués{l}. Quel résultat vous a le plus surpris ? 👇",
                "ar": "⚽ {lg}: أقيمت {d} مباريات{l}. أي نتيجة فاجأتك أكثر؟ 👇"}
        LEFT = {"es": ", quedan {n}", "it": ", ne restano {n}", "de": ", {n} stehen noch aus", "fr": ", il en reste {n}", "ar": "، وتبقى {n}"}
        if loc in PROG:
            com.insert(0, (loc, PROG[loc].format(lg=LGNAME.get(loc, {}).get(lg, name), d=len(done),
                                                 l=LEFT[loc].format(n=len(left)) if left else "")))
        return cap, com
    if results:
        lines = "\n".join(f"{m['h']} {m['score']} {m['a']}" for m in ms)
        cap = (f"⚽ {name} results\n\n{lines}\n\nWhich result surprised you most? 👇\n{HASH[lg]} #InfiniteSport")
        return cap, [("tr", f"⚽ {name} sonuçları: {len(ms)} maç oynandı. En çok hangi sonuç sizi şaşırttı? 👇")] if lg == "tur.1" else []
    bm = big_match(lg, ms)
    d1 = ms[0]["t"].astimezone(tz).strftime("%d %b"); d2 = ms[-1]["t"].astimezone(tz).strftime("%d %b")
    bt = bm["t"].astimezone(tz).strftime("%a %H:%M")
    cap = (f"📅 {name} matchweek fixtures\n\n{len(ms)} games from {d1} to {d2} (kick-off times in {zone}).\n"
           f"🔥 Game of the week: {bm['h']} vs {bm['a']} ({bt})\n\n"
           f"Who are you backing {'this weekend' if lg != UCL and ms[0]['t'].astimezone(tz).weekday() >= 4 else 'this week'}? Drop your predictions 👇\n{HASH[lg]} #InfiniteSport")
    langs = [l for l in (sp.LOCAL_LANG.get(lg),) if l]
    langs = list(dict.fromkeys(langs))
    com = [(l, LOC[l].format(lg=LGNAME.get(l, {}).get(lg, name), n=len(ms), h=bm["h"], a=bm["a"])) for l in langs]
    return cap, com


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--lg", required=True); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--results", action="store_true", help="results of the last ~2 days, score in place of the time")
    ap.add_argument("--progress", action="store_true", help="this matchweek so far: scores for finished games, times for the rest")
    ap.add_argument("--recent", action="store_true", help="exit 0 only if a match finished in the last 36 h (no post)")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    if a.recent:
        rec = [m for m in fixtures(a.lg, now, True) if now - m["t"] < dt.timedelta(hours=36)]
        print(f"[{a.lg}] {len(rec)} matches finished in the last 36 h"); sys.exit(0 if rec else 1)
    if a.progress:
        ms = progress_round(a.lg, now)
        if not ms or not any(m.get("score") for m in ms):
            print(f"[{a.lg}] no finished games in this matchweek yet"); return
        if now.astimezone(ZoneInfo("Asia/Kathmandu")).weekday() in (2, 3, 4) and not any(m.get("score") and now - m["t"] < dt.timedelta(hours=24) for m in ms):
            print(f"[{a.lg}] no games last night - no midweek update"); return      # 30 Dec 2026 (Amisha): Wed-Fri mornings only after a midweek round
        mw = matchweek(a.lg, ms, progress=True)
        img = render(a.lg, ms, mw, progress=True); cap, com = texts(a.lg, ms, progress=True, mw=mw)
        os.makedirs("out", exist_ok=True); img.save(f"out/{a.lg}_progress.png")
        print(f"[{a.lg}] matchweek so far: {sum(1 for m in ms if m.get('score'))}/{len(ms)} played\n{cap}\n" + "\n".join(f"[{l}] {t}" for l, t in com))
        return publish(a, img, cap, com)
    ms = fixtures(a.lg, now, a.results)
    if not ms:
        print(f"[{a.lg}] no {'recent results' if a.results else 'upcoming fixtures'} found"); return
    if not a.results and not whole_round(a.lg, ms, now): return
    img = render(a.lg, ms, matchweek(a.lg, ms, a.results), a.results); cap, com = texts(a.lg, ms, a.results)
    os.makedirs("out", exist_ok=True); img.save(f"out/{a.lg}_{'results' if a.results else 'fixtures'}.png")
    print(f"[{a.lg}] {len(ms)} fixtures\n{cap}\n" + "\n".join(f"[{l}] {t}" for l, t in com))
    publish(a, img, cap, com)


def publish(a, img, cap, com):
    if a.dry_run:
        return
    page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
    res = sp.fb_post_photo(page, token, sp.to_png(img), cap)
    pid = res.get("post_id") or res.get("id"); print(f"[{a.lg}] posted {pid}")
    try: sp.fb_like(pid, token)
    except Exception as e: print(f"like failed: {e}", file=sys.stderr)
    sp.cross_engage(pid, a.lg)
    for l, t in com:
        try: sp.fb_comment_text(pid, token, t); print(f"[{a.lg}] comment [{l}] posted")
        except Exception as e: print(f"[{a.lg}] comment [{l}] failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
