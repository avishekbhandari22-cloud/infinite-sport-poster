"""Shared data for the one-off AFC Champions League Elite + Liga Portugal table posts (Amisha, 28 Dec 2026, 12 am Nepal)."""
import datetime as dt, json, os, re, sys, time, urllib.parse, urllib.request
import standings_post as sp, cups

NOW = lambda: dt.datetime.now(dt.timezone.utc)
AT = dt.datetime(2026, 12, 27, 18, 15, tzinfo=dt.timezone.utc)      # 12:00 am Nepal, 28 Dec
STOP = dt.datetime(2026, 12, 27, 20, 15, tzinfo=dt.timezone.utc)
B = "https://r2.thesportsdb.com/images/media/team/badge/"
BADGE = {"7525": "kfsec31795880437", "790": "k21gkm1617893374", "21575": "qghkxn1720532526", "7530": "emqz5c1782687922", "7123": "k0d31l1782687509",
         "15107": "url13x1722468959", "7119": "8jif3b1747853225", "133171": "o9z6eq1589558557", "131375": "bwld2x1755751111", "20912": "oyq9801617889653"}
NAME = {"7525": "Esteghlal", "17689": "Johor DT", "12216": "Estoril", "21610": "Estrela Amadora", "21607": "Académico Viseu", "552": "Marítimo",
        "12698": "Famalicão", "5309": "Vitória Guimarães", "2250": "Sporting CP", "7115": "Kashima Antlers", "7476": "Kashiwa Reysol", "7119": "Jeonbuk Motors",
        "133171": "Daejeon Hana", "2052": "Beijing Guoan", "7138": "Buriram United", "17760": "Ratchaburi", "20912": "Al-Quwa Al-Jawiya",
        "8346": "Al Ahli (KSA)", "790": "Shabab Al Ahli"}
C = {"afc": dict(lg="afc.champions", ev="401912622", need={"817": 6, "8365": 6}, mark="AFC Champions League Elite"),
     "por": dict(lg="por.1", ev="401885351", need={"12215": 16, "21610": 16}, mark="Liga Portugal")}
log = lambda *a: print(NOW().strftime("%H:%M:%S"), *a, flush=True)
ordn = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def tables(k):
    """{'main': rows, 'east': rows or None}"""
    gs = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=C[k]["lg"])))
    for g in gs:
        for r in g["rows"]:
            r["team"] = r["full"] = NAME.get(r["tid"]) or r["team"].strip()
            if r["tid"] in BADGE: r["logo"] = B + BADGE[r["tid"]] + ".png"
    if k == "por":
        if len(gs) != 1 or len(gs[0]["rows"]) != 18: raise RuntimeError("Liga Portugal table is not 18 clubs")
        return dict(main=gs[0]["rows"], east=None)
    w, e = (next(g["rows"] for g in gs if n in g["name"]) for n in ("West", "East"))
    if len(w) != 16 or len(e) != 16: raise RuntimeError("AFC table is not 16 + 16 clubs")
    return dict(main=w, east=e)


def game(k, rows):
    """Tonight's match with scorers (one line per player)."""
    ev = next(e for e in sp.http_json(sp.ESPN_SB.format(lg=C[k]["lg"], d="20261227"))["events"] if str(e["id"]) == C[k]["ev"])
    c = ev["competitions"][0]; by = {r["tid"]: r for r in rows}
    h, a = (next(x for x in c["competitors"] if x["homeAway"] == q) for q in ("home", "away"))
    def goals(tid):
        o = {}
        for d in c.get("details") or []:
            if not d.get("scoringPlay") or d.get("shootout") or str((d.get("team") or {}).get("id")) != tid: continue
            n = ((d.get("athletesInvolved") or [{}])[0]).get("displayName") or "Goal"
            t = ((d.get("clock") or {}).get("displayValue") or "").replace("'", "").strip()
            o.setdefault(n, []).append((t + "'" if t else "") + (" (OG)" if d.get("ownGoal") else " (P)" if d.get("penaltyKick") else ""))
        return [f"{n} {', '.join(t)}".strip() for n, t in o.items()]
    H, A = str(h["team"]["id"]), str(a["team"]["id"]); st = c["status"]["type"]
    return dict(done=bool(st.get("completed")), detail=st.get("shortDetail"), home=by[H]["team"], away=by[A]["team"], hid=H, aid=A, hs=int(h.get("score") or 0),
                as_=int(a.get("score") or 0), hlogo=by[H]["logo"], alogo=by[A]["logo"], hgoals=goals(H), agoals=goals(A))


def ready(k, test):
    """Waits for 12 am Nepal, full time, and a table that already counts tonight's match."""
    if not test and NOW() < AT: time.sleep((AT - NOW()).total_seconds())
    while True:
        try:
            t = tables(k); m = game(k, t["main"]); mp = {r["tid"]: r["mp"] for r in t["main"]}; ok = all(mp[i] >= n for i, n in C[k]["need"].items())
            log(k, m["home"], m["hs"], m["as_"], m["away"], m["detail"], "| table counts it:", ok)
            if test or (m["done"] and ok): return t, m
        except Exception as e:
            if test: raise
            log(k, "data problem:", str(e)[:150])
        if NOW() > STOP: sys.exit(f"{k}: result or table not confirmed by {STOP:%H:%M} UTC - NOT POSTED")
        time.sleep(60)


def result(m, goals=True):
    out = [f"⚽ FT: {m['home']} {m['hs']}-{m['as_']} {m['away']}"]
    if goals: out += [f"🎯 {t}: {', '.join(g)}" for t, g in ((m["home"], m["hgoals"]), (m["away"], m["agoals"])) if g]
    return out


def lead(r):
    g = r[0]["pts"] - r[1]["pts"]
    return f"{r[0]['team']} lead by {g} point{'s' if g != 1 else ''}." if g else f"{r[0]['team']} and {r[1]['team']} are level on {r[0]['pts']} points."


def up(k, page, tok):
    """Id of tonight's post when it is already on the page. Raises if the page cannot be read, so nothing is ever posted blind."""
    q = urllib.parse.urlencode(dict(fields="id,message,created_time", limit=25, access_token=tok)); err = ""
    for i in range(4):
        try:
            with urllib.request.urlopen(f"{sp.GRAPH}/{page}/posts?{q}", timeout=30) as r: data = json.load(r)["data"]
            return next((p["id"] for p in data if p["created_time"][:19] >= "2026-12-27T17:30:00" and C[k]["mark"] in (p.get("message") or "") and "table" in p["message"].lower()), None)
        except Exception as e: err = type(e).__name__; time.sleep(10)
    raise RuntimeError(f"could not read the page's posts ({err})")


def publish(p, k, page, tok, img, cap, pics, texts):
    """One post, once. pics: [(picture, text)] comments, the first one pinned; texts: text comments."""
    if up(k, page, tok): log(f"[{p}] {k} already posted - skipped"); return True
    pid = None
    for i in range(3):
        try: r = sp.fb_post_photo(page, tok, sp.to_png(img), cap); pid = r.get("post_id") or r["id"]; break
        except Exception as e:
            log(f"[{p}] {k} ERROR posting: {e} {e.read().decode('utf-8', 'replace')[:300] if hasattr(e, 'read') else ''}"); time.sleep(40); pid = up(k, page, tok)
            if pid: break
    if not pid: return False
    log(f"[{p}] {k} POSTED {pid}")
    def step(name, f):
        for i in range(2):
            try: x = f(); log(f"[{p}] {k} {name} ok"); return x
            except Exception as e: log(f"[{p}] {k} {name} failed: {e}"); time.sleep(8)
    time.sleep(5); step("like", lambda: sp.fb_like(pid, tok))
    ids = [step("picture comment", lambda q=q, t=t: cups.fb_photo_comment(pid, tok, sp.to_png(q), t)) for q, t in pics]
    if ids and ids[0]: step("pin", lambda: cups.fb_pin_comment(ids[0]["id"], tok))
    for t in texts: time.sleep(4); step("text comment", lambda t=t: sp.fb_comment_text(pid, tok, t))
    return True
