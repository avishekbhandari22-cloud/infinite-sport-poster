"""Shared data for the Liga Portugal update + Eredivisie table posts (Amisha, 29 Dec 2026). Uses the posting helpers of acl_por_data."""
import json, time, urllib.parse, urllib.request
import standings_post as sp, acl_por_data as X

X.NAME.update({"147": "NEC Nijmegen", "143": "Fortuna Sittard", "151": "Sparta Rotterdam", "3736": "SC Cambuur", "146": "SC Heerenveen", "145": "FC Groningen"})
# need: games played the table must already show; others: the other results of the same day / round
C = {"por": dict(lg="por.1", day="20261228", ev="401885352", need={"437": 16, "3472": 16, "2994": 16, "552": 15, "3699": 16, "15784": 16}, days=["20261228"],
                 mark="Liga Portugal", since="2026-12-28T20:00:00", n=3),
     "ned": dict(lg="ned.1", day="20261220", ev="401875505", need={"148": 17, "2565": 17, "139": 17}, days=["20261218", "20261219", "20261220"],
                 mark="Eredivisie", since="2026-12-20T18:00:00", n=9)}


def posts(page, tok):
    q = urllib.parse.urlencode(dict(fields="id,message,created_time", limit=100, access_token=tok)); err = ""
    for i in range(4):
        try:
            with urllib.request.urlopen(f"{sp.GRAPH}/{page}/posts?{q}", timeout=40) as r: return json.load(r)["data"]
        except Exception as e: err = type(e).__name__; time.sleep(10)
    raise RuntimeError(f"could not read the page's posts ({err})")


def up(k, page, tok):
    """Id of this table's post if it is already on the page (never posts twice)."""
    return next((p["id"] for p in posts(page, tok) if p["created_time"][:19] >= C[k]["since"] and C[k]["mark"] in (p.get("message") or "") and "table" in p["message"].lower()), None)
X.up = up


def load(k):
    """rows, main match, other results ("A 1-0 B")"""
    c = C[k]; gs = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=c["lg"])))
    if len(gs) != 1 or len(gs[0]["rows"]) != 18: raise SystemExit(f"{k}: table is not 18 clubs")
    rows = gs[0]["rows"]
    for r in rows: r["team"] = r["full"] = X.NAME.get(r["tid"]) or r["team"].strip()
    by = {r["tid"]: r for r in rows}
    if any(by[t]["mp"] < n for t, n in c["need"].items()): raise SystemExit(f"{k}: table does not count the latest games yet - NOT POSTED")
    m, oth = None, []
    for day in c["days"]:
        for ev in sp.http_json(sp.ESPN_SB.format(lg=c["lg"], d=day))["events"]:
            x = ev["competitions"][0]
            if not x["status"]["type"].get("completed"): raise SystemExit(f"{k}: {ev['name']} is not finished")
            h, a = (next(q for q in x["competitors"] if q["homeAway"] == w) for w in ("home", "away")); H, A = str(h["team"]["id"]), str(a["team"]["id"])
            def goals(tid):
                o = {}
                for d in x.get("details") or []:
                    if not d.get("scoringPlay") or d.get("shootout") or str((d.get("team") or {}).get("id")) != tid: continue
                    n = ((d.get("athletesInvolved") or [{}])[0]).get("displayName") or "Goal"; t = ((d.get("clock") or {}).get("displayValue") or "").replace("'", "").strip()
                    o.setdefault(n, []).append((t + "'" if t else "") + (" (OG)" if d.get("ownGoal") else " (P)" if d.get("penaltyKick") else ""))
                return [f"{n} {', '.join(t)}".strip() for n, t in o.items()]
            if str(ev["id"]) == c["ev"]:
                m = dict(home=by[H]["team"], away=by[A]["team"], hid=H, aid=A, hs=int(h["score"]), as_=int(a["score"]), hlogo=by[H]["logo"], alogo=by[A]["logo"], hgoals=goals(H), agoals=goals(A))
            else: oth.append(dict(t=f"{by[H]['team']} {h['score']}-{a['score']} {by[A]['team']}", d=abs(int(h["score"]) - int(a["score"])), p=min(by[H]["pos"], by[A]["pos"])))
    if not m or len(oth) != c["n"] - 1: raise SystemExit(f"{k}: expected {c['n']} finished games, found {len(oth) + bool(m)}")
    return rows, m, [o["t"] for o in sorted(oth, key=lambda o: o["p"])]


def check(p, page, tok):
    """Test runs: can the page be read, and are these tables on it already?"""
    d = posts(page, tok); print(f"[{p}] page can be read ({len(d)} posts back to {d[-1]['created_time'][:10]})")
    for q in d:
        if any(w in (q.get("message") or "") for w in ("Eredivisie", "Liga Portugal")): print(f"[{p}] earlier:", q["created_time"][:16], q["message"][:70].replace("\n", " / "))
    for k in C: print(f"[{p}] {k} already up:", up(k, page, tok) or "no")
