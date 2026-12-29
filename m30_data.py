"""Liga Portugal + EFL Championship tables on 30 Dec 2026, early morning Nepal time, once the games are over (Amisha, 29 Dec 2026)."""
import datetime as dt, sys, time
import standings_post as sp, acl_por_data as X, ned_por_data as N

NOW = lambda: dt.datetime.now(dt.timezone.utc)
DAY, SINCE = "20261229", "2026-12-29T19:00:00"
STOP = dt.datetime(2026, 12, 30, 2, 0, tzinfo=dt.timezone.utc)      # 7:45 am Nepal: give up instead of posting an old table
N.C.clear(); N.C.update({"por": dict(lg="por.1", mark="Liga Portugal", since=SINCE, clubs=18, games=2, mp=16), "efl": dict(lg="eng.2", mark="Championship", since=SINCE, clubs=24, games=12, mp=24)})
X.up = N.up                      # looks the page up first, so a second start never posts twice
log = X.log


def games(k):
    return [e for e in sp.http_json(sp.ESPN_SB.format(lg=N.C[k]["lg"], d=DAY)).get("events", []) if (e["competitions"][0]["status"]["type"].get("name") not in ("STATUS_POSTPONED", "STATUS_CANCELED"))]


def rows_of(k):
    gs = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=N.C[k]["lg"])))
    if len(gs) != 1 or len(gs[0]["rows"]) != N.C[k]["clubs"]: raise RuntimeError(f"{k}: table has the wrong number of clubs")
    r = gs[0]["rows"]
    if k == "por":
        for x in r: x["team"] = x["full"] = X.NAME.get(x["tid"]) or x["team"].strip()
    return r


def side(e, w): return next(q for q in e["competitions"][0]["competitors"] if q["homeAway"] == w)


def ready(k, test):
    """Table and games, only when every game of the night is over and the table counts all of them (read twice, a minute apart, with the same result)."""
    last = None
    while True:
        try:
            r, ev = rows_of(k), games(k); mp = {x["tid"]: x["mp"] for x in r}; ids = [str(side(e, w)["team"]["id"]) for e in ev for w in ("home", "away")]
            done = sum(bool(e["competitions"][0]["status"]["type"].get("completed")) for e in ev); counted = bool(ids) and all(mp.get(i, 0) >= N.C[k]["mp"] for i in ids)
            log(k, f"{done} of {len(ev)} games over, table counts them: {counted}")
            if test:
                print({x["team"]: x["mp"] for x in r}); return r, ev
            snap = [(x["tid"], x["mp"], x["gd"], x["pts"]) for x in r]
            if ev and done == len(ev) and counted and sum(x["gd"] for x in r) == 0:
                if snap == last: return r, ev
                last = snap
            else: last = None
        except Exception as e:
            if test: raise
            log(k, "data problem:", type(e).__name__, str(e)[:150])
        if NOW() > STOP: log(k, "games or table not confirmed in time - NOT POSTED"); return None
        time.sleep(60)


def derby(r, ev):
    """Benfica v Sporting as the main match, and the night's other results."""
    by = {x["tid"]: x for x in r}; m, oth = None, []
    for e in ev:
        c = e["competitions"][0]; h, a = side(e, "home"), side(e, "away"); H, A = str(h["team"]["id"]), str(a["team"]["id"]); hs, as_ = int(h.get("score") or 0), int(a.get("score") or 0)
        def goals(tid):
            o = {}
            for d in c.get("details") or []:
                if not d.get("scoringPlay") or d.get("shootout") or str((d.get("team") or {}).get("id")) != tid: continue
                n = ((d.get("athletesInvolved") or [{}])[0]).get("displayName") or "Goal"; t = ((d.get("clock") or {}).get("displayValue") or "").replace("'", "").strip()
                o.setdefault(n, []).append((t + "'" if t else "") + (" (OG)" if d.get("ownGoal") else " (P)" if d.get("penaltyKick") else ""))
            return [f"{n} {', '.join(t)}".strip() for n, t in o.items()]
        if "Benfica" in by[H]["team"] and "Sporting" in by[A]["team"]:
            m = dict(home=by[H]["team"], away=by[A]["team"], hid=H, aid=A, hs=hs, as_=as_, hlogo=by[H]["logo"], alogo=by[A]["logo"], hgoals=goals(H), agoals=goals(A))
        else: oth.append(f"{by[H]['team']} {hs}-{as_} {by[A]['team']}")
    if not m: raise RuntimeError("Benfica v Sporting not found")
    return m, oth


def run(pages, build, test):
    """pages: {page: (id, key)}. build(page, league, rows, events) -> picture, caption, picture comments, text comments."""
    import os
    os.makedirs("out", exist_ok=True); bad = []
    if test:
        for p, v in pages.items():
            for k in N.C: print(f"[{p}] {k} already up tonight:", N.up(k, *v) or "no")
    for k in ("efl", "por"):             # the Championship games end first
        got = ready(k, test)
        if not got: bad.append(k); continue
        for p, v in pages.items():
            try:
                img, cap, pics, txt = build(p, k, *got); img.save(f"out/m30_{p}_{k}.png")
                for i, (q, t) in enumerate(pics): q.save(f"out/m30_{p}_{k}_c{i}.png")
                open(f"out/m30_{p}_{k}.txt", "w").write(cap + "\n--- comments ---\n" + "\n".join([t for _, t in pics] + txt)); print(f"=== [{p}] {k}\n{cap}\n-- {txt}\n")
                if not test and not X.publish(p, k, *v, img, cap, pics, txt): bad.append((p, k))
            except Exception as e:
                if test: raise
                log(f"[{p}] {k}: {type(e).__name__}: {e}"); bad.append((p, k))
    if bad: sys.exit(f"NOT POSTED: {bad}")
