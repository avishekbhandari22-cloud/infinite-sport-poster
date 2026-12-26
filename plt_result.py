"""One match's full-time score + scorers + top-10 table on "Premier League Table - England" (Amisha, 26 Dec 2026): black and yellow.
python plt_result.py --team Liverpool [--after 17] [--test]     --test: latest finished match, pictures only"""
import argparse, datetime as dt, sys, time
import standings_post as sp, result_post as L, result_card as RC, plt


def wait_final(L, lg, team, after, max_wait, test):
    """Wait for full time, then until `after` min later with a table that already counts the match. -> (event, rows)"""
    ev = L.find(lg, team, test)
    if not ev: sys.exit(f"no {team} match found on ESPN for {lg}")
    L.log("match:", ev["name"], ev["date"], ev["id"])
    if test: return ev, L.table(lg)
    tids = [str(c["team"]["id"]) for c in ev["competitions"][0]["competitors"]]; pre = {}; start = L.NOW()
    if not ev["competitions"][0]["status"]["type"].get("completed"):
        r0 = L.table(lg); pre = {t: L.mp_of(r0, t) for t in tids}; L.log("games played before:", pre)
    while not ev["competitions"][0]["status"]["type"].get("completed"):
        if (L.NOW() - start).total_seconds() > max_wait * 60: sys.exit("match not finished in time - nothing posted")
        L.log("status:", ev["competitions"][0]["status"]["type"].get("shortDetail")); time.sleep(60); ev = L.refresh(lg, ev)
    seen = L.NOW(); goal = seen + dt.timedelta(minutes=after if pre else 0); L.log("FULL TIME seen")
    for i in range(60):
        r1 = L.table(lg); time.sleep(20); r2 = L.table(lg); k = lambda rs: [(r["tid"], r["mp"], r["pts"]) for r in rs]
        ok = k(r1) == k(r2) and all(pre.get(t) is None or (L.mp_of(r2, t) or 0) > pre[t] for t in tids)
        if ok and L.NOW() >= goal: return L.refresh(lg, ev), r2
        L.log(f"waiting (table counts the match: {ok}), posting at {goal:%H:%M} UTC"); time.sleep(20 if L.NOW() >= goal else max(5, min(60, (goal - L.NOW()).total_seconds() - 20)))
    sys.exit("table never updated - nothing posted")


RC.MARK = False
RC.range = lambda *a: range(0) if a == (900,) else range(*a)   # no crowd speckle behind the score (Amisha)
RC.PAL[("is", "eng.1")] = dict(top=(4, 4, 6), bot=(30, 30, 34), glow=(120, 124, 140), acc=(255, 236, 0), acc2=(255, 236, 0), panel=(8, 8, 10),
                               row=(24, 24, 28), row2=(16, 16, 19), lead=(20, 120, 30), pts=(255, 236, 0), line=(150, 150, 156), head=(44, 44, 50))


def caption(m, rows, others):
    n = lambda t: RC.nice("eng.1", t); h, a = n(m["home"]), n(m["away"]); by = {r["tid"]: r for r in rows}; hr, ar = by.get(m["hid"]), by.get(m["aid"])
    if m["hs"] == m["as_"]: top = f"🤝 {h} {m['hs']}-{m['as_']} {a}: the points are shared"
    else:
        w, l = (h, a) if m["hs"] > m["as_"] else (a, h); top = f"🔥 {w} beat {l} {max(m['hs'], m['as_'])}-{min(m['hs'], m['as_'])} in the Premier League"
    out = [top, ""] + [f"⚽ {t}: {', '.join(g)}" for t, g in ((h, m["hgoals"]), (a, m["agoals"])) if g]
    if hr and ar: out += ["", f"📊 {h} are {plt.nth(hr['pos'])} with {hr['pts']} points, {a} are {plt.nth(ar['pos'])} with {ar['pts']}."]
    g = rows[0]["pts"] - rows[1]["pts"]
    out.append(f"{rows[0]['team']} lead the table by {g} point{'s' if g != 1 else ''}." if g else f"{rows[0]['team']} and {rows[1]['team']} are level at the top.")
    if others: out += ["", "Earlier today:"] + [f"• {x}" for x in others]
    return "\n".join(out + ["", "What did you make of that result? 👇", "", plt.TAG["eng.1"]])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--team", required=True); ap.add_argument("--after", type=int, default=17)
    ap.add_argument("--max-wait", type=int, default=240); ap.add_argument("--test", action="store_true"); a = ap.parse_args(); lg = "eng.1"
    ev, rows = wait_final(L, lg, a.team, a.after, a.max_wait, a.test); m = L.match_info(lg, ev)
    im = RC.render_card("is", lg, m, rows, sp.fetch_logo, max(r["mp"] for r in rows)).convert("RGBA"); d = RC.D(im)
    f = RC.BC("ExtraBold", 30); d.text((1052, 34), "KINGS", f, plt.YEL, "rm"); d.text((1052 - d.tl("KINGS", f) - 5, 34), "TABLE", f, RC.WHITE, "rm")
    cap = caption(m, rows, L.other_results(lg, ev, m)); k = f"result {lg} {ev['id']}"
    if a.test: print("page key present:", bool(plt.key()))
    else:
        L.git("fetch", "-q", "origin", "main"); L.git("checkout", "-q", "origin/main", "--", plt.STATE)
        if k in plt.state(): print("already posted - nothing to do"); return
    for i in range(3):
        if plt.publish(k, im.convert("RGB"), cap, a.test): return
        time.sleep(40)
    sys.exit("NOT POSTED on Premier League Table - England")


if __name__ == "__main__":
    main()
