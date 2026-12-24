"""Sports Premier (facebook.com/FootballforLife99) - league tables in its own black-and-gold look (Dec 2026).
Runs on its own, after Infinite Sport has posted (post.yml starts it), or by hand from sp.yml.
Needs FB_PAGE_ID_SP and FB_PAGE_TOKEN_SP; without them it only builds the pictures.
Never posts the same league + matchweek twice (state/posted_sp.json)."""
import argparse, datetime as dt, json, os, random, sys, time
import standings_post as sp
import sp_poster as SP

STATE = "state/posted_sp.json"
TAG = {"eng.1": "PremierLeague", "esp.1": "LaLiga", "ita.1": "SerieA", "ger.1": "Bundesliga", "fra.1": "Ligue1",
       "ksa.1": "SaudiProLeague", "tur.1": "SuperLig", "por.1": "LigaPortugal", "uefa.champions": "ChampionsLeague", "uefa.europa": "EuropaLeague",
       "uefa.europa.conf": "ConferenceLeague"}
NICE = {"eng.1": "Premier League", "esp.1": "LaLiga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1",
        "ksa.1": "Saudi Pro League", "tur.1": "Süper Lig", "por.1": "Liga Portugal", "uefa.champions": "Champions League",
        "uefa.europa": "Europa League", "uefa.europa.conf": "Conference League"}
CLOSE = ["Who finishes on top? Drop your pick below 👇", "Your team's position? Tell us in the comments 👇",
         "Title race or runaway leader? 👇", "Which team surprised you most this week? 👇"]


def caption(lg, rows, mw, cup):
    n = NICE[lg]; head = f"🏆 {n} table · {'Matchday' if cup else 'Matchweek'} {mw}"
    medals = "\n".join(f"{m} {r['team']} – {r['pts']} pts" for m, r in zip(("🥇", "🥈", "🥉"), rows[:3]))
    g = rows[0]["pts"] - rows[1]["pts"]
    lead = f"{rows[0]['team']} are {g} point{'s' if g != 1 else ''} clear at the top." if g > 0 else f"{rows[0]['team']} and {rows[1]['team']} are level on {rows[0]['pts']} points."
    return f"{head}\n\n{medals}\n\n{lead}\n\n{random.choice(CLOSE)}\n\n#SportsPremier #{TAG[lg]} #Football"


def engage(lg, pid, groups, token):
    """Same as Infinite Sport: the Page likes its own post, then adds its comments (English, then the local language)."""
    try:
        sp.fb_like(pid, token); print(f"[{lg}] liked")
    except Exception as e:
        print(f"[{lg}] like failed: {e}", file=sys.stderr)
    try:
        comments = sp.make_comments(lg, groups)
    except Exception as e:
        print(f"[{lg}] no comments: {e}", file=sys.stderr); comments = []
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
    ap.add_argument("--engage", default="", help="like + comment on already-posted posts: league=post_id,league=post_id")
    ap.add_argument("--note", default="", help="extra opening line(s) for the caption, e.g. a big result")
    a = ap.parse_args()
    page, token = os.environ.get("FB_PAGE_ID_SP"), os.environ.get("FB_PAGE_TOKEN_SP")
    if page and token:  # a long-lived user key from Meta's token tool is swapped for this page's own key
        try:
            import urllib.request
            r = json.load(urllib.request.urlopen(f"https://graph.facebook.com/v21.0/{page}?fields=access_token&access_token={token}", timeout=30))
            token = r.get("access_token") or token
            print("using the page's own key")
        except Exception as e:
            print("page-key swap skipped:", str(e)[:60])
    live = not a.dry_run and page and token
    if not a.dry_run and not live:
        print("FB_PAGE_ID_SP / FB_PAGE_TOKEN_SP not set yet - building pictures only")
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if a.engage:  # one-off: like + comment on posts that are already up
        for pair in a.engage.split(","):
            lg, pid = pair.split("=")
            groups = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))
            engage(lg, pid, groups, token)
        return
    os.makedirs("out", exist_ok=True); n = 0
    for lg in [x.strip() for x in a.only.split(",") if x.strip()]:
        if lg not in SP.SPCFG:
            print(f"[{lg}] no Sports Premier design - skipped"); continue
        try:
            js = sp.http_json(sp.ESPN.format(lg=lg)); groups = sp.parse_standings(js); rows = groups[0]["rows"]
            season = js.get("season", {}).get("displayName", "") if isinstance(js.get("season"), dict) else ""
            mw = max(r["mp"] for r in rows); cup = bool(SP.SPCFG[lg].get("cup"))
            img = SP.render_sp(lg, rows, sp.fetch_logo, season)
        except Exception as e:
            print(f"[{lg}] ERROR building: {e}", file=sys.stderr); continue
        cap = caption(lg, rows, mw, cup); key = f"mw{mw}-{sum(r['mp'] for r in rows)}"  # Dec 14: matchweek + games played, so a table updated later in the same matchweek still posts
        if a.note.strip(): cap = a.note.strip() + "\n\n" + cap
        img.save(f"out/{lg}_sp_main.png"); open(f"out/{lg}_sp_caption.txt", "w").write(cap)
        print(f"[{lg}] built:\n{cap}\n")
        if not live: continue
        if key in st.get(lg, []) and not a.force:
            print(f"[{lg}] {key} already posted on Sports Premier - skipped"); continue
        if n: time.sleep(a.gap)
        try:
            res = sp.fb_post_photo(page, token, sp.to_png(img), cap)
        except Exception as e:
            detail = e.read().decode("utf-8", "replace")[:400] if hasattr(e, "read") else ""
            print(f"[{lg}] ERROR posting: {e} {detail}", file=sys.stderr); continue
        n += 1; pid = res.get('post_id') or res.get('id'); print(f"[{lg}] posted on Sports Premier: {pid}")
        engage(lg, pid, groups, token)
        st.setdefault(lg, []).append(key); st[lg] = st[lg][-40:]
        os.makedirs("state", exist_ok=True); json.dump(st, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    main()
