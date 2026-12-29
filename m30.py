"""Infinite Sport + Sports Premier: Liga Portugal and Championship tables, 30 Dec 2026 (see m30_data.py).  python m30.py [--test]"""
import os, sys
import standings_post as sp, stadium as S, sp_poster as SP, efl_table as E, sp_fixtures, acl_por_data as X, m30_data as M

E.when_line = lambda ms: f"Updated after all {len(ms)} of Tuesday's games."
BG = SP._bg      # the Championship picture swaps the background; the Portugal picture needs its own back
ZN = dict(ucl=2, uel=3, conf=4, po=16, rel=17)


def build(p, k, r, ev):
    if k == "efl":
        E.LOGO = E.LOGO or sp.fetch_logo(S.LEAGUE_LOGO.format(id=24), 500); ms = E.today(ev); cap = E.caption(p, r, ms).replace("Today's results:", "Tuesday's results:")
        n = E.nm; a, b, c, d = (n(r[i]) for i in (0, 1, 7, 8))
        txt = [f"{a} {r[0]['pts']} pts, {b} {r[1]['pts']} pts. Who wins the Championship? 👇"] if p == "is" else [f"{c} hold the last play-off place, with {d} next. Who gets it in May? 👇"]
        return (E.render_is if p == "is" else E.render_sp)(r, "", max(x["mp"] for x in r)), cap, [], txt
    SP._bg = BG; m, oth = M.derby(r, ev); res = X.result(m); top = [f"{q} {x['team']} – {x['pts']} pts" for q, x in zip("🥇🥈🥉", r[:3])]
    if p == "is":
        cap = res + (["", "Also played:"] + [f"• {o}" for o in oth] if oth else []) + ["", "📊 Liga Portugal table (updated after the Lisbon derby)", *top, "", X.lead(r), "", "Who will be champions of Portugal? 👇", "", "#LigaPortugal #Benfica #SportingCP #FCPorto #InfiniteSport"]
        return S.render_standings("por.1", r, sp.fetch_logo, zones=ZN), "\n".join(cap), [], ["Who was the best player in the derby? 👇", "Quem vai ser campeão? 👇"]
    cap = ["🏆 Liga Portugal table after the Lisbon derby", ""] + res + ["", *[f"• {o}" for o in oth], "", *top, "", X.lead(r), "", "Is the title race still open? 👇", "", "#SportsPremier #LigaPortugal #BenficaSporting #Football"]
    return SP.render_sp("por.1", r, sp.fetch_logo, ""), "\n".join(cap), [], [f"{r[3]['team']} are fourth on {r[3]['pts']} points. Can they catch the top three? 👇", "Qual foi o melhor em campo no dérbi? 👇"]


M.run({"is": (os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]), "sp": sp_fixtures.page_key()}, build, "--test" in sys.argv)
