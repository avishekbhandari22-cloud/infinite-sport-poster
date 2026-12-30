"""Infinite Sport + Sports Premier: Liga Portugal table, 31 Dec 2026 (see p31_data.py).  python p31.py [--test]"""
import os, sys
import standings_post as sp, stadium as S, sp_poster as SP, sp_fixtures, acl_por_data as X, p31_data as P


def build(p, r, m, where):
    res = X.result(m); top = [f"{q} {x['team']} – {x['pts']} pts" for q, x in zip("🥇🥈🥉", r[:3])]; low = ", ".join(x["team"] for x in r[-3:])
    if p == "is":
        cap = ["📊 Liga Portugal table (updated)", "", *top, "", X.lead(r), "", *res, "", where, "", "Can anyone catch the leaders? 👇", "", "#LigaPortugal #FCPorto #Benfica #SportingCP #InfiniteSport"]
        return S.render_standings("por.1", r, sp.fetch_logo, zones=dict(ucl=2, uel=3, conf=4, po=16, rel=17)), "\n".join(cap), [], [f"{r[0]['team']}, {r[1]['team']} or {r[2]['team']}: who finishes first? 👇", "Quem vai ser campeão? 👇"]
    cap = res + ["", where, "", "🏆 Liga Portugal table (updated)", *top, "", X.lead(r), "", f"Bottom three: {low}. Who goes down? 👇", "", "#SportsPremier #LigaPortugal #Football"]
    return SP.render_sp("por.1", r, sp.fetch_logo, ""), "\n".join(cap), [], ["Which club has surprised you most this season? 👇", "Quem desce de divisão? 👇"]


P.run({"is": (os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]), "sp": sp_fixtures.page_key()}, build, "--test" in sys.argv)
