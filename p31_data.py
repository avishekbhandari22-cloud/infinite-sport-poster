"""Liga Portugal table after Estoril v Alverca (30 Dec 2026), early morning 31 Dec Nepal time (Amisha, 30 Dec 2026). Helpers from m30_data."""
import datetime as dt, os, sys, time
import m30_data as M, acl_por_data as X
N, log, side = M.N, M.log, M.side
N.C.clear(); N.C["por"] = dict(lg="por.1", mark="Liga Portugal", since="2026-12-30T20:00:00", clubs=18)
M.DAY = "20261230"; STOP = dt.datetime(2026, 12, 31, 3, 0, tzinfo=dt.timezone.utc)
PLAYED = {"Estoril": 15, "Alverca": 16}      # games each club has once tonight counts


def ready(test):
    last = None
    while True:
        try:
            r, ev = M.rows_of("por"), M.games("por"); mp = {x["team"]: x["mp"] for x in r}
            ev = [e for e in ev if any("Alverca" in side(e, w)["team"].get("displayName", "") for w in ("home", "away"))]
            over = len(ev) == 1 and bool(ev[0]["competitions"][0]["status"]["type"].get("completed")); counted = all(any(c in t and v >= n for t, v in mp.items()) for c, n in PLAYED.items())
            log("por", f"game over: {over}, table counts it: {counted}")
            if test: print(mp); return r, ev
            snap = [(x["tid"], x["mp"], x["gd"], x["pts"]) for x in r]
            if over and counted and sum(x["gd"] for x in r) == 0:
                if snap == last: return r, ev
                last = snap
            else: last = None
        except Exception as e:
            if test: raise
            log("por", "data problem:", type(e).__name__, str(e)[:150])
        if M.NOW() > STOP: sys.exit("game or table not confirmed in time - NOT POSTED")
        time.sleep(60)


def match(r, e):
    by = {x["tid"]: x for x in r}; c = e["competitions"][0]; h, a = side(e, "home"), side(e, "away"); H, A = str(h["team"]["id"]), str(a["team"]["id"])
    def goals(tid):
        o = {}
        for d in c.get("details") or []:
            if not d.get("scoringPlay") or d.get("shootout") or str((d.get("team") or {}).get("id")) != tid: continue
            n = ((d.get("athletesInvolved") or [{}])[0]).get("displayName") or "Goal"; t = ((d.get("clock") or {}).get("displayValue") or "").replace("'", "").strip()
            o.setdefault(n, []).append((t + "'" if t else "") + (" (OG)" if d.get("ownGoal") else " (P)" if d.get("penaltyKick") else ""))
        return [f"{n} {', '.join(t)}".strip() for n, t in o.items()]
    return dict(home=by[H]["team"], away=by[A]["team"], hid=H, aid=A, hs=int(h.get("score") or 0), as_=int(a.get("score") or 0), hlogo=by[H]["logo"], alogo=by[A]["logo"], hgoals=goals(H), agoals=goals(A))


def run(pages, build, test):
    os.makedirs("out", exist_ok=True); bad = []
    if test:
        for p, v in pages.items(): print(f"[{p}] already up tonight:", N.up("por", *v) or "no")
    r, ev = ready(test); m = match(r, ev[0]); ps = {x["tid"]: x for x in r}
    where = [f"{ps[t]['team']} are {ORD(ps[t]['pos'])} on {ps[t]['pts']} points" for t in sorted((m["hid"], m["aid"]), key=lambda t: ps[t]["pos"])]
    for p, v in pages.items():
        try:
            img, cap, pics, txt = build(p, r, m, " and ".join(where) + "."); img.save(f"out/p31_{p}.png")
            for i, (q, t) in enumerate(pics): q.save(f"out/p31_{p}_c{i}.png")
            print(f"=== [{p}]\n{cap}\n-- {[t for _, t in pics] + txt}\n")
            if not test and not X.publish(p, "por", *v, img, cap, pics, txt): bad.append(p)
        except Exception as e:
            if test: raise
            log(f"[{p}] {type(e).__name__}: {e}"); bad.append(p)
    if bad: sys.exit(f"NOT POSTED: {bad}")


def ORD(n): return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
