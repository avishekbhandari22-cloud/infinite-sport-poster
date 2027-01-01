"""EFL Championship table for Infinite Sport and Sports Premier (Amisha, 26 Dec 2026). Run by hand from efl.yml.
All 24 clubs in one picture, the day's results in the caption (Amisha, 26 Dec). Does not change the regular scripts: the Championship
settings are added to poster.py / sp_poster.py only while this runs.
  python efl_table.py --page is|sp [--dry-run]"""
import argparse, datetime as dt, inspect, os, re, sys, time
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import standings_post as sp, stadium as S, poster as P, sp_poster as SP, cups

LG = "eng.2"; HALF = 12
ALIAS = {"Wolverhampton Wanderers": "Wolves", "West Bromwich Albion": "West Brom", "Queens Park Rangers": "QPR", "Sheffield United": "Sheffield Utd",
         "West Ham United": "West Ham", "Preston North End": "Preston", "Bolton Wanderers": "Bolton", "Blackburn Rovers": "Blackburn",
         "Charlton Athletic": "Charlton", "Birmingham City": "Birmingham", "Norwich City": "Norwich", "Swansea City": "Swansea", "Cardiff City": "Cardiff",
         "Derby County": "Derby", "Lincoln City": "Lincoln", "Stoke City": "Stoke", "Middlesbrough": "Middlesbrough"}
P.ALIAS.update(ALIAS)
nm = lambda r: ALIAS.get(r.get("full") or r["team"], r["team"])
LOGO = None  # league logo, set in main()

DAY = os.environ.get("EFL_DATE") or ""   # e.g. 20261226 for the scheduled 4 am post
BASE = int(os.environ.get("EFL_BASE") or 24 * 22)   # club games in the table before the day (24 clubs x games each); 24*24 = 576 on 1 Jan 2027
POST_AT = os.environ.get("POST_AT") or ""   # e.g. 2027-01-01T18:45:00Z: wait until then, then load the table and post
DN = {"1226": "Boxing Day", "0101": "New Year's Day"}.get(DAY[4:], "")


def wait_until():
    if not POST_AT: return
    t = dt.datetime.fromisoformat(POST_AT.replace("Z", "+00:00")); w = (t - dt.datetime.now(dt.timezone.utc)).total_seconds()
    print(f"waiting {int(max(0, w))} s for {POST_AT}"); time.sleep(max(0, w))


def fresh_rows(load, tries=int(os.environ.get("EFL_TRIES") or 7)):
    """Scheduled post: wait until the table already includes the day's finished games, otherwise do not post.
    EFL_ALL=true: also wait until every game of the day is finished (Amisha, 1 Jan: post once Burnley v Sheffield Utd is over)."""
    for i in range(tries):
        rows, evs = load(); done = sum(bool(e["competitions"][0]["status"]["type"].get("completed")) for e in evs)
        alldone = os.environ.get("EFL_ALL") != "true" or done == len(evs)
        if not DAY or (done and alldone and sum(r["mp"] for r in rows) >= BASE + 2 * done): return rows, evs
        print(f"table not updated yet ({done} finished, {sum(r['mp'] for r in rows)} games counted)")
        if i < tries - 1: time.sleep(300)
    sys.exit("table still not updated - not posting")


def already(page, tok):
    """True when a Championship post is on the page since 21:00 UTC on the day (so a backup run never posts twice)."""
    if not DAY: return False
    import urllib.parse, urllib.request, json
    since = f"{DAY[:4]}-{DAY[4:6]}-{DAY[6:]}T21:00:00"
    if POST_AT: since = (dt.datetime.fromisoformat(POST_AT.replace("Z", "+00:00")) - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%S")
    try:
        q = urllib.parse.urlencode(dict(fields="message,created_time", limit=15, access_token=tok))
        with urllib.request.urlopen(f"https://graph.facebook.com/v21.0/{page}/posts?{q}", timeout=30) as r: data = json.load(r)["data"]
        return any("Championship" in (p.get("message") or "") and p["created_time"][:19] >= since for p in data)
    except Exception as e:
        print("could not check earlier posts:", type(e).__name__); return os.environ.get("BACKUP") == "true"



def is_dark(px):
    """Dark or plain-blue crests (QPR, Millwall, Preston) get a white disc on the dark rows."""
    r, g, b = (sum(p[i] for p in px) / len(px) for i in range(3)); l = .3 * r + .59 * g + .11 * b
    return l < 70 or (l < 115 and b > r + 30)


def patched(mod, name, *subs):
    """The page's own table renderer, but numbering rows by their real place (needed for places 13-24)."""
    key = "_efl_" + name
    if key in mod.__dict__: return mod.__dict__[key]
    mod._efl_dark = is_dark
    src = inspect.getsource(getattr(mod, name)).replace(f"def {name}(", f"def {key}(", 1)
    for a, b in subs:
        if a not in src: raise RuntimeError(f"{name}: '{a[:40]}' not found")
        src = src.replace(a, b)
    exec(compile(src, name, "exec"), mod.__dict__); return mod.__dict__[key]


def disc(im, cx, cy, r, ring, k=1):
    """White disc with the league logo."""
    x = lambda v: int(round(v * k)); d = ImageDraw.Draw(im)
    d.ellipse([x(cx - r), x(cy - r), x(cx + r), x(cy + r)], fill=(255, 255, 255), outline=ring, width=x(5))
    if LOGO is not None:
        e = S.trim(LOGO); f = x(r * 1.36) / max(e.size); e = e.resize((int(e.width * f), int(e.height * f)), Image.LANCZOS)
        im.alpha_composite(e, (int(x(cx) - e.width / 2), int(x(cy) - e.height / 2)))


def beams(size, top, bot, col):
    w, h = size; im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for y in range(h): d.line([(0, y), (w, y)], fill=S.grad(top, bot, min(1, y / h * 1.2)))
    l = Image.new("RGB", size); ld = ImageDraw.Draw(l)
    for x0, w0 in ((.02, .10), (.30, .05), (.70, .06), (.90, .10)):
        ld.polygon([(w * x0, 0), (w * (x0 + w0), 0), (w * (x0 + w0 * 2.2 + .12), h * .42), (w * (x0 + .10), h * .42)], fill=col)
    return ImageChops.add(im, l.filter(ImageFilter.GaussianBlur(w // 40)))


def render_is(rows, season, mw):
    P.CFG[LG] = dict(title=["CHAMPIONSHIP"], style="it", sw=300, sep=246, tx=278, ty=[98], sy=192, tag="THE ROAD TO THE PREMIER LEAGUE", name="EFL CHAMPIONSHIP",
                     panel=(256, 246, 1054, 1262), cols=(306, 392, 452, 790, 893, 995), acc=(30, 150, 255), hi=(8, 72, 196), c1=(3, 10, 40), c2=(6, 40, 110), ray=(16, 70, 150))
    def bg(lg, cfg):
        im = beams((P.W, P.H), cfg["c1"], cfg["c2"], cfg["ray"]).convert("RGBA"); return im
    P.background = bg
    f = patched(P, "render_poster", ("if px and sum(0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2] for p in px) / len(px) < 70:", "if px and _efl_dark(px):"), ("lr = RH * 0.40", "lr = RH * 0.37"), ("str(i + 1)", 'str(r["pos"])'), ("ry0 + RH", "ry0 + OFF"), ("nsz = max(26", 'OFF = RH if rows[0]["pos"] == 1 else 0\n    nsz = max(26'),
                ("im.alpha_composite(hl); pts_band()", '(im.alpha_composite(hl) if r["pos"] == 1 else None); pts_band()'))
    im = f(LG, rows, sp.fetch_logo, season, mw).convert("RGBA"); disc(im, 130, 136, 98, (30, 150, 255), P.K); return im.convert("RGB")


def render_sp(rows, season, mw):
    SP.SPCFG[LG] = dict(title=["CHAMPIONSHIP"], style="it", name="EFL CHAMPIONSHIP", sw=130, tw=220, cut=0, tb=0)
    SP._bg = lambda lg, cut, tb: beams((SP.s(SP.W), SP.s(SP.H)), (18, 18, 36), (112, 66, 8), (84, 62, 16)).convert("RGBA")
    f = patched(SP, "render_sp", ("if px and sum(0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2] for p in px) / len(px) < 70:", "if px and _efl_dark(px):"), ("lr = RH * 0.42", "lr = RH * 0.36"), ("top = i == 0", 'top = r["pos"] == 1'), ("str(i + 1)", 'str(r["pos"])'), ("min(38, int(RH * 0.74))", "min(44, int(RH * 0.74))"))
    im = f(LG, rows, sp.fetch_logo, season, mw).convert("RGBA"); disc(im, 958, 118, 92, SP.GOLD, SP.K); return im.convert("RGB")


def load():
    d = DAY or dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")
    return sp.parse_standings(sp.http_json(sp.ESPN.format(lg=LG)))[0]["rows"], sp.http_json(sp.ESPN_SB.format(lg=LG, d=d)).get("events", [])


def scorers(c, tid):
    """Goalscorers of one club, e.g. "Hardie 79', Smith 12', 40' pen"."""
    out = {}
    for d in c.get("details") or []:
        if not d.get("scoringPlay") or d.get("shootout") or str((d.get("team") or {}).get("id")) != tid: continue
        p = (d.get("athletesInvolved") or [{}])[0]; n = p.get("shortName") or p.get("displayName") or ""; n = re.sub(r"^[A-Z]\. ", "", n)
        if n: out.setdefault(n, []).append((d.get("clock") or {}).get("displayValue", "") + (" og" if d.get("ownGoal") else " pen" if d.get("penaltyKick") else ""))
    return ", ".join(f"{n} {', '.join(t)}" for n, t in out.items())


def today(evs):
    """The day's Championship games."""
    out = []
    for ev in evs:
        c = ev["competitions"][0]; h = next(x for x in c["competitors"] if x["homeAway"] == "home"); a = next(x for x in c["competitors"] if x["homeAway"] == "away")
        n = lambda t: ALIAS.get(t["team"].get("displayName"), t["team"].get("shortDisplayName"))
        out.append(dict(h=n(h), a=n(a), hs=h.get("score"), as_=a.get("score"), st="post" if c["status"]["type"].get("completed") else ("in" if c["status"]["type"].get("state") == "in" else "pre"), clk=c["status"].get("displayClock") or "", t=ev["date"][11:16], g="; ".join(x for x in (scorers(c, str(h["team"]["id"])), scorers(c, str(a["team"]["id"]))) if x)))
    return out


def when_line(ms):
    done = [m for m in ms if m["st"] == "post"]; live = [m for m in ms if m["st"] == "in"]; d = f" {DN}" if DN else ""
    if not ms: return ""
    if not done: return f"This is the table before today's {len(ms)}{d} games."
    if len(done) == len(ms): return f"Updated after all {len(ms)}{d} games."
    t = f"Updated after {len(done)} of today's {len(ms)}{d} games."
    if live: t += " Still being played: " + ", ".join(f"{m['h']} v {m['a']}" for m in live) + "."
    return t


def lead_line(r):
    g = r[0]["pts"] - r[1]["pts"]
    return f"{nm(r[0])} lead by {g} point{'s' if g != 1 else ''}." if g else f"{nm(r[0])} and {nm(r[1])} are level on {r[0]['pts']} points."


def top_result(r, done):
    """Opening line (Amisha: captions open with the day's result, top club's game first)."""
    if not done: return ""
    pos = {nm(x): x["pos"] for x in r}; m = min(done, key=lambda m: min(pos.get(m["h"], 99), pos.get(m["a"], 99)))
    hs, as_ = int(m["hs"]), int(m["as_"])
    if hs == as_: return f"⚽ {m['h']} and {m['a']} drew {hs}-{as_}."
    w, l, a, b = (m["h"], m["a"], hs, as_) if hs > as_ else (m["a"], m["h"], as_, hs)
    return f"⚽ {w} beat {l} {a}-{b}" + (" away" if w == m["a"] else "") + "."


def caption(page, r, ms):
    done = [m for m in ms if m["st"] == "post"]; gl = lambda m, l, r: f"{l}{m['g']}{r}" if m["g"] else ""
    po = ", ".join(nm(x) for x in r[2:8]); rel = ", ".join(nm(x) for x in r[21:24])
    if page == "is":
        lead = top_result(r, done)
        res = "\n".join(f"⚽ {m['h']} {m['hs']}-{m['as_']} {m['a']}{gl(m, ' (', ')')}" for m in done)
        return (f"🏆 EFL Championship table\n\n" + (f"{lead}\n\n" if lead else "") + f"{nm(r[0])} are top on {r[0]['pts']} points, with {nm(r[1])} second on {r[1]['pts']}.\n{when_line(ms)}\n\n"
                f"⬆️ Automatic promotion places: {nm(r[0])}, {nm(r[1])}\n🔵 Play-off places (3rd to 8th this season): {po}\n🔻 Bottom three: {rel}\n\n"
                + (f"Today's results:\n{res}\n\n" if res else "") + "Who is going up to the Premier League?\n\n#EFL #Championship #InfiniteSport")
    res = "\n".join(f"▪️ {m['h']} {m['hs']}–{m['as_']} {m['a']}{gl(m, ' | ', '')}" for m in done)
    return ("🏆 The race to the Premier League: Championship table\n\n" + "\n".join(f"{m} {nm(x)} – {x['pts']} pts" for m, x in zip("🥇🥈🥉", r[:3])) +
            f"\n\n{lead_line(r)} {when_line(ms)}\n\n" + (f"📋 Full-time scores\n{res}\n\n" if res else "") + "Where does your club finish? 👇\n\n#SportsPremier #EFLChampionship #Football")


def main():
    global LOGO
    ap = argparse.ArgumentParser(); ap.add_argument("--page", required=True, choices=["is", "sp"]); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    wait_until(); rows, evs = fresh_rows(load)
    if len(rows) != 24: sys.exit(f"expected 24 clubs, got {len(rows)} - not posting")
    LOGO = sp.fetch_logo(S.LEAGUE_LOGO.format(id=24), 500); ms = today(evs); mw = max(r["mp"] for r in rows)
    for r in rows: print(r["pos"], r["full"], r["mp"], r["gd"], r["pts"])
    print([(m["h"], m["a"], m["st"], m["t"]) for m in ms])
    f = render_is if a.page == "is" else render_sp
    if not DAY and [m for m in ms if m["st"] == "post"] and sum(r["mp"] for r in rows) < BASE + 2 * len([m for m in ms if m["st"] == "post"]): sys.exit("table not updated yet")
    print("games counted:", sum(r["mp"] for r in rows), "base:", BASE, "finished today:", sum(m["st"] == "post" for m in ms), "live:", [(m["h"], m["a"], m["hs"], m["as_"], m["clk"]) for m in ms if m["st"] == "in"])
    main_ = f(rows, "", mw); cap = caption(a.page, rows, ms); print(cap)
    os.makedirs("out", exist_ok=True); p1 = sp.to_png(main_)
    open(f"out/efl_{a.page}_main.png", "wb").write(p1)
    open(f"out/efl_{a.page}.txt", "w", encoding="utf-8").write(cap)
    if a.dry_run: return
    if a.page == "is": page, tok = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
    else:
        import sp_fixtures; page, tok = sp_fixtures.page_key()
    if already(page, tok): print(f"[{a.page}] already posted - skipped"); return
    try: res = sp.fb_post_photo(page, tok, p1, cap)
    except Exception as e: sys.exit(f"[{a.page}] ERROR posting: {e} {e.read().decode()[:400] if hasattr(e, 'read') else ''}")
    pid = res.get("post_id") or res["id"]; print(f"[{a.page}] posted {pid}"); time.sleep(5)
    try: sp.fb_like(pid, tok); print(f"[{a.page}] liked")
    except Exception as e: print(f"[{a.page}] like failed: {e}")


if __name__ == "__main__": main()
