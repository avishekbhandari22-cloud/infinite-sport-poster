"""One-off (6 Dec 2026): Serie A table after Lazio's draw with Atalanta, caption on the missed chance.
Posts only if ESPN shows the match finished as a draw, Lazio top, and two table downloads 20 s apart agree."""
import sys, time
import standings_post as sp, matchday

c = None
for day in ("20261206", "20261205"):
    for e in sp.http_json(sp.ESPN_SB.format(lg="ita.1", d=day)).get("events", []):
        names = " ".join(x["team"].get("displayName", "") for x in e["competitions"][0]["competitors"])
        if "Lazio" in names and "Atalanta" in names:
            c = e["competitions"][0]
if not c or c["status"]["type"]["state"] != "post":
    sys.exit("Lazio-Atalanta not finished on ESPN - nothing posted")
home = next(x for x in c["competitors"] if x["homeAway"] == "home"); away = next(x for x in c["competitors"] if x["homeAway"] == "away")
hs, as_ = int(home["score"]), int(away["score"])
if hs != as_:
    sys.exit(f"not a draw ({hs}-{as_}) - nothing posted")
score = f"{home['team']['shortDisplayName']} {hs}-{as_} {away['team']['shortDisplayName']}"
t1 = sp.parse_standings(sp.http_json(sp.ESPN.format(lg="ita.1")))[0]["rows"]; time.sleep(20)
t2 = sp.parse_standings(sp.http_json(sp.ESPN.format(lg="ita.1")))[0]["rows"]
k = lambda rows: [(r["team"], r["mp"], r["pts"]) for r in rows]
if k(t1) != k(t2):
    sys.exit("table changed between the two checks - nothing posted, try again")
top, second = t2[0], t2[1]
if "Lazio" not in (top.get("full") or top["team"]):
    sys.exit(f"Lazio are not top ({top['team']} is) - nothing posted")
lead = top["pts"] - second["pts"]; would = lead + 2
pl = lambda n: f"{n} point{'s' if n != 1 else ''}"
cap = (f"⚽ SERIE A TABLE | {score}\n\n"
       f"Lazio missed a golden chance! A win would have put them {pl(would)} clear at the top, "
       f"but the draw leaves them just {pl(lead)} ahead of {second['team']} ({top['pts']} vs {second['pts']}).\n\n"
       f"Can Lazio hold on to first place? 👇\n#SerieA #Lazio #InfiniteSport")
print(cap)
orig = sp.build_one
def build(*a, **kw):
    it = orig(*a, **kw)
    if it:
        it["caption"] = cap
    return it
sp.build_one = build
matchday.post({"ita.1": "forced"}, "--dry-run" in sys.argv)
