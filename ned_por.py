"""Liga Portugal update + Eredivisie table on Infinite Sport and Sports Premier, each in its own look (Amisha, 29 Dec 2026). Run from ned_por.yml.
  python ned_por.py [--test]"""
import argparse, os, sys, time
import standings_post as sp, stadium as S, sp_poster as SP, efl_table as E, sp_fixtures, acl_por_data as X, ned_por_data as N

SP.SPCFG["ned.1"] = dict(title=["EREDIVISIE"], style="it", name="EREDIVISIE", sw=340, cut=340, tb=230, bg=((44, 18, 6), (150, 58, 4)), stripe=(110, 48, 6), sat=1.1)
ZN = {"por": dict(ucl=2, uel=3, conf=4, po=16, rel=17), "ned": dict(ucl=3, uel=4, conf=0, po=16, rel=17)}


def picture(p, k, r):
    lg = N.C[k]["lg"]
    if p == "is": return S.render_standings(lg, r, sp.fetch_logo, zones=ZN[k])
    im = SP.render_sp(lg, r, sp.fetch_logo, "")
    if k == "ned":
        im = im.convert("RGBA"); E.LOGO = sp.fetch_logo(S.LEAGUE_LOGO.format(id=11), 500); E.disc(im, 922, 128, 96, SP.GOLD, SP.K); im = im.convert("RGB")
    return im


def text(p, k, r, m, oth):
    n = lambda i: r[i]["team"]; pt = lambda i: r[i]["pts"]; mw = max(x["mp"] for x in r); res = X.result(m); g = pt(0) - pt(1)
    top = [f"{q} {x['team']} – {x['pts']} pts" for q, x in zip("🥇🥈🥉", r[:3])]
    if k == "por":
        if p == "is":
            return (res + ["", "Also played:"] + [f"• {o}" for o in oth] + ["", "📊 Liga Portugal table (updated)", f"{n(0)} are {g} points clear at the top on {pt(0)}. {n(1)} ({pt(1)}) and {n(2)} ({pt(2)}) have played one game fewer.", "",
                    "Next up: Benfica vs Sporting. Who wins the derby? 👇", "", "#LigaPortugal #FCPorto #Benfica #SportingCP #InfiniteSport"],
                    [f"{n(0)} have won {r[0]['w']} of their {r[0]['mp']} league games. Can anyone stop them? 🔥", "Benfica ou Sporting: quem ganha o dérbi? 👇"])
        return ([f"🏆 Liga Portugal table update · Matchweek {mw}", ""] + res + ["", *[f"• {o}" for o in oth], "", *top, "", f"The gap at the top is {g} points, and Benfica play Sporting next.", "", "Your title favourite? 👇", "",
                 "#SportsPremier #LigaPortugal #Football"], [f"{n(3)}, {n(4)} or {n(5)}: who finishes fourth? 👇", "Quem é o melhor jogador da Liga Portugal esta época? 👇"])
    if p == "is":
        return (["⚽ Eredivisie: the last round before the winter break", "", *[f"• {o}" for o in [f"{m['home']} {m['hs']}-{m['as_']} {m['away']}"] + oth[:4]], "", "📊 Eredivisie table",
                 f"{n(0)} are {g} points clear of {n(1)}, with {n(2)} third on {pt(2)}.", f"{n(17)} are bottom on {pt(17)} points.", "", "The league returns on 8 January. Who will be champions? 👇", "", "#Eredivisie #PSV #Ajax #Feyenoord #InfiniteSport"],
                [f"Can {n(1)} close a {g}-point gap on {n(0)}? 👇", "Wie wordt dit seizoen kampioen van Nederland? 👇"])
    return ([f"🏆 Eredivisie table at the winter break · Matchweek {mw}", "", *top, "", f"{n(0)} won {m['hs']}-{m['as_']} against {m['away']} in their last game and lead by {g} points.",
             f"🔻 In the bottom two: {n(16)} and {n(17)}", "", "Who has been the surprise of the season so far? 👇", "", "#SportsPremier #Eredivisie #Football"],
            [f"Feyenoord are {X.ordn(next(x['pos'] for x in r if x['tid'] == '142'))} at the break. Can they still reach the top three? 👇", "Welke club is de verrassing van dit seizoen? 👇"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--test", action="store_true"); a = ap.parse_args(); os.makedirs("out", exist_ok=True); bad = []
    keys = {"is": (os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")), "sp": sp_fixtures.page_key()}
    if a.test: [N.check(p, *v) for p, v in keys.items()]
    for i, k in enumerate(("por", "ned")):
        r, m, oth = N.load(k); made = {}
        for p in keys:
            img = picture(p, k, r); cap, txt = text(p, k, r, m, oth); cap = "\n".join(cap); made[p] = (img, cap, [], txt)
            img.save(f"out/np_{p}_{k}.png"); open(f"out/np_{p}_{k}.txt", "w").write(cap + "\n--- comments ---\n" + "\n".join(txt)); print(f"[{p}]\n{cap}\n-- {txt}\n")
        if a.test: continue
        if i: time.sleep(120)
        for p, x in made.items():
            try: ok = X.publish(p, k, *keys[p], *x)
            except Exception as e: X.log(f"[{p}] {k}: {e}"); ok = False
            if not ok: bad.append((p, k))
    if bad: sys.exit(f"NOT POSTED: {bad}")


if __name__ == "__main__": main()
