"""Full-time score + TOP 10 table post on Infinite Sport and Sports Premier (Amisha, 18 Dec 2026).

python result_post.py --lg tur.1 --team Fenerbahce [--after 17] [--sp-gap 6] [--dry-run] [--test] [--block-day]

Waits until ESPN shows the match finished, then posts `--after` minutes after the full-time whistle:
Infinite Sport first (league colours), Sports Premier `--sp-gap` minutes later (black + gold, own caption).
The table is read twice, 20 s apart, and must already count tonight's match for both clubs before anything posts.
Never posts the same match twice on a page (state/result_posts.json, checked on GitHub right before posting).
--block-day also marks the league's match day in state/posted.json (and the matchweek in state/posted_sp.json) so the
night timer doesn't post a second, plain table for the same games.
--test uses the club's most recent finished match and builds pictures only (implies --dry-run).
"""
import argparse, datetime as dt, json, os, random, subprocess, sys, time
from zoneinfo import ZoneInfo
import standings_post as sp
import result_card as RC

STATE = "state/result_posts.json"
NICE = {"tur.1": "Süper Lig", "ita.1": "Serie A", "eng.1": "Premier League", "ger.1": "Bundesliga", "esp.1": "LaLiga", "ksa.1": "Saudi Pro League"}
TAG = {"tur.1": "SuperLig", "ita.1": "SerieA", "eng.1": "PremierLeague", "ger.1": "Bundesliga", "esp.1": "LaLiga", "ksa.1": "SaudiProLeague"}
LTZ = {"tur.1": "Europe/Istanbul", "ita.1": "Europe/Rome", "eng.1": "Europe/London", "ger.1": "Europe/Berlin", "esp.1": "Europe/Madrid", "ksa.1": "Asia/Riyadh"}
NOW = lambda: dt.datetime.now(dt.timezone.utc)


def log(*a): print(NOW().strftime("%H:%M:%S"), *a, flush=True)


def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True)


def events(lg, days):
    out = {}
    for d in days:
        try:
            for e in sp.http_json(sp.ESPN_SB.format(lg=lg, d=d.strftime("%Y%m%d")), tries=3).get("events", []):
                out[e["id"]] = e
        except Exception as ex:
            log("scoreboard failed", d, ex)
    return sorted(out.values(), key=lambda e: e["date"])


def has(e, team):
    t = team.lower()
    return any(t in (c["team"].get("displayName", "") + " " + c["team"].get("shortDisplayName", "")).lower()
               for c in e["competitions"][0]["competitors"])


def find(lg, team, test):
    now = NOW()
    if test:
        evs = [e for e in events(lg, [now - dt.timedelta(days=k) for k in range(0, 15)]) if has(e, team)
               and e["competitions"][0]["status"]["type"].get("completed")]
        return evs[-1] if evs else None
    evs = [e for e in events(lg, [now - dt.timedelta(days=1), now, now + dt.timedelta(days=1)]) if has(e, team)]
    evs = [e for e in evs if abs((dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")) - now).total_seconds()) < 20 * 3600]
    return evs[0] if evs else None


def refresh(lg, ev):
    d = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
    for e in events(lg, [d]):
        if e["id"] == ev["id"]:
            return e
    return ev


def minute(det):
    v = (det.get("clock") or {}).get("displayValue", "") or ""
    return v.replace("'", "").strip()


def scorers(comp, tid):
    """['Oh Hyeon-gyu 74\', 78\'', ...] for the team `tid`, in order of the first goal."""
    order, by = [], {}
    for det in comp.get("details", []) or []:
        if not det.get("scoringPlay") or str(det.get("team", {}).get("id", "")) != tid:
            continue
        ath = (det.get("athletesInvolved") or [{}])[0]
        nm = ath.get("displayName") or ath.get("shortName") or "Goal"
        tag = " (OG)" if det.get("ownGoal") else (" (P)" if det.get("penaltyKick") else "")
        k = nm + tag
        if k not in by:
            by[k] = []; order.append(k)
        mn = minute(det)
        by[k].append(f"{mn}'" if mn else "")
    out = []
    for k in order:
        nm, tag = (k[:-5], k[-5:]) if k.endswith(" (OG)") else ((k[:-4], k[-4:]) if k.endswith(" (P)") else (k, ""))
        mins = ", ".join(x for x in by[k] if x)
        out.append(f"{nm} {mins}{tag}".strip())
    return out


def match_info(lg, ev):
    comp = ev["competitions"][0]
    h = next(c for c in comp["competitors"] if c["homeAway"] == "home")
    a = next(c for c in comp["competitors"] if c["homeAway"] == "away")
    def logo(c):
        t = c["team"]; return t.get("logo") or ((t.get("logos") or [{}])[0].get("href"))
    return dict(ev=ev["id"], home=h["team"]["shortDisplayName"], away=a["team"]["shortDisplayName"],
                hid=str(h["team"]["id"]), aid=str(a["team"]["id"]), hs=int(h["score"]), as_=int(a["score"]),
                hlogo=logo(h), alogo=logo(a), hcol=RC.hexcol(h["team"].get("color"), (200, 30, 40)),
                acol=RC.hexcol(a["team"].get("color"), (30, 80, 200)), hgoals=scorers(comp, str(h["team"]["id"])),
                agoals=scorers(comp, str(a["team"]["id"])))


def table(lg):
    js = sp.http_json(sp.ESPN.format(lg=lg))
    rows = sp.parse_standings(js)[0]["rows"]
    for r in rows:
        r["team"] = RC.nice(lg, r["team"])
    return rows


def mp_of(rows, tid):
    return next((r["mp"] for r in rows if r.get("tid") == tid), None)


def ordn(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def other_results(lg, ev, m):
    """Other games of the same league day that are already finished (for one caption line)."""
    d = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
    out = []
    for e in events(lg, [d]):
        if e["id"] == ev["id"] or not e["competitions"][0]["status"]["type"].get("completed"):
            continue
        if abs((dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")) - d).total_seconds()) > 14 * 3600:
            continue
        x = match_info(lg, e)
        out.append(f"{RC.nice(lg, x['home'])} {x['hs']}-{x['as_']} {RC.nice(lg, x['away'])}")
    return out


def facts(lg, m, rows, team):
    """Plain facts every caption is built from."""
    home, away = RC.nice(lg, m["home"]), RC.nice(lg, m["away"])
    me_home = team.lower() in (m["home"] + " " + home).lower()
    me, opp = (home, away) if me_home else (away, home)
    mg, og = (m["hs"], m["as_"]) if me_home else (m["as_"], m["hs"])
    mid = m["hid"] if me_home else m["aid"]; oid = m["aid"] if me_home else m["hid"]
    r = next((x for x in rows if x.get("tid") == mid), None)
    ro = next((x for x in rows if x.get("tid") == oid), None)
    goals = m["hgoals"] if me_home else m["agoals"]
    return dict(me=me, opp=opp, mg=mg, og=og, home_side=me_home, r=r, ro=ro, goals=goals, leader=rows[0], second=rows[1],
                score=f"{home} {m['hs']}-{m['as_']} {away}")


def gname(g):
    """'Oh Hyeon-gyu 74', 78'' -> ('Oh Hyeon-gyu', 2)"""
    n = g.count("'")
    parts = g.replace(" (OG)", "").replace(" (P)", "").split(" ")
    name = " ".join(x for x in parts if not x.rstrip(",").endswith("'"))
    return name, n


def star_line(f, other_goals):
    lines = []
    multi = [(gname(g)) for g in f["goals"] if gname(g)[1] >= 2 and "(OG)" not in g]
    for name, n in multi:
        lines.append(f"{name} scored {'twice' if n == 2 else 'a hat-trick' if n == 3 else str(n)} for {f['me']}.")
    if not multi and f["goals"]:
        lines.append(f"Goals for {f['me']}: {', '.join(f['goals'])}.")
    if other_goals:
        lines.append(f"For {f['opp']}: {', '.join(other_goals)}.")
    return " ".join(lines)


def table_line(f):
    r, L, S = f["r"], f["leader"], f["second"]
    if not r:
        return ""
    if r["pos"] == 1:
        gap = r["pts"] - S["pts"]
        return f"{f['me']} are top of the table on {r['pts']} points, {gap} clear of {S['team'] if 'team' in S else ''}." if gap > 0 \
            else f"{f['me']} are top on {r['pts']} points, level with {S['team']}."
    return f"{f['me']} are {ordn(r['pos'])} on {r['pts']} points, {L['pts'] - r['pts']} behind leaders {L['team']}."


def caption_is(lg, m, f, others):
    me, opp, mg, og = f["me"], f["opp"], f["mg"], f["og"]
    venue = "at home" if f["home_side"] else "away"
    if mg > og:
        head = f"✅ {me} beat {opp} {mg}-{og} {venue}!"
    elif mg == og:
        head = f"🤝 {me} held to a {mg}-{og} draw {venue} by {opp}."
    else:
        head = f"❌ {me} lose {og}-{mg} {venue} to {opp}."
    opp_goals = (m["agoals"] if f["home_side"] else m["hgoals"])
    lines = [f"⚽ FULL-TIME | {f['score']}", "", head]
    st = star_line(f, opp_goals)
    if st:
        lines.append(st)
    if others:
        lines += ["", "Also in the " + NICE[lg] + " tonight: " + "; ".join(others) + "."]
    tl = table_line(f)
    if tl:
        lines += ["", "📊 " + tl]
    if f["ro"]:
        lines.append(f"{opp} sit {ordn(f['ro']['pos'])} on {f['ro']['pts']} points.")
    lines += ["", random.choice(["Rate their performance out of 10 👇", "Who was the man of the match? 👇",
                                 "Can they keep this going? Tell us below 👇"]),
              f"#{TAG[lg]} #{me.replace(' ', '').replace('ç', 'c').replace('ı', 'i').replace('ş', 's')} #InfiniteSport"]
    return "\n".join(lines)


def caption_sp(lg, m, f, others):
    me, opp, mg, og = f["me"], f["opp"], f["mg"], f["og"]
    verdict = "WIN" if mg > og else ("DRAW" if mg == og else "DEFEAT")
    lines = [f"🏁 {f['score']} | {NICE[lg]}", "", f"{verdict} for {me} against {opp}."]
    parts = [f"{RC.nice(lg, m[side])} – " + ", ".join(m[side[0] + "goals"]) for side in ("home", "away") if m[side[0] + "goals"]]
    if parts:
        lines.append("Scorers: " + "; ".join(parts) + ".")
    r = f["r"]
    if r:
        if r["pos"] == 1:
            lines += ["", f"🏆 Table now: {me} top of the {NICE[lg]} on {r['pts']} pts."]
        else:
            lines += ["", f"🏆 Table now: {me} {ordn(r['pos'])} ({r['pts']} pts) · leaders {f['leader']['team']} ({f['leader']['pts']} pts)."]
    if others:
        lines.append("Other result: " + "; ".join(others) + ".")
    lines += ["", random.choice(["Your score prediction was? 👇", "Good result or bad result? 👇", "Who impressed you most? 👇"]),
              f"#SportsPremier #{TAG[lg]} #Football"]
    return "\n".join(lines)


def state_load():
    git("fetch", "-q", "origin", "main")
    try:
        return json.loads(git("show", "origin/main:" + STATE).stdout or "{}")
    except ValueError:
        return {}


def push_files(files, msg):
    """Commit the given {path: dict} files on top of GitHub's latest main (merging lists) and push."""
    git("config", "user.name", "poster-bot"); git("config", "user.email", "poster-bot@users.noreply.github.com")
    for i in range(6):
        git("fetch", "-q", "origin", "main")
        for path, add in files.items():
            try:
                cur = json.loads(git("show", "origin/main:" + path).stdout or "{}")
            except ValueError:
                cur = {}
            for k, v in add.items():
                cur[k] = sorted(set(cur.get(k, []) + v))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            json.dump(cur, open(path, "w"), indent=1, sort_keys=True)
        git("reset", "-q", "--mixed", "origin/main")
        git("add", *files)
        git("commit", "-qm", msg)
        if git("push", "-q", "origin", "HEAD:main").returncode == 0:
            log("saved to GitHub:", msg); return True
        time.sleep(4 + 2 * i)
    log("WARNING: could not save", msg); return False


def sp_token():
    page, token = os.environ.get("FB_PAGE_ID_SP"), os.environ.get("FB_PAGE_TOKEN_SP")
    if page and token:
        try:
            import urllib.request
            r = json.load(urllib.request.urlopen(f"{sp.GRAPH}/{page}?fields=access_token&access_token={token}", timeout=30))
            token = r.get("access_token") or token
        except Exception as e:
            log("Sports Premier key swap skipped:", str(e)[:80])
    return page, token


def check_keys():
    """Test only: confirm both Facebook keys still open their pages (reads the page name, posts nothing)."""
    import urllib.request
    for p, (page, token) in (("is", (os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN"))), ("sp", sp_token())):
        if not (page and token):
            log(f"[{p}] KEY CHECK: no key set"); continue
        try:
            r = json.load(urllib.request.urlopen(f"{sp.GRAPH}/{page}?fields=name&access_token={token}", timeout=30))
            log(f"[{p}] KEY CHECK OK: {r.get('name')}")
        except Exception as e:
            detail = e.read().decode("utf-8", "replace")[:200] if hasattr(e, "read") else ""
            log(f"[{p}] KEY CHECK FAILED: {e} {detail}")


LG_FOR_PREVIEW = ["x"]


def already_up(page, token, cap):
    """True if the page already shows a post that starts like this caption (posted in the last 30 minutes)."""
    import urllib.request
    try:
        r = json.load(urllib.request.urlopen(f"{sp.GRAPH}/{page}/posts?fields=message,created_time&limit=5&access_token={token}", timeout=30))
        first = cap.split("\n")[0].strip()
        for p in r.get("data", []):
            t = dt.datetime.strptime(p["created_time"], "%Y-%m-%dT%H:%M:%S%z")
            if (p.get("message") or "").startswith(first) and NOW() - t < dt.timedelta(minutes=30):
                return p["id"]
    except Exception as e:
        log("could not read the page's recent posts:", str(e)[:120])
    return None


def post_with_retry(p, page, token, img, cap):
    """Post; on failure check the page and try again (3 tries), so a post goes up once and only once."""
    last = None
    for attempt in range(1, 4):
        try:
            return sp.fb_post_photo(page, token, sp.to_png(img), cap)
        except Exception as e:
            detail = e.read().decode("utf-8", "replace")[:300] if hasattr(e, "read") else ""
            last = f"{e} {detail}"
            log(f"[{p}] ERROR posting (try {attempt}): {last}")
            time.sleep(30)
            hit = already_up(page, token, cap)
            if hit:
                log(f"[{p}] the post is on the page after all: {hit}")
                return {"id": hit}
    log(f"::error::[{p}] POST FAILED after 3 tries: {last}")
    return None


def confirm(p, pid, token):
    import urllib.request
    try:
        r = json.load(urllib.request.urlopen(f"{sp.GRAPH}/{pid}?fields=permalink_url,is_published,created_time&access_token={token}", timeout=30))
        log(f"[{p}] CONFIRMED on the page: published={r.get('is_published')} {r.get('created_time')}")
    except Exception as e:
        log(f"[{p}] could not confirm the post: {str(e)[:160]}")


def preview():
    """Test only: put the pictures and captions on the preview-result branch."""
    import shutil, tempfile
    tmp = tempfile.mkdtemp()
    for fn in os.listdir("out"):
        if "_result." in fn:
            shutil.copy(os.path.join("out", fn), tmp)
    git("config", "user.name", "poster-bot"); git("config", "user.email", "poster-bot@users.noreply.github.com")
    git("stash", "-u", "-q")
    br = "preview-result-" + LG_FOR_PREVIEW[0]
    git("checkout", "-q", "--orphan", br); git("rm", "-rfq", ".")
    for fn in os.listdir(tmp):
        shutil.copy(os.path.join(tmp, fn), fn)
    git("add", "-A"); git("commit", "-qm", "result post preview")
    log("preview pushed" if git("push", "-qf", "origin", br).returncode == 0 else "preview push failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lg", required=True); ap.add_argument("--team", required=True)
    ap.add_argument("--after", type=int, default=17); ap.add_argument("--sp-gap", type=int, default=6)
    ap.add_argument("--max-wait", type=int, default=175, help="minutes to wait for full time")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--block-day", action="store_true"); ap.add_argument("--pages", default="is,sp")
    a = ap.parse_args()
    dry = a.dry_run or a.test
    lg = a.lg
    LG_FOR_PREVIEW[0] = lg
    ev = find(lg, a.team, a.test)
    if not ev:
        sys.exit(f"no {a.team} match found on ESPN for {lg}")
    log("match:", ev["name"], ev["date"], ev["id"])
    done = state_load().get(ev["id"], [])
    pages = [p for p in a.pages.split(",") if p and (dry or p not in done)]
    if not pages:
        log("already posted on every page - nothing to do"); return
    comp = ev["competitions"][0]
    tids = [str(c["team"]["id"]) for c in comp["competitors"]]
    pre = {}
    if not a.test and not comp["status"]["type"].get("completed"):  # ESPN's table only counts a match after full time
        rows0 = table(lg); pre = {t: mp_of(rows0, t) for t in tids}
        log("games played before kick-off:", pre)
    # 1) wait for full time
    start = NOW(); ft_seen = None
    while True:
        ev = refresh(lg, ev); st = ev["competitions"][0]["status"]
        if st["type"].get("completed"):
            ft_seen = NOW(); break
        if (NOW() - start).total_seconds() > a.max_wait * 60:
            sys.exit("match not finished in time - nothing posted")
        log("status:", st["type"].get("shortDetail") or st["type"].get("state"), ev["competitions"][0]["competitors"][0]["score"], "-",
            ev["competitions"][0]["competitors"][1]["score"])
        time.sleep(60)
    log("FULL TIME seen")
    if a.block_day and not dry:  # mark the day now, well before the night timer's next look, so no second plain table goes up
        day = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo(LTZ[lg])).date().isoformat()
        push_files({"state/posted.json": {lg: [day]}}, f"result post: {lg} {day} (no second plain table)")
    if not a.test:
        target = ft_seen + dt.timedelta(minutes=a.after)
        # 2) table must count tonight's match for both clubs, and two downloads 20 s apart must agree
        for i in range(40):
            r1 = table(lg); time.sleep(20); r2 = table(lg)
            same = [(r["tid"], r["mp"], r["pts"]) for r in r1] == [(r["tid"], r["mp"], r["pts"]) for r in r2]
            counted = all(pre.get(t) is None or (mp_of(r2, t) or 0) > pre[t] for t in tids)
            if same and counted and NOW() >= target - dt.timedelta(minutes=2):
                rows = r2; break
            log(f"table not ready yet (stable={same}, counts tonight={counted}); posting at {target:%H:%M} UTC")
            time.sleep(max(20, min(60, (target - NOW()).total_seconds() - 100)))
        else:
            sys.exit("table never updated - nothing posted")
        wait = (target - NOW()).total_seconds()
        if wait > 0:
            log(f"waiting {int(wait)} s for full time + {a.after} min"); time.sleep(wait)
        rows = table(lg)
        ev = refresh(lg, ev)
    else:
        rows = table(lg)
    m = match_info(lg, ev)
    mw = max(r["mp"] for r in rows)
    f = facts(lg, m, rows, a.team)
    others = other_results(lg, ev, m)
    os.makedirs("out", exist_ok=True)
    built = {}
    for p in pages:
        img = RC.render_card(p, lg, m, rows, sp.fetch_logo, mw)
        cap = caption_is(lg, m, f, others) if p == "is" else caption_sp(lg, m, f, others)
        img.save(f"out/{lg}_{p}_result.png"); open(f"out/{lg}_{p}_result.txt", "w").write(cap)
        built[p] = (img, cap)
        log(f"[{p}] built:\n{cap}\n")
    if a.test:
        check_keys(); preview()
    if dry:
        return
    # 3) mark the day so the night timer doesn't post the same games again as a plain table
    if a.block_day:
        day = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo(LTZ[lg])).date().isoformat()
        key = f"mw{mw}-{sum(r['mp'] for r in rows)}"
        push_files({"state/posted_sp.json": {lg: [key, f"mw{mw}"]}},
                   f"result post: {lg} {day} (no second plain table)")
    # 4) post
    failed = []
    for p in pages:
        if p in state_load().get(ev["id"], []):
            log(f"[{p}] already posted - skipped"); continue
        if p == "sp":
            log(f"waiting {a.sp_gap} min before Sports Premier"); time.sleep(a.sp_gap * 60)
            page, token = sp_token()
        else:
            page, token = os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")
        if not (page and token):
            log(f"[{p}] no Facebook key - skipped"); continue
        img, cap = built[p]
        res = post_with_retry(p, page, token, img, cap)
        if not res:
            failed.append(p); continue
        pid = res.get("post_id") or res.get("id"); log(f"[{p}] posted {pid}")
        confirm(p, pid, token)
        push_files({STATE: {ev["id"]: [p]}}, f"result posted: {lg} {ev['id']} {p}")
        try:
            sp.fb_like(pid, token); log(f"[{p}] liked")
        except Exception as e:
            log(f"[{p}] like failed: {e}")
        try:  # one English comment only (no Turkish comments)
            groups = [dict(rows=rows)]
            en = [t for l, t in sp.make_comments(lg, groups) if l == "en"]
            if en:
                time.sleep(3); sp.fb_comment_text(pid, token, en[0]); log(f"[{p}] comment posted")
        except Exception as e:
            log(f"[{p}] comment failed: {e}")
    if failed:
        sys.exit("NOT POSTED on: " + ", ".join(failed))


if __name__ == "__main__":
    main()
