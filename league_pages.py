#!/usr/bin/env python3
"""One Facebook Page per league (Amisha, 21 Dec 2026).

Seven Pages on the Avi Bhandari account, each in its own country's language:
  Premier League (en), LaLiga (es), Bundesliga (de), Serie A (it), Ligue 1 (fr), Süper Lig (tr), Eredivisie (nl)

What each Page posts, all automatically:
  * slot   - as soon as every match of one kick-off time is finished (e.g. all the 15:00 games): one picture per match
             (score, scorers, top-10 table) + the matchweek scoreboard with the scores so far, caption in the local
             language, then the Page likes its own post and writes two comments in the same language.
  * preview- the matchweek fixtures picture, once, about 24 h before the first game of the matchweek.
  * ucl    - on a Champions League night where a club from that league played, the Champions League table.
Nothing is ever posted twice: every post has a key in state/league_pages.json, checked on GitHub right before posting.

python league_pages.py tick [--dry-run] [--force] [--only eng.1,ned.1]
python league_pages.py wipe [--dry-run]       delete every post the Pages made before 22 Dec 2026 (old content)
python league_pages.py pages                  list the Pages the token can reach (setup check)

Facebook access: secret FB_USER_TOKEN_LEAGUES (long-lived user token of the Avi Bhandari account, from the Meta app,
permissions pages_show_list, pages_read_engagement, pages_manage_posts, pages_manage_engagement). Page tokens are read
from me/accounts at run time. The Premier League Page (old "NBA & NFL Updates") also works with the older
FB_PAGE_ID_NBA / FB_PAGE_TOKEN_NBA secrets.
"""
import argparse, datetime as dt, json, os, random, subprocess, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

import standings_post as sp
import result_card as RC
import result_post as RP
import fixtures as FX
import stadium as ST

RC.MARK = False  # no Infinite Sport mark on these Pages
NOW = lambda: dt.datetime.now(dt.timezone.utc)
STATE = "state/league_pages.json"
IDS = "state/league_pages_ids.json"
WIPE_BEFORE = "2026-12-21T18:30:00+0000"  # old content = everything before this moment (00:15 Nepal, 22 Dec)
UCL = "uefa.champions"


def log(*a): print(NOW().strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------ the seven Pages
PAGES = {
    "eng.1": dict(lang="en", names=["NBA & NFL Updates", "Premier League Today"], tz="Europe/London",
                  league="Premier League", tags="#PremierLeague #EPL #Football"),
    "esp.1": dict(lang="es", names=["Sports group", "LaLiga Hoy"], tz="Europe/Madrid",
                  league="LaLiga", tags="#LaLiga #FútbolEspañol #Fútbol"),
    "ger.1": dict(lang="de", names=["Discipline Builds", "Bundesliga Heute"], tz="Europe/Berlin",
                  league="Bundesliga", tags="#Bundesliga #Fußball"),
    "ita.1": dict(lang="it", names=["Everyday Know-How", "Serie A Oggi"], tz="Europe/Rome",
                  league="Serie A", tags="#SerieA #Calcio"),
    "fra.1": dict(lang="fr", names=["Margin Notes", "Ligue 1 Aujourd'hui"], tz="Europe/Paris",
                  league="Ligue 1", tags="#Ligue1 #FootFrançais #Football"),
    "tur.1": dict(lang="tr", names=["Dollar Clarity", "Süper Lig Bugün"], tz="Europe/Istanbul",
                  league="Süper Lig", tags="#SüperLig #Futbol"),
    "ned.1": dict(lang="nl", names=["Atlas Notes", "Eredivisie Vandaag"], tz="Europe/Amsterdam",
                  league="Eredivisie", tags="#Eredivisie #Voetbal"),
}

# ------------------------------------------------------------------ words, per language
T = {
    "en": dict(
        ft="FULL-TIME", results="Results", goals="Goals", table="Table", leader="{t} top the table on {p} pts",
        gap="{g}-point lead over {t2}", level="level on points with {t2}", draw="{h} and {a} share the points",
        win="{w} beat {l}", fix="Matchweek {mw} fixtures", fix0="This week's fixtures", gotw="Game of the week",
        times="Kick-off times in {z}", sofar="Matchweek {mw} so far", ucl="Champions League table after tonight's games",
        uclres="{lg} clubs tonight",
        q_res=["What did you make of {h} {s} {a}? 👇", "Who was your player of the match? 👇",
               "Was that the result you expected? Tell us below 👇", "Rate {w}'s performance out of 10 👇"],
        q_tab=["{t} on {p} points. Can anyone catch them? 👇", "Who finishes in the top four this season? 👇",
               "Title race: {t} or {t2}? 👇", "Which club has impressed you most so far? 👇"],
        q_fix=["Predict the score of {h} vs {a} 👇", "Who wins {h} vs {a}? Drop your prediction 👇",
               "Which game are you most looking forward to? 👇"],
        q_fix2=["Your banker this matchweek? 👇", "Upset of the week: who's your pick? 👇",
                "How many goals in {h} vs {a}? 👇"],
        q_ucl=["How far can {lg} clubs go this season? 👇", "Which {lg} club looks strongest in Europe? 👇"],
        q_ucl2=["Who wins the Champions League? 👇", "Top eight or play-offs: where do they finish? 👇"]),
    "es": dict(
        ft="FINAL", results="Resultados", goals="Goles", table="Clasificación", leader="{t} lidera con {p} puntos",
        gap="{g} puntos de ventaja sobre {t2}", level="empatado a puntos con {t2}", draw="{h} y {a} se reparten los puntos",
        win="{w} vence a {l}", fix="Jornada {mw}: partidos", fix0="Partidos de la jornada", gotw="Partido de la jornada",
        times="Horarios en {z}", sofar="Jornada {mw} hasta ahora", ucl="Clasificación de la Champions tras la jornada",
        uclres="Clubes de {lg} esta noche",
        q_res=["¿Qué te pareció el {h} {s} {a}? 👇", "¿Quién fue el mejor del partido? 👇",
               "¿Esperabas este resultado? Cuéntanos 👇", "Nota del 1 al 10 para {w} 👇"],
        q_tab=["{t} suma {p} puntos. ¿Alguien puede alcanzarle? 👇", "¿Quién se queda con los puestos de Champions? 👇",
               "Carrera por el título: ¿{t} o {t2}? 👇", "¿Qué equipo te está sorprendiendo más? 👇"],
        q_fix=["¿Cómo quedará el {h} - {a}? Tu pronóstico 👇", "¿Quién gana el {h} - {a}? 👇",
               "¿Qué partido esperas con más ganas? 👇"],
        q_fix2=["¿Tu fijo de la jornada? 👇", "¿Habrá sorpresa esta jornada? ¿Cuál? 👇", "¿Cuántos goles en el {h} - {a}? 👇"],
        q_ucl=["¿Hasta dónde pueden llegar los equipos de {lg}? 👇", "¿Qué equipo de {lg} ves más fuerte en Europa? 👇"],
        q_ucl2=["¿Quién gana la Champions? 👇", "¿Top 8 o playoff? ¿Dónde acaban? 👇"]),
    "de": dict(
        ft="ABPFIFF", results="Ergebnisse", goals="Tore", table="Tabelle", leader="{t} führt mit {p} Punkten",
        gap="{g} Punkte vor {t2}", level="punktgleich mit {t2}", draw="{h} und {a} teilen die Punkte",
        win="{w} schlägt {l}", fix="{mw}. Spieltag: alle Spiele", fix0="Die Spiele der Woche", gotw="Topspiel",
        times="Anstoßzeiten in {z}", sofar="{mw}. Spieltag bisher", ucl="Champions-League-Tabelle nach dem Spieltag",
        uclres="{lg}-Klubs heute Abend",
        q_res=["Wie fandet ihr {h} {s} {a}? 👇", "Wer war euer Spieler des Spiels? 👇",
               "Habt ihr mit diesem Ergebnis gerechnet? 👇", "Note für {w} von 1 bis 10? 👇"],
        q_tab=["{t} mit {p} Punkten. Kann sie noch jemand einholen? 👇", "Wer landet am Ende auf den Champions-League-Plätzen? 👇",
               "Meisterkampf: {t} oder {t2}? 👇", "Welcher Klub überrascht euch am meisten? 👇"],
        q_fix=["Euer Tipp für {h} gegen {a}? 👇", "Wer gewinnt {h} gegen {a}? 👇", "Auf welches Spiel freut ihr euch am meisten? 👇"],
        q_fix2=["Eure sichere Bank an diesem Spieltag? 👇", "Wer sorgt für die Überraschung? 👇", "Wie viele Tore fallen bei {h} gegen {a}? 👇"],
        q_ucl=["Wie weit kommen die {lg}-Klubs diese Saison? 👇", "Welcher {lg}-Klub ist in Europa am stärksten? 👇"],
        q_ucl2=["Wer gewinnt die Champions League? 👇", "Top 8 oder Play-offs: wo landen sie? 👇"]),
    "it": dict(
        ft="FINALE", results="Risultati", goals="Gol", table="Classifica", leader="{t} in testa con {p} punti",
        gap="+{g} su {t2}", level="a pari punti con {t2}", draw="{h} e {a} si dividono la posta",
        win="{w} batte {l}", fix="{mw}ª giornata: le partite", fix0="Le partite della giornata", gotw="Big match",
        times="Orari in {z}", sofar="{mw}ª giornata finora", ucl="Classifica di Champions dopo la serata",
        uclres="Le squadre di {lg} stasera",
        q_res=["Cosa ne pensate di {h} {s} {a}? 👇", "Chi è stato il migliore in campo? 👇",
               "Vi aspettavate questo risultato? 👇", "Voto a {w} da 1 a 10? 👇"],
        q_tab=["{t} a {p} punti. Qualcuno può raggiungerla? 👇", "Chi chiuderà in zona Champions? 👇",
               "Corsa scudetto: {t} o {t2}? 👇", "Quale squadra vi sta sorprendendo di più? 👇"],
        q_fix=["Il vostro pronostico per {h}-{a}? 👇", "Chi vince {h}-{a}? 👇", "Quale partita aspettate di più? 👇"],
        q_fix2=["La vostra giocata sicura della giornata? 👇", "Chi sarà la sorpresa? 👇", "Quanti gol in {h}-{a}? 👇"],
        q_ucl=["Fin dove possono arrivare le italiane? 👇", "Quale squadra di {lg} è più forte in Europa? 👇"],
        q_ucl2=["Chi vince la Champions League? 👇", "Top 8 o playoff: dove finiranno? 👇"]),
    "fr": dict(
        ft="FIN DU MATCH", results="Résultats", goals="Buts", table="Classement", leader="{t} en tête avec {p} points",
        gap="{g} points d'avance sur {t2}", level="à égalité de points avec {t2}", draw="{h} et {a} se neutralisent",
        win="{w} bat {l}", fix="{mw}e journée : le programme", fix0="Le programme de la journée", gotw="L'affiche",
        times="Horaires en {z}", sofar="{mw}e journée : les scores", ucl="Classement de la Ligue des champions après la soirée",
        uclres="Les clubs de {lg} ce soir",
        q_res=["Votre avis sur {h} {s} {a} ? 👇", "Qui a été l'homme du match ? 👇",
               "Vous attendiez-vous à ce résultat ? 👇", "Quelle note pour {w} sur 10 ? 👇"],
        q_tab=["{t} compte {p} points. Qui peut le rattraper ? 👇", "Qui finira sur le podium ? 👇",
               "Course au titre : {t} ou {t2} ? 👇", "Quel club vous surprend le plus ? 👇"],
        q_fix=["Votre prono pour {h} - {a} ? 👇", "Qui gagne {h} - {a} ? 👇", "Quel match attendez-vous le plus ? 👇"],
        q_fix2=["Votre valeur sûre de la journée ? 👇", "La surprise de la journée, ce sera qui ? 👇", "Combien de buts dans {h} - {a} ? 👇"],
        q_ucl=["Jusqu'où iront les clubs français ? 👇", "Quel club de {lg} est le plus fort en Europe ? 👇"],
        q_ucl2=["Qui va gagner la Ligue des champions ? 👇", "Top 8 ou barrages : où vont-ils finir ? 👇"]),
    "tr": dict(
        ft="MAÇ SONU", results="Sonuçlar", goals="Goller", table="Puan Durumu", leader="{t} {p} puanla zirvede",
        gap="{t2}'nin {g} puan önünde", level="{t2} ile puanlar eşit", draw="{h} ile {a} puanları paylaştı",
        win="{w}, {l}'yi yendi", fix="{mw}. hafta maç programı", fix0="Haftanın maç programı", gotw="Haftanın maçı",
        times="Saatler {z}", sofar="{mw}. hafta şu ana kadar", ucl="Şampiyonlar Ligi puan durumu",
        uclres="{lg} ekipleri bu akşam",
        q_res=["{h} {s} {a} maçı hakkında ne düşünüyorsunuz? 👇", "Maçın oyuncusu sizce kimdi? 👇",
               "Bu sonucu bekliyor muydunuz? 👇", "{w}'ye 10 üzerinden kaç puan verirsiniz? 👇"],
        q_tab=["{t} {p} puanda. Onu yakalayan olur mu? 👇", "Sezonu ilk ikide kim bitirir? 👇",
               "Şampiyonluk yarışı: {t} mi {t2} mi? 👇", "Bu sezon sizi en çok hangi takım şaşırttı? 👇"],
        q_fix=["{h} - {a} maçı için skor tahmininiz? 👇", "{h} - {a} maçını kim kazanır? 👇", "En çok hangi maçı bekliyorsunuz? 👇"],
        q_fix2=["Haftanın banko maçı sizce hangisi? 👇", "Haftanın sürprizi ne olur? 👇", "{h} - {a} maçında kaç gol olur? 👇"],
        q_ucl=["Türk takımları Avrupa'da nereye kadar gider? 👇", "Avrupa'da en güçlü {lg} takımı hangisi? 👇"],
        q_ucl2=["Şampiyonlar Ligi'ni kim kazanır? 👇", "İlk 8 mi play-off mu? 👇"]),
    "nl": dict(
        ft="EINDSTAND", results="Uitslagen", goals="Doelpunten", table="Stand", leader="{t} staat bovenaan met {p} punten",
        gap="{g} punten voorsprong op {t2}", level="gelijk in punten met {t2}", draw="{h} en {a} delen de punten",
        win="{w} wint van {l}", fix="Speelronde {mw}: het programma", fix0="Het programma van deze ronde", gotw="Topper",
        times="Aftraptijden in {z}", sofar="Speelronde {mw} tot nu toe", ucl="Stand in de Champions League na vanavond",
        uclres="{lg}-clubs vanavond",
        q_res=["Wat vond je van {h} {s} {a}? 👇", "Wie was jouw man van de wedstrijd? 👇",
               "Had je deze uitslag verwacht? 👇", "Welk cijfer geef jij {w}? 👇"],
        q_tab=["{t} staat op {p} punten. Kan iemand ze nog inhalen? 👇", "Wie eindigt in de top twee? 👇",
               "Titelrace: {t} of {t2}? 👇", "Welke club verrast jou dit seizoen het meest? 👇"],
        q_fix=["Jouw voorspelling voor {h} - {a}? 👇", "Wie wint {h} - {a}? 👇", "Naar welke wedstrijd kijk jij het meest uit? 👇"],
        q_fix2=["Jouw zekerheidje deze speelronde? 👇", "Wie zorgt voor de verrassing? 👇", "Hoeveel goals in {h} - {a}? 👇"],
        q_ucl=["Hoe ver komen de Nederlandse clubs dit seizoen? 👇", "Welke {lg}-club is het sterkst in Europa? 👇"],
        q_ucl2=["Wie wint de Champions League? 👇", "Top 8 of play-offs: waar eindigen ze? 👇"]),
}
FOLLOW = {"en": "FOLLOW FOR EVERY PREMIER LEAGUE UPDATE", "es": "SÍGUENOS PARA TODO LO DE LALIGA",
          "de": "FOLGE UNS FÜR ALLE BUNDESLIGA-NEWS", "it": "SEGUICI PER TUTTA LA SERIE A",
          "fr": "SUIVEZ-NOUS POUR TOUTE LA LIGUE 1", "tr": "SÜPER LİG İÇİN BİZİ TAKİP EDİN",
          "nl": "VOLG ONS VOOR AL HET EREDIVISIE-NIEUWS"}
ZONE = {"en": "UK time", "es": "hora de España", "de": "deutscher Zeit", "it": "ora italiana", "fr": "heure française",
        "tr": "Türkiye saati", "nl": "Nederlandse tijd"}


# ------------------------------------------------------------------ Facebook
def graph(path, params=None, method="GET", timeout=60):
    params = dict(params or {})
    if method == "GET":
        url = f"{sp.GRAPH}/{path}?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url)
    else:
        req = urllib.request.Request(f"{sp.GRAPH}/{path}", data=urllib.parse.urlencode(params).encode(), method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


_TOKENS = None


def page_tokens():
    """{lg: (page_id, page_token)} for every league Page this run can reach."""
    global _TOKENS
    if _TOKENS is not None:
        return _TOKENS
    out = {}
    try:
        ids = json.load(open(IDS))
    except Exception:
        ids = {}
    ut = os.environ.get("FB_USER_TOKEN_LEAGUES", "").strip()
    accounts = []
    if ut:
        after = None
        for _ in range(10):
            p = {"fields": "id,name,access_token", "limit": 100, "access_token": ut}
            if after: p["after"] = after
            try:
                js = graph("me/accounts", p)
            except Exception as e:
                log("me/accounts failed:", e); break
            accounts += js.get("data", [])
            after = (js.get("paging") or {}).get("cursors", {}).get("after")
            if not (js.get("paging") or {}).get("next"):
                break
    found = {}
    for lg, cfg in PAGES.items():
        acc = next((a for a in accounts if a["id"] == ids.get(lg)), None) or \
              next((a for a in accounts if a["name"].strip().lower() in [n.lower() for n in cfg["names"]]), None)
        if acc:
            out[lg] = (acc["id"], acc["access_token"]); found[lg] = acc["id"]
    if "eng.1" not in out and os.environ.get("FB_PAGE_TOKEN_NBA") and os.environ.get("FB_PAGE_ID_NBA"):
        out["eng.1"] = (os.environ["FB_PAGE_ID_NBA"], os.environ["FB_PAGE_TOKEN_NBA"]); found["eng.1"] = os.environ["FB_PAGE_ID_NBA"]
    if found and any(ids.get(k) != v for k, v in found.items()):
        save_ids(found)
    _TOKENS = out
    return out


def save_ids(found):
    git("config", "user.name", "poster-bot"); git("config", "user.email", "poster-bot@users.noreply.github.com")
    for i in range(5):
        git("fetch", "-q", "origin", "main")
        try:
            cur = json.loads(git("show", "origin/main:" + IDS).stdout or "{}")
        except ValueError:
            cur = {}
        cur.update(found)
        json.dump(cur, open(IDS, "w"), indent=1, sort_keys=True)
        git("reset", "-q", "--mixed", "origin/main"); git("add", IDS); git("commit", "-qm", "league pages: page ids")
        if git("push", "-q", "origin", "HEAD:main").returncode == 0:
            return
        time.sleep(3)


def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True)


def done_keys():
    """Keys already posted, read from GitHub's latest main (another run may have posted a moment ago)."""
    git("fetch", "-q", "origin", "main")
    try:
        return set(json.loads(git("show", "origin/main:" + STATE).stdout or "{}").get("done", []))
    except ValueError:
        return set()


def mark(key):
    RP.push_files({STATE: {"done": [key]}}, f"league pages: {key}")


def publish(lg, key, pngs, cap, comments, dry):
    """Album (or single photo) + like + comments. Returns True when posted (or would be, in a dry run)."""
    os.makedirs("out", exist_ok=True)
    safe = key.replace(":", "_").replace("/", "_")
    for i, p in enumerate(pngs):
        open(f"out/{safe}_{i + 1}.png", "wb").write(p)
    open(f"out/{safe}.txt", "w").write(cap + "\n\n---\n" + "\n".join(comments))
    log(f"[{lg}] {key}: {len(pngs)} picture(s)\n{cap}\n  comments: {comments}")
    if dry:
        return True
    tok = page_tokens().get(lg)
    if not tok:
        log(f"[{lg}] no Facebook access for this Page yet - skipped"); return False
    if key in done_keys():
        log(f"[{lg}] {key} already posted - skipped"); return False
    page, token = tok
    import cups
    for attempt in range(3):
        try:
            if len(pngs) == 1:
                res = sp.fb_post_photo(page, token, pngs[0], cap)
            else:
                res = cups.fb_post_album(page, token, pngs, cap)
            break
        except Exception as e:
            log(f"[{lg}] post failed ({e}), retry {attempt + 1}")
            time.sleep(20)
            if key in done_keys():
                return False
    else:
        return False
    pid = res.get("post_id") or res.get("id")
    log(f"[{lg}] posted {pid}")
    mark(key)
    time.sleep(8)
    try:
        sp.fb_like(pid, token)
    except Exception as e:
        log(f"[{lg}] like failed: {e}")
    for c in comments:
        time.sleep(random.randint(25, 60))
        try:
            sp.fb_comment_text(pid, token, c)
        except Exception as e:
            log(f"[{lg}] comment failed: {e}")
    return True


# ------------------------------------------------------------------ data
def events(lg, days):
    out, seen = [], set()
    for d in days:
        try:
            js = sp.http_json(sp.ESPN_SB.format(lg=lg, d=d.strftime("%Y%m%d")), tries=2)
        except Exception as e:
            log(f"[{lg}] scoreboard {d:%Y%m%d}: {e}"); continue
        for ev in js.get("events", []):
            if ev["id"] not in seen:
                seen.add(ev["id"]); out.append(ev)
    return out


def kick(ev): return dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))


def status(ev):
    st = ev["competitions"][0]["status"]["type"]
    name = st.get("name", "")
    if "POSTPONED" in name or "CANCELED" in name or "ABANDONED" in name or "SUSPENDED" in name:
        return "off"
    if st.get("completed"):
        return "done"
    return st.get("state", "pre")


def table_rows(lg):
    rows = RP.table(lg)
    return rows


def short(lg, n): return RC.nice(lg, n)


def ranked(lg, ms, rows):
    pos = {r["tid"]: r["pos"] for r in rows}
    return sorted(ms, key=lambda m: pos.get(m["hid"], 30) + pos.get(m["aid"], 30))


def score_text(m): return f"{m['hs']}-{m['as_']}"


def result_line(lg, w, m):
    h, a = short(lg, m["home"]), short(lg, m["away"])
    return f"{h} {score_text(m)} {a}"


def table_line(lg, w, rows):
    t1, t2 = rows[0], rows[1]
    s = w["leader"].format(t=short(lg, t1["team"]), p=t1["pts"])
    g = t1["pts"] - t2["pts"]
    s += ", " + (w["gap"].format(g=g, t2=short(lg, t2["team"])) if g > 0 else w["level"].format(t2=short(lg, t2["team"])))
    return s


def headline(lg, w, m):
    h, a = short(lg, m["home"]), short(lg, m["away"])
    if m["hs"] == m["as_"]:
        return w["draw"].format(h=h, a=a)
    win, lose = (h, a) if m["hs"] > m["as_"] else (a, h)
    return w["win"].format(w=win, l=lose)


# ------------------------------------------------------------------ 1) results after each kick-off slot
def brand(lg):
    FX.BRAND = ST.BRAND = FOLLOW[PAGES[lg]["lang"]]


def slot_posts(lg, now, dry, force):
    cfg = PAGES[lg]; w = T[cfg["lang"]]; brand(lg)
    evs = events(lg, [now - dt.timedelta(days=1), now])
    slots = {}
    for ev in evs:
        if status(ev) == "off":
            continue
        slots.setdefault(kick(ev), []).append(ev)
    done = done_keys()
    for t in sorted(slots):
        group = slots[t]
        key = f"slot:{lg}:{t:%Y%m%dT%H%M}"
        if key in done:
            continue
        if any(status(e) != "done" for e in group):
            continue
        age = now - t
        if not force and age > dt.timedelta(hours=8):   # older games (before this went live) are never posted late
            continue
        # ESPN's table can lag a few minutes behind the final whistle: post from 2 h 05 min after kick-off
        if not force and age < dt.timedelta(minutes=125):
            continue
        ms = [RP.match_info(lg, e) for e in group]
        rows = table_rows(lg)
        ms = ranked(lg, ms, rows)
        mw = None
        try:
            prog = FX.progress_round(lg, now)
            mw = FX.matchweek(lg, prog, progress=True) if prog else None
        except Exception as e:
            log(f"[{lg}] matchweek scoreboard failed: {e}"); prog = []
        pngs = []
        for m in ms[:4]:
            try:
                pngs.append(sp.to_png(RC.render_card("is", lg, m, rows, sp.fetch_logo, matchweek=mw)))
            except Exception as e:
                log(f"[{lg}] card failed {m['home']} - {m['away']}: {e}")
        if prog and any(p.get("score") for p in prog):
            try:
                pngs.append(sp.to_png(FX.render(lg, prog, mw, progress=True)))
            except Exception as e:
                log(f"[{lg}] scoreboard picture failed: {e}")
        if not pngs:
            continue
        top = ms[0]
        lines = [f"⚽ {w['ft']} | {headline(lg, w, top)}", "", f"{short(lg, top['home'])} {score_text(top)} {short(lg, top['away'])}"]
        gl = [g for g in top.get("hgoals", [])] + [g for g in top.get("agoals", [])]
        if gl:
            lines.append("⚽ " + " • ".join(gl[:6]))
        if len(ms) > 1:
            lines += ["", f"📋 {w['results']}:"] + [result_line(lg, w, m) for m in ms[1:]]
        lines += ["", "📊 " + table_line(lg, w, rows)]
        if mw:
            lines.append(f"🗓️ {w['sofar'].format(mw=mw)}: " + f"{sum(1 for p in prog if p.get('score'))}/{len(prog)}")
        lines += ["", cfg["tags"]]
        cap = "\n".join(lines)
        win = short(lg, top["home"]) if top["hs"] >= top["as_"] else short(lg, top["away"])
        c1 = random.choice(w["q_res"]).format(h=short(lg, top["home"]), a=short(lg, top["away"]), s=score_text(top), w=win)
        c2 = random.choice(w["q_tab"]).format(t=short(lg, rows[0]["team"]), t2=short(lg, rows[1]["team"]), p=rows[0]["pts"])
        publish(lg, key, pngs, cap, [c1, c2], dry)


# ------------------------------------------------------------------ 2) matchweek preview
def preview_post(lg, now, dry, force):
    cfg = PAGES[lg]; w = T[cfg["lang"]]; brand(lg)
    ms = FX.fixtures(lg, now)
    if not ms:
        return
    first = ms[0]["t"]
    if not force and not (dt.timedelta(0) <= first - now <= dt.timedelta(hours=24)):
        return
    # the previous matchweek must be over (no game of this list started already is guaranteed by fixtures())
    mw = FX.matchweek(lg, ms)
    # only a NEW matchweek: if several clubs have already played their game of this matchweek, the games left are
    # the tail of a round in progress (e.g. one Monday game) - no preview for those
    if mw:
        played = sum(1 for r in table_rows(lg) if r["mp"] >= mw)
        if played >= 4:
            return
    key = f"preview:{lg}:{mw or first.strftime('%Y%m%d')}"
    if key in done_keys():
        return
    img = FX.render(lg, ms, mw)
    tz = ZoneInfo(cfg["tz"])
    bm = FX.big_match(lg, ms)
    head = w["fix"].format(mw=mw) if mw else w["fix0"]
    days = {}
    for m in ms:
        days.setdefault(m["t"].astimezone(tz).strftime("%d.%m"), []).append(m)
    lines = [f"📅 {head}", ""]
    for d, dm in days.items():
        lines.append(f"🗓️ {d}")
        lines += [f"{m['t'].astimezone(tz):%H:%M}  {m['h']} - {m['a']}" for m in dm]
        lines.append("")
    lines += [f"🔥 {w['gotw']}: {bm['h']} - {bm['a']}", f"🕒 {w['times'].format(z=ZONE[cfg['lang']])}", "", cfg["tags"]]
    c1 = random.choice(w["q_fix"]).format(h=bm["h"], a=bm["a"])
    other = ms[1] if len(ms) > 1 and ms[0] is bm else ms[0]
    c2 = random.choice(w["q_fix2"]).format(h=other["h"], a=other["a"])
    publish(lg, key, [sp.to_png(img)], "\n".join(lines), [c1, c2], dry)


# ------------------------------------------------------------------ 3) Champions League table
def ucl_posts(now, leagues, dry, force):
    if now >= FX.KO_FROM and not force:       # knockout rounds: no table any more
        return
    evs = events(UCL, [now - dt.timedelta(days=1), now])
    by_day = {}
    for ev in evs:
        by_day.setdefault(kick(ev).astimezone(ZoneInfo("Europe/Paris")).date(), []).append(ev)
    if not by_day:
        return
    day = max(by_day)
    group = [e for e in by_day[day] if status(e) != "off"]
    if not group or any(status(e) != "done" for e in group):
        return
    last = max(kick(e) for e in group)
    if not force and now - last > dt.timedelta(hours=14):
        return
    import cups
    item = None
    done = done_keys()
    for lg in leagues:
        key = f"ucl:{lg}:{day:%Y%m%d}"
        if key in done:
            continue
        try:
            ids = {r["tid"] for r in table_rows(lg)}
        except Exception as e:
            log(f"[{lg}] table failed: {e}"); continue
        mine = []
        for e in group:
            c = e["competitions"][0]["competitors"]
            if any(str(x["team"]["id"]) in ids for x in c):
                h = next(x for x in c if x["homeAway"] == "home"); a = next(x for x in c if x["homeAway"] == "away")
                mine.append(f"{h['team']['shortDisplayName']} {h.get('score', '?')}-{a.get('score', '?')} {a['team']['shortDisplayName']}")
        if not mine:
            continue
        if item is None:
            ST.BRAND = "CHAMPIONS LEAGUE TABLE"; FX.BRAND = ST.BRAND
            item = cups.build(UCL, now, hours=30)
            pics = list(item["pngs"]) + ([sp.to_png(item["rest"])] if item.get("rest") is not None else [])
        cfg = PAGES[lg]; w = T[cfg["lang"]]
        cap = "\n".join([f"🏆 {w['ucl']}", "", f"⚽ {w['uclres'].format(lg=cfg['league'])}:"] + mine +
                        ["", "#ChampionsLeague #UCL " + cfg["tags"].split()[0]])
        c1 = random.choice(w["q_ucl"]).format(lg=cfg["league"])
        c2 = random.choice(w["q_ucl2"])
        publish(lg, key, pics, cap, [c1, c2], dry)


# ------------------------------------------------------------------ old content
def wipe(dry, once=False):
    """Delete the Page's own posts made before WIPE_BEFORE. once=True: each Page only the first time (state key)."""
    toks = page_tokens()
    done = done_keys() if once else set()
    for lg, (page, token) in toks.items():
        if once and f"wipe:{lg}" in done:
            continue
        n = 0
        for edge in ("feed", "published_posts"):
            url_p = {"fields": "id,created_time,from", "limit": 100, "access_token": token}
            for _ in range(40):
                try:
                    js = graph(f"{page}/{edge}", url_p)
                except Exception as e:
                    log(f"[{lg}] list {edge} failed: {e}"); break
                posts = [p for p in js.get("data", []) if p.get("created_time", "") < WIPE_BEFORE
                         and (p.get("from") or {}).get("id", page) == page]
                for p in posts:
                    if dry:
                        n += 1; continue
                    try:
                        graph(p["id"], {"access_token": token}, method="DELETE"); n += 1
                    except Exception as e:
                        log(f"[{lg}] delete {p['id']} failed: {e}")
                    time.sleep(0.4)
                nxt = (js.get("paging") or {}).get("cursors", {}).get("after")
                if not js.get("data") or not nxt:
                    break
                if dry:
                    url_p["after"] = nxt
        log(f"[{lg}] old posts {'found' if dry else 'deleted'}: {n}")
        if once and not dry:
            mark(f"wipe:{lg}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tick", "wipe", "pages"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="ignore time windows (test)")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    leagues = [x for x in (a.only.split(",") if a.only else PAGES) if x in PAGES]
    now = NOW()
    if a.cmd == "pages":
        toks = page_tokens()
        for lg in PAGES:
            log(lg, "OK " + toks[lg][0] if lg in toks else "NOT FOUND")
        return
    if a.cmd == "wipe":
        return wipe(a.dry_run)
    if not a.dry_run:
        try:
            wipe(False, once=True)   # old content of each Page, the first time its token works
        except Exception as e:
            log(f"wipe error: {e}")
    for lg in leagues:
        for fn in (slot_posts, preview_post):
            try:
                fn(lg, now, a.dry_run, a.force)
            except Exception as e:
                log(f"[{lg}] {fn.__name__} error: {e}")
    try:
        ucl_posts(now, leagues, a.dry_run, a.force)
    except Exception as e:
        log(f"ucl error: {e}")


if __name__ == "__main__":
    main()
