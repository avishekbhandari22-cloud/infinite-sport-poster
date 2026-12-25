"""Single-match cup result cards for Infinite Sport and Sports Premier (Amisha, 22 Dec 2026).
One picture per match: score, scorers, who won and which round they reached. Each page has its own look and caption.

python cup_result.py --key fb|inter|nassr|gs [--score 3-0] [--hg "A 10';B 50'"] [--ag "..."] [--pens 4-2] [--aet] [--test] [--pages is,sp]
With --score it posts straight away. Without it, it waits for the final score (ESPN or TheSportsDB) and then posts.
Never posts the same match twice on a page (state/result_posts.json is claimed right before posting).
--fixtures posts the ready-made fixtures pictures in cup_assets/ on each page.
"""
import argparse, datetime as dt, os, random, sys, time, unicodedata
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import standings_post as sp
import result_card as RC
import result_post as RP

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "cup_assets")
s, D, IN, BC = RC.s, RC.D, RC.IN, RC.BC; W, H, WHITE = 1080, 1350, (255, 255, 255)
TC = dict(comp="TURKISH CUP", cc="Turkish Cup", stage="5TH ROUND", pal="tur.1", lg="tur.1", logo=None, final=False, tags="#TurkishCup")
M = {
    "fb": dict(TC, home="Fenerbahçe", away="Erzincanspor", ha="fenerbahce", aa="erzincanspor", hc=(0, 45, 114), ac=(190, 16, 24),
               date="22 DECEMBER 2026", ko="2026-12-22T17:30", tsdb="2646415"),
    "gs": dict(TC, home="Galatasaray", away="Muşspor", ha="galatasaray", aa="musspor", hc=(168, 25, 46), ac=(120, 92, 0),
               date="23 DECEMBER 2026", ko="2026-12-23T17:30", tsdb="2646416"),
    "inter": dict(comp="SUPERCOPPA ITALIANA", cc="Supercoppa Italiana", stage="FINAL", pal="ita.1", lg="ita.1", logo="supercoppa", final=True,
                  tags="#SupercoppaItaliana", home="Inter", away="Lazio", ha="inter", aa="lazio", hc=(0, 72, 168), ac=(70, 150, 200),
                  date="22 DECEMBER 2026", ko="2026-12-22T20:00", espn=("ita.super_cup", "20261222", "401928184")),
    "nassr": dict(comp="SAUDI SUPER CUP", cc="Saudi Super Cup", stage="FINAL", pal="ksa.1", lg="ksa.1", logo="saudi_super_cup", final=True,
                  tags="#SaudiSuperCup", home="Al Ahli", away="Al Nassr", ha="al_ahli", aa="al_nassr", hc=(0, 110, 60), ac=(20, 50, 130),
                  date="23 DECEMBER 2026", ko="2026-12-23T16:00"),
}
plain = lambda t: "".join(c for c in unicodedata.normalize("NFKD", t.replace("ı", "i")) if not unicodedata.combining(c)).lower().replace("-", " ")


def crests(m):
    """HD crest from the league table feed, then TheSportsDB, then the small saved copy."""
    out = {}
    try:
        for r in sp.parse_standings(sp.http_json(sp.ESPN.format(lg=m["lg"])))[0]["rows"]:
            for side in ("home", "away"):
                if plain(m[side]) in (plain(r["team"]), plain(RC.nice(m["lg"], r["team"]))) and r.get("logo"):
                    out[side] = sp.fetch_logo(r["logo"], 500)
    except Exception as e:
        print("table crests:", e)
    if m.get("tsdb") and (not out.get("home") or not out.get("away")):
        try:
            e = tsdb(m)
            for side, k in (("home", "strHomeTeamBadge"), ("away", "strAwayTeamBadge")):
                if not out.get(side): out[side] = sp.fetch_logo(e.get(k), 500)
        except Exception as e:
            print("sportsdb crests:", e)
    for side, k in (("home", "ha"), ("away", "aa")):
        print("crest", side, "HD" if out.get(side) else "saved copy")
        out[side] = out.get(side) or Image.open(f"{A}/{m[k]}.png").convert("RGBA")
    return out


def tsdb(m): return sp.http_json("https://www.thesportsdb.com/api/v1/json/123/lookupevent.php?id=" + m["tsdb"])["events"][0]


def final(m):
    """{'hs','as_','hg','ag','pens','aet'} once the match is over, else None."""
    if m.get("espn"):
        lg, day, eid = m["espn"]
        ev = next(e for e in sp.http_json(sp.ESPN_SB.format(lg=lg, d=day))["events"] if e["id"] == eid)
        c = ev["competitions"][0]; st = c["status"]["type"]
        print(RP.NOW().strftime("%H:%M"), st.get("name"), st.get("shortDetail"), flush=True)
        if not st.get("completed"): return None
        h, a = (next(x for x in c["competitors"] if x["homeAway"] == k) for k in ("home", "away"))
        pens = (int(h["shootoutScore"]), int(a["shootoutScore"])) if h.get("shootoutScore") is not None and a.get("shootoutScore") is not None else None
        c = dict(c, details=[x for x in c.get("details", []) or [] if not x.get("shootout")])
        return dict(hs=int(h["score"]), as_=int(a["score"]), hg=RP.scorers(c, str(h["team"]["id"])), ag=RP.scorers(c, str(a["team"]["id"])),
                    pens=pens, aet="AET" in st.get("name", "") or "AET" in (st.get("shortDetail") or "") or bool(pens))
    if m.get("tsdb"):
        e = tsdb(m); st = (e.get("strStatus") or "").upper(); print(RP.NOW().strftime("%H:%M"), st, e.get("intHomeScore"), e.get("intAwayScore"), flush=True)
        if st in ("FT", "AET", "MATCH FINISHED") and e.get("intHomeScore") not in (None, "") and e.get("intAwayScore") not in (None, ""):
            r = dict(hs=int(e["intHomeScore"]), as_=int(e["intAwayScore"]), hg=[], ag=[], pens=None, aet=st == "AET")
            return r if r["hs"] != r["as_"] else None   # a level cup tie needs penalties: leave it to a checked --score run
    return None


def winner(r):
    x, y = r["pens"] or (r["hs"], r["as_"])
    if x == y: sys.exit("level score and no penalties given - nothing posted")
    return "home" if x > y else "away"


def background(theme, pal):
    im = Image.new("RGB", (s(W), s(H))); d = ImageDraw.Draw(im)
    for y in range(s(H)): d.line([(0, y), (s(W), y)], fill=RC.grad(pal["top"], pal["bot"], y / s(H)))
    g = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(g)
    gd.ellipse([60, 160, 1020, 760], fill=tuple(int(c * .5) for c in pal["glow"]))
    gd.ellipse([180, 1120, 900, 1420], fill=tuple(int(c * .35) for c in pal["glow"]))
    g = g.filter(ImageFilter.GaussianBlur(110))
    b = Image.new("RGB", (W, H)); bd = ImageDraw.Draw(b)
    for x0 in (30, 860):   # floodlight banks
        for i in range(7):
            for j in range(3): bd.ellipse([x0 + i * 30, 214 + j * 26, x0 + 15 + i * 30, 229 + j * 26], fill=(255, 255, 255))
    g = ImageChops.add(ImageChops.add(g, b.filter(ImageFilter.GaussianBlur(34))), b.filter(ImageFilter.GaussianBlur(5)))
    return ImageChops.add(im, g.resize(im.size, Image.BICUBIC)).convert("RGBA")


def brush(im, cx, cy, w, h, col, seed):
    rnd = random.Random(seed); d = ImageDraw.Draw(im)
    n = 11
    for i in range(n):
        y = cy - h / 2 + h * i / n
        d.rectangle([s(cx - w / 2 + rnd.uniform(-2, 20)), s(y), s(cx + w / 2 - rnd.uniform(-2, 20)), s(y + h / n + 1)], fill=col)


def trophy(dr, x, y, k, col):
    dr.poly([(x - 30 * k, y - 40 * k), (x + 30 * k, y - 40 * k), (x + 24 * k, y - 4 * k), (x + 6 * k, y + 12 * k), (x + 6 * k, y + 26 * k), (x + 20 * k, y + 40 * k),
             (x - 20 * k, y + 40 * k), (x - 6 * k, y + 26 * k), (x - 6 * k, y + 12 * k), (x - 24 * k, y - 4 * k)], fill=col)
    for q in (-1, 1): dr.d.arc(dr.P([x + q * 34 * k - 16 * k, y - 34 * k, x + q * 34 * k + 16 * k, y - 2 * k]), 0, 360, fill=col, width=s(6 * k))


def render(theme, m, r, cr):
    pal = RC.PAL[(theme, m["pal"] if theme == "is" else None)]; acc = pal["acc"]
    im = background(theme, pal); dr = D(im); win = winner(r)
    def badge(cx, cy, z):
        dr.rrect([cx - z / 2, cy - z / 2, cx + z / 2, cy + z / 2], 24, fill=WHITE, outline=acc, width=5)
        if m["logo"]: RC.paste_logo(im, Image.open(f"{A}/{m['logo']}.png"), cx, cy, z * .78, shadow=False)
        else: trophy(dr, cx, cy, z / 130, (200, 140, 0))
    if theme == "is":
        badge(540, 84, 124); RC.infinite_mark(dr, 920, 56, acc)
        dr.text((540, 186), m["comp"], IN(54, True), WHITE, "mm"); dr.text((540, 238), m["stage"], BC("ExtraBold", 42), acc, "mm")
    else:
        lg = Image.open(os.path.join(HERE, "sp_logo.png")).convert("RGBA").resize((s(150), s(150)), Image.LANCZOS)
        mk = Image.new("L", lg.size, 0); ImageDraw.Draw(mk).ellipse([4, 4, lg.width - 4, lg.height - 4], fill=255); im.paste(lg, (s(34), s(28)), mk)
        dr.text((210, 76), "SPORTS PREMIER", IN(46, True), WHITE, "lm"); dr.text((212, 128), "FULL-TIME RESULT", BC("ExtraBold", 36), acc, "lm")
        badge(972, 102, 124)
        dr.rrect([28, 200, 1052, 264], 8, fill=acc); t = f"{m['comp']} · {m['stage']}"
        dr.text((540, 233), t, dr.fit(t, lambda z: IN(z, True), 44, 960), (16, 12, 4), "mm")
    for side, cx in (("home", 200), ("away", 880)): RC.paste_logo(im, cr[side], cx, 430, 262)
    dr = D(im)
    dr.text((540, 410), f"{r['hs']} - {r['as_']}", dr.fit(f"{r['hs']} - {r['as_']}", IN, 176, 344), WHITE, "mm")
    pill = f"PENS {r['pens'][0]}-{r['pens'][1]}" if r["pens"] else ("AFTER EXTRA TIME" if r["aet"] else "FULL-TIME")
    dr.rrect([400, 520, 680, 578], 10, fill=acc); dr.text((540, 550), pill, dr.fit(pill, lambda z: BC("ExtraBold", z), 44, 256), (16, 12, 4), "mm")
    for side, cx, col, sd in (("home", 284, m["hc"], 3), ("away", 796, m["ac"], 8)):
        brush(im, cx, 660, 488, 86, col, sd); t = m[side].upper()
        dr.text((cx, 661), t, dr.fit(t, lambda z: IN(z, True), 56, 424), WHITE, "mm")
        for i, g in enumerate(RC.pack_goals(r["hg"] if side == "home" else r["ag"])[:5]):
            dr.text((cx, 742 + i * 50), g, dr.fit(g, lambda z: BC("Bold", z), 44, 470), WHITE, "mm")
    if r["hg"] or r["ag"]:
        n = min(5, max(len(RC.pack_goals(r["hg"])), len(RC.pack_goals(r["ag"])))); dr.line([540, 722, 540, 762 + (n - 1) * 50], fill=acc, width=3)
    # who won, and what it means
    y0 = min(1010, max(910, 800 + n * 50)) if (r["hg"] or r["ag"]) else 860
    dr.rrect([40, y0, 1040, y0 + 236], 26, fill=pal["panel"], outline=acc, width=5)
    RC.paste_logo(im, cr[win], 160, y0 + 118, 170, shadow=False); dr = D(im)
    a, b = m[win].upper(), (f"{m['comp']} WINNERS" if m["final"] else "THROUGH TO THE ROUND OF 16")
    dr.text((280, y0 + 84), a, dr.fit(a, lambda z: IN(z, True), 84, 720), WHITE, "lm")
    dr.text((280, y0 + 168), b, dr.fit(b, lambda z: BC("ExtraBold", z), 60, 730), acc, "lm")
    dr.text((540, 1300), m["date"], BC("ExtraBold", 40), WHITE, "mm")
    return im.convert("RGB")


def caption(theme, m, r):
    w = winner(r); me, op = m[w], m["away" if w == "home" else "home"]
    sc = f"{m['home']} {r['hs']}-{r['as_']} {m['away']}"; ex = f" ({r['pens'][0]}-{r['pens'][1]} on penalties)" if r["pens"] else (" after extra time" if r["aet"] else "")
    means = f"{me} win the {m['cc']}!" if m["final"] else f"{me} are through to the {m['cc']} Round of 16."
    g = [f"⚽ {m[k]}: " + ", ".join(r[q]) for k, q in (("home", "hg"), ("away", "ag")) if r[q]]
    tag = "#" + plain(me).title().replace(" ", "")
    if theme == "is":
        return "\n".join([f"🔥 FULL-TIME | {sc}{ex}", "", ("🏆 " if m["final"] else "✅ ") + means, *g, "",
                          "Who was your man of the match? 👇", f"{m['tags']} {tag} #InfiniteSport"])
    return "\n".join([f"🏁 {m['cc']} {m['stage'].lower()}: {sc}{ex}", "", (f"{op} are beaten and {me} lift the trophy 🏆" if m["final"] else f"{op} are out. {me} move on to the Round of 16 ➡️"),
                      *g, "", "Did you call this result? 👇", f"#SportsPremier {m['tags']} {tag}"])


def combo(p, rs):
    """The fixtures picture updated: 22 Dec results filled in, 23 Dec fixtures left as they are."""
    im = Image.open(f"{A}/update_{p}.png").convert("RGB").resize((s(W), s(H)), Image.LANCZOS); dr = D(im)
    off = 0 if p == "is" else -4
    for k, y in (("fb", 425), ("inter", 657)):
        m, r = M[k], rs[k]; w = m[winner(r)].upper(); x = f"{r['hs']} - {r['as_']}"
        dr.text((550, y + off + 1), x, dr.fit(x, RC.PO, 50, 136), (10, 15, 44), "mm")
        t = f"{w} WIN THE SUPERCOPPA" if m["final"] else f"{w} QUALIFY FOR THE ROUND OF 16"
        t += f" ({r['pens'][0]}-{r['pens'][1]} PENS)" if r["pens"] else (" (AFTER EXTRA TIME)" if r["aet"] else "")
        dr.text((550, y + off + 95), t, dr.fit(t, lambda z: BC("Bold", z), 32, 650), (255, 214, 10), "mm")
    return im


def combo_caption(p, rs):
    L = []
    for k in ("fb", "inter"):
        m, r = M[k], rs[k]; w = m[winner(r)]
        ex = f" ({r['pens'][0]}-{r['pens'][1]} pens)" if r["pens"] else (" (after extra time)" if r["aet"] else "")
        L.append((f"{m['home']} {r['hs']}-{r['as_']} {m['away']}{ex}", f"{w} win the Supercoppa Italiana" if m["final"] else f"{w} qualify for the Turkish Cup Round of 16"))
    if p == "is":
        return "\n".join(["⚽ RESULTS – 22 December", *[f"{a} – {b}" for a, b in L], "", "📅 FIXTURES – 23 December (GMT)",
                          "Al Ahli vs Al Nassr – 16:00 (Saudi Super Cup final)", "Galatasaray vs Muşspor – 17:30 (Turkish Cup, 5th round)", "",
                          "Who wins next? 👇", "#SupercoppaItaliana #TurkishCup #SaudiSuperCup #AlNassr #Galatasaray #InfiniteSport"])
    return "\n".join(["🏁 Last night's cup results are in!", "", *[f"✅ {b}: {a}" for a, b in L], "",
                      "Next up on Wednesday: Al Nassr face Al Ahli for the Saudi Super Cup (16:00 GMT), then Galatasaray host Muşspor (17:30 GMT).", "",
                      "Ronaldo's Al Nassr or Al Ahli? 👇", "#SportsPremier #SaudiSuperCup #Football"])


def post(p, sid, img, cap):
    page, token = RP.sp_token() if p == "sp" else (os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN"))
    if not (page and token): print(f"[{p}] no Facebook key"); return False
    if p in RP.state_load().get(sid, []): print(f"[{p}] already posted - skipped"); return True
    hit = RP.already_up(page, token, cap)
    if hit: print(f"[{p}] already on the page: {hit}"); return True
    res = RP.post_with_retry(p, page, token, img, cap)
    if not res: return False
    pid = res.get("post_id") or res["id"]; print(f"[{p}] POSTED {pid}"); RP.confirm(p, pid, token)
    RP.push_files({RP.STATE: {sid: [p]}}, f"result posted: {sid} {p}")
    try: sp.fb_like(pid, token)
    except Exception as e: print("like failed:", e)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", default=""); ap.add_argument("--score", default=""); ap.add_argument("--hg", default=""); ap.add_argument("--ag", default="")
    ap.add_argument("--pens", default=""); ap.add_argument("--aet", action="store_true"); ap.add_argument("--pages", default="is,sp")
    ap.add_argument("--after", type=int, default=17); ap.add_argument("--test", action="store_true"); ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--ready", default="", help="post ready-made pictures cup_assets/NAME_is.jpg / NAME_sp.jpg with NAME_is.txt / NAME_sp.txt (once per page)")
    a = ap.parse_args(); pages = a.pages.split(","); os.makedirs("out", exist_ok=True); ok = True
    if a.ready:
        for p in pages:
            img, cap = Image.open(f"{A}/{a.ready}_{p}.jpg").convert("RGB"), open(f"{A}/{a.ready}_{p}.txt", encoding="utf-8").read().strip()
            print(f"[{p}] {img.size}\n{cap}\n"); ok &= True if a.test else post(p, "ready-" + a.ready, img, cap)
        sys.exit(0 if ok else "NOT POSTED on every page")
    if a.fixtures:
        for p in pages:
            img, cap = Image.open(f"{A}/fixtures_{p}.png"), open(f"{A}/fixtures_{p}.txt", encoding="utf-8").read().strip()
            ok &= True if a.test else post(p, "cup-fixtures-20261222", img, cap)
        sys.exit(0 if ok else "NOT POSTED on every page")
    if a.key == "combo":   # needs the Fenerbahce score by hand (--score/--pens/--aet) or from TheSportsDB; Inter-Lazio from ESPN
        two = lambda t: tuple(int(x) for x in t.split("-")); rs = {}
        if a.score: rs["fb"] = dict(hs=two(a.score)[0], as_=two(a.score)[1], hg=[], ag=[], pens=two(a.pens) if a.pens else None, aet=a.aet)
        if a.test: rs = {k: rs.get("fb", dict(hs=1, as_=0, pens=None, aet=False)) for k in ("fb", "inter")}
        end = RP.NOW() + dt.timedelta(minutes=340)
        while len(rs) < 2:
            for k in ("fb", "inter"):
                try: rs[k] = rs.get(k) or final(M[k])
                except Exception as e: print("score check failed:", str(e)[:100], flush=True)
            rs = {k: v for k, v in rs.items() if v}
            if len(rs) < 2:
                if RP.NOW() > end: sys.exit("scores not confirmed in time - nothing posted")
                time.sleep(120)
        if not a.test: time.sleep(max(0, a.after * 60))
        for p in pages:
            img, cap = combo(p, rs), combo_caption(p, rs); img.save(f"out/combo_{p}_result.png"); print(f"[{p}]\n{cap}\n")
            if not a.test: ok &= post(p, "cup-update-20261222", img, cap)
        sys.exit(0 if ok else "NOT POSTED on every page")
    m = M[a.key]; sid = "cup-" + a.key
    if a.score:
        two = lambda t: tuple(int(x) for x in t.split("-")); lst = lambda t: [x.strip() for x in t.split(";") if x.strip()]
        r = dict(hs=two(a.score)[0], as_=two(a.score)[1], hg=lst(a.hg), ag=lst(a.ag), pens=two(a.pens) if a.pens else None, aet=a.aet)
    else:
        ko = dt.datetime.fromisoformat(m["ko"]).replace(tzinfo=dt.timezone.utc); end = ko + dt.timedelta(minutes=270)
        time.sleep(max(0, min(5 * 3600, (ko + dt.timedelta(minutes=100) - RP.NOW()).total_seconds()))); seen = None
        while True:
            if all(p in RP.state_load().get(sid, []) for p in pages): print("already posted on every page"); return
            try: r = final(m)
            except Exception as e: print("score check failed:", str(e)[:100], flush=True); r = None
            if r and not seen: seen = RP.NOW(); print("FULL TIME seen", flush=True)
            if r and (RP.NOW() - seen).total_seconds() >= a.after * 60: break
            if RP.NOW() > end: sys.exit("no confirmed final score in time - nothing posted")
            time.sleep(120)
    cr = crests(m)
    built = {p: (render(p, m, r, cr), caption(p, m, r)) for p in pages}
    for p, (img, cap) in built.items():
        img.save(f"out/{a.key}_{p}_result.png"); open(f"out/{a.key}_{p}_result.txt", "w").write(cap); print(f"[{p}]\n{cap}\n")
    if a.test:
        RP.LG_FOR_PREVIEW[0] = "cup-" + a.key; RP.check_keys(); RP.preview(); return
    for p in pages: ok &= post(p, sid, *built[p])
    if not ok: sys.exit("NOT POSTED on every page")


if __name__ == "__main__":
    main()
