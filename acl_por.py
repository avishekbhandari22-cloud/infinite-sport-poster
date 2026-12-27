"""AFC Champions League Elite + Liga Portugal tables on Infinite Sport and Sports Premier (Amisha, 28 Dec 2026, about 12 am Nepal). One-off, run from acl_por.yml.
Each page keeps its own look: Infinite Sport = purple STANDINGS template, Sports Premier = black and gold. Regular scripts are not changed.
  python acl_por.py [--test]"""
import argparse, os, sys, time
import standings_post as sp, stadium as S, sp_poster as SP, efl_table as E, sp_fixtures, acl_por_data as X

S.STYLE["afc.champions"]["emblem"] = 2200
PZ = dict(ucl=2, uel=3, conf=4, po=16, rel=17); AZ = dict(ucl=8, uel=0, conf=0, po=None, rel=None)


def pic_is(k, rows, reg=None):
    if k == "por": return S.render_standings("por.1", rows, sp.fetch_logo, zones=PZ)
    return S.render_standings("afc.champions", rows, sp.fetch_logo, title=f"ACL Elite • {reg}", zones=AZ)


def pic_sp(k, rows, reg=None):
    if k == "por": return SP.render_sp("por.1", rows, sp.fetch_logo, "")
    lg = "afc.champions"; bg = SP._bg; SP.SPCFG[lg] = dict(title=["AFC CHAMPIONS", "LEAGUE ELITE"], style="it", name=f"ACL ELITE  •  {reg.upper()} REGION", sw=130, tw=220, cut=0, tb=0, cup=True, reg=reg)
    SP._bg = lambda *a: E.beams((SP.s(SP.W), SP.s(SP.H)), (18, 18, 36), (112, 66, 8), (84, 62, 16)).convert("RGBA")
    try:
        f = E.patched(SP, "render_sp", ("if px and sum(0.3 * p[0] + 0.59 * p[1] + 0.11 * p[2] for p in px) / len(px) < 70:", "if px and _efl_dark(px):"),
                      ('f"League phase • Matchday {mw}"', "f\"{cfg['reg']} Region • Matchday {mw}\""))
        im = f(lg, rows, sp.fetch_logo, "").convert("RGBA")
    finally: SP._bg = bg
    E.LOGO = sp.fetch_logo(S.LEAGUE_LOGO.format(id=2200), 500); E.disc(im, 958, 118, 92, SP.GOLD, SP.K); return im.convert("RGB")


def build(p, k, t, m):
    f = pic_is if p == "is" else pic_sp; r = t["main"]; mw = max(x["mp"] for x in r); res = X.result(m); n = lambda i: r[i]["team"]; pts = lambda i: r[i]["pts"]
    if k == "afc":
        al = next(x for x in r if x["tid"] == "817"); e = t["east"]; img = f(k, r, "West"); pics = [(f(k, e, "East"), "📋 AFC Champions League Elite: East Region table")]
        if p == "is":
            cap = res + ["", f"⭐ Cristiano Ronaldo's Al Nassr are {X.ordn(al['pos'])} in the West Region on {al['pts']} points.", "", "📊 AFC Champions League Elite table (West Region)",
                         X.lead(r) + f" {n(2)} are third on {pts(2)}.", f"{n(7)} hold the last Round of 16 place on {pts(7)} points, with {n(8)} ninth on {pts(8)}.", "",
                         "The East Region table is in the comments. 👇", "", "#ACLElite #AlNassr #Ronaldo #InfiniteSport"]
            txt = [f"{e[0]['team']} lead the East Region on {e[0]['pts']} points. Who is the best team in Asia right now? 👇", "من هو أفضل فريق في آسيا هذا الموسم؟ 👇"]
        else:
            cap = ["🏆 AFC Champions League Elite: the West Region table after tonight's game", "", *res, "", *[f"{q} {x['team']} – {x['pts']} pts" for q, x in zip("🥇🥈🥉", r[:3])], "",
                   f"Top 8 reach the Round of 16. Right now {n(7)} are the last team in and {n(8)} are the first team out.", "", "East Region table in the comments. Which region is stronger? 👇", "",
                   "#SportsPremier #AFCChampionsLeagueElite #Football"]
            txt = ["East or West: where will the champions come from? 👇", "الشرق أم الغرب؟ من سيتوج باللقب؟ 👇"]
    else:
        img = f(k, r); pics = []
        if p == "is":
            cap = res + ["", "📊 Liga Portugal table", X.lead(r) + f" {n(2)} are third on {pts(2)} and {n(3)} fourth on {pts(3)}.", f"{r[17]['team']} are bottom on {pts(17)} points.", "",
                         "Who wins the title this season? 👇", "", "#LigaPortugal #FCPorto #Benfica #SportingCP #InfiniteSport"]
            txt = [c for _, c in sp.make_comments("por.1", [dict(name="", rows=r)])]
        else:
            cap = [f"🏆 Liga Portugal table · Matchweek {mw}", "", *res, "", *[f"{q} {x['team']} – {x['pts']} pts" for q, x in zip("🥇🥈🥉", r[:3])], "", X.lead(r), "",
                   "Which of the big three lifts the trophy? 👇", "", "#SportsPremier #LigaPortugal #Football"]
            txt = [f"{n(3)} are fourth on {pts(3)} points. Can anyone break into the top three? 👇", "Qual é a equipa surpresa desta época? 👇"]
    return img, "\n".join(cap), pics, txt


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--test", action="store_true"); a = ap.parse_args(); os.makedirs("out", exist_ok=True); bad = []
    keys = {"is": (os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")), "sp": sp_fixtures.page_key()}
    if a.test:
        for p, (pg, tk) in keys.items():
            if pg and tk: print(p, "page can be read:", X.up("afc", pg, tk) or "yes, nothing posted tonight yet")
    for i, k in enumerate(("afc", "por")):
        t, m = X.ready(k, a.test); made = {}
        for p in keys:
            made[p] = img, cap, pics, txt = build(p, k, t, m); img.save(f"out/ap_{p}_{k}.png"); [q.save(f"out/ap_{p}_{k}_c{j}.png") for j, (q, _) in enumerate(pics, 1)]
            open(f"out/ap_{p}_{k}.txt", "w").write(cap + "\n\n--- comments ---\n" + "\n".join([c for _, c in pics] + txt)); print(f"[{p}]\n{cap}\n")
        if a.test: continue
        if i: time.sleep(180)
        for p, x in made.items():
            try: ok = X.publish(p, k, *keys[p], *x)
            except Exception as e: X.log(f"[{p}] {k}: {e}"); ok = False
            if not ok: bad.append((p, k))
    if bad: sys.exit(f"NOT POSTED: {bad}")


if __name__ == "__main__": main()
