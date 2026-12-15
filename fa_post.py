"""Futbol Arena (facebook.com/futbolarena.tables) - league tables with the day's top match on top (Dec 2026).
Same schedule and data as Infinite Sport: post.yml starts fa.yml after Infinite Sport posts a league, the night timer
starts it for the UEFA tables. Main picture = top match + places 1-10; places 11-end go in a pinned comment picture.
Then the Page likes its own post and adds its comments, like Infinite Sport.
Needs FB_PAGE_ID_FA and FB_PAGE_TOKEN_FA; without them it only builds the pictures.
Never posts the same league + table twice (state/posted_fa.json)."""
import argparse, datetime as dt, json, os, random, sys, time
import standings_post as sp
import fa_poster as FA
import cups

STATE = "state/posted_fa.json"
TAG = {"eng.1": "PremierLeague", "esp.1": "LaLiga", "ita.1": "SerieA", "ger.1": "Bundesliga", "fra.1": "Ligue1",
       "ksa.1": "SaudiProLeague", "tur.1": "SuperLig", "uefa.champions": "ChampionsLeague", "uefa.europa": "EuropaLeague",
       "uefa.europa.conf": "ConferenceLeague"}
NICE = {"eng.1": "Premier League", "esp.1": "LaLiga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1",
        "ksa.1": "Saudi Pro League", "tur.1": "Süper Lig", "uefa.champions": "Champions League",
        "uefa.europa": "Europa League", "uefa.europa.conf": "Conference League"}
TOP_UEFA = ["real madrid", "barcelona", "bayern", "paris", "psg", "arsenal", "man city", "manchester city", "liverpool",
            "inter", "chelsea", "dortmund", "atlético", "atletico", "juventus", "napoli", "milan"]
CLOSE = ["Who's winning the league? Tell us 👇", "Is your club where it should be? 👇", "Best team so far this season? 👇",
         "Rate your team's season out of 10 👇"]


def is_top(lg, name):
    n = (name or "").lower()
    return sp._is_top(lg, name) if lg in sp.TOP_CLUBS else any(k in n for k in TOP_UEFA)


def pick_match(lg, rows, now):
    """The day's top match: a top club's game first, then the most interesting one (like Infinite Sport's caption)."""
    try:
        res = sp.completed_results(lg, now, hours=30)
    except Exception as e:
        print(f"[{lg}] no results: {e}", file=sys.stderr); return None, []
    if not res: return None, []
    pos = {r["tid"]: r["pos"] for r in rows}; logo = {r["tid"]: r["logo"] for r in rows}
    res.sort(key=lambda m: (not (is_top(lg, m["home"]) or is_top(lg, m["away"])), -sp._interest(pos, m)))
    for m in res: m["hlogo"], m["alogo"] = logo.get(m["hid"]), logo.get(m["aid"])
    return res[0], res


def caption(lg, rows, mw, cup, ms):
    pos = {r["tid"]: r["pos"] for r in rows}
    out = []
    if ms:
        out.append("⚽ FT: " + sp._result_line(pos, ms[0]))
        if len(ms) > 1:
            out.append("")
            out.append("Other results:")
            out += [f"• {m['home']} {m['hs']}-{m['as_']} {m['away']}" for m in ms[1:5]]
        out.append("")
    head = f"🏆 {NICE[lg]} {'league phase' if cup else 'table'} · {'Matchday' if cup else 'Matchweek'} {mw}"
    top3 = "\n".join(f"{m} {r['team']} – {r['pts']} pts" for m, r in zip(("🥇", "🥈", "🥉"), rows[:3]))
    g = rows[0]["pts"] - rows[1]["pts"]
    lead = f"{rows[0]['team']} lead by {g} point{'s' if g != 1 else ''}." if g > 0 else f"{rows[0]['team']} and {rows[1]['team']} are level on {rows[0]['pts']} points."
    out += [head, "", top3, "", lead, "📋 Full table in the comments.", "", random.choice(CLOSE), "",
            f"#FutbolArena #{TAG[lg]} #Football #Soccer"]
    return "\n".join(out)


def engage(lg, pid, groups, token):
    """Like Infinite Sport: the Page likes its own post, then adds its comments (English, then the local language)."""
    try:
        sp.fb_like(pid, token); print(f"[{lg}] liked")
    except Exception as e:
        print(f"[{lg}] like failed: {e}", file=sys.stderr)
    try:
        comments = sp.make_comments(lg, groups)
    except Exception as e:
        print(f"[{lg}] no table comments: {e}", file=sys.stderr)
        comments = [("en", random.choice(sp.HELLO.get(lg, ["What a matchweek ⚽🔥 Who's your pick at the top?"])))]
    for lang, text in comments:
        time.sleep(3)
        try:
            sp.fb_comment_text(pid, token, text); print(f"[{lg}] comment [{lang}] posted")
        except Exception as e:
            print(f"[{lg}] comment [{lang}] failed: {e}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="league codes, e.g. eng.1,esp.1")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--gap", type=int, default=45)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    page, token = os.environ.get("FB_PAGE_ID_FA"), os.environ.get("FB_PAGE_TOKEN_FA")
    live = not a.dry_run and page and token
    if not a.dry_run and not live:
        print("FB_PAGE_ID_FA / FB_PAGE_TOKEN_FA not set yet - building pictures only")
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    now = dt.datetime.now(dt.timezone.utc)
    os.makedirs("out", exist_ok=True); n = 0
    for lg in [x.strip() for x in a.only.split(",") if x.strip()]:
        if lg not in FA.NAME:
            print(f"[{lg}] no Futbol Arena design - skipped"); continue
        try:
            js = sp.http_json(sp.ESPN.format(lg=lg)); groups = sp.parse_standings(js); rows = groups[0]["rows"]
            mw = max(r["mp"] for r in rows); cup = lg.startswith("uefa")
            match, ms = pick_match(lg, rows, now)
            img = FA.render_fa(lg, rows, match, sp.fetch_logo, mw)
            rest = FA.render_fa_rest(lg, rows, sp.fetch_logo, 11, mw) if len(rows) > 10 else None
        except Exception as e:
            import traceback; traceback.print_exc()
            print(f"[{lg}] ERROR building: {e}", file=sys.stderr); continue
        cap = caption(lg, rows, mw, cup, ms); key = f"mw{mw}-{sum(r['mp'] for r in rows)}"
        if a.note.strip(): cap = a.note.strip() + "\n\n" + cap
        img.save(f"out/{lg}_fa_main.png"); open(f"out/{lg}_fa_caption.txt", "w").write(cap)
        if rest: rest.save(f"out/{lg}_fa_rest.png")
        print(f"[{lg}] built:\n{cap}\n")
        if not live: continue
        if key in st.get(lg, []) and not a.force:
            print(f"[{lg}] {key} already posted on Futbol Arena - skipped"); continue
        if n: time.sleep(a.gap)
        try:
            res = sp.fb_post_photo(page, token, sp.to_png(img), cap)
        except Exception as e:
            detail = e.read().decode("utf-8", "replace")[:400] if hasattr(e, "read") else ""
            print(f"[{lg}] ERROR posting: {e} {detail}", file=sys.stderr); continue
        n += 1; pid = res.get("post_id") or res.get("id"); print(f"[{lg}] posted on Futbol Arena: {pid}")
        st.setdefault(lg, []).append(key); st[lg] = st[lg][-40:]
        os.makedirs("state", exist_ok=True); json.dump(st, open(STATE, "w"), indent=1)
        if rest:
            try:
                time.sleep(5)
                c = cups.fb_photo_comment(pid, token, sp.to_png(rest), f"📋 Full {NICE[lg]} table: places 11-{len(rows)}")
                cups.fb_pin_comment(c["id"], token); print(f"[{lg}] full-table comment posted and pinned")
            except Exception as e:
                print(f"[{lg}] full-table comment failed: {e}", file=sys.stderr)
        engage(lg, pid, groups, token)


if __name__ == "__main__":
    main()
