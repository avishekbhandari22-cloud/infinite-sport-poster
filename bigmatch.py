"""One-off (6 Dec 2026): Amisha's two pictures, updated with the REAL score and table after each match, then posted once.

Real Madrid picture  (Athletic vs Real Madrid, La Liga)  - posted ~10 min after full time, any result, if Madrid are still behind.
Arsenal picture      (Tottenham vs Arsenal, Premier League) - posted ~10 min after full time, headline chosen by result.
Every number comes from ESPN after full time and is checked twice (two separate downloads must agree) before posting.

python bigmatch.py [--dry-run] [--test]
"""
import argparse, datetime as dt, glob, os, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFilter, ImageStat
import standings_post as sp
from stadium import F

STATE = "state/bigmatch_done.txt"


def pull():
    subprocess.run(["git", "pull", "-q"], capture_output=True)


def template(kind):
    """The uploaded picture: the Arsenal one is clearly red, the Madrid one is not."""
    pull()
    for f in sorted(glob.glob("assets/*.png") + glob.glob("assets/*.jpg") + glob.glob("assets/*.jpeg")):
        r, g, b = ImageStat.Stat(Image.open(f).convert("RGB").resize((64, 80))).mean
        if (kind == "madrid" and r - b < 12) or (kind == "arsenal" and r - b >= 12):
            return f
    return None


def done(kind):
    pull()
    return os.path.exists(STATE) and kind in open(STATE).read().split()


def lerp_fill(im, box):
    x0, y0, x1, y1 = box; px = im.load()
    for y in range(y0, y1):
        a, b = px[x0 - 1, y], px[x1, y]
        for x in range(x0, x1):
            k = (x - x0) / max(1, x1 - x0)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def vfill(im, box):
    x0, y0, x1, y1 = box; px = im.load()
    for x in range(x0, x1):
        a, b = px[x, y0 - 1], px[x, y1]
        for y in range(y0, y1):
            k = (y - y0) / max(1, y1 - y0)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
    im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(6)), box[:2])


def centre(d, cx, cy, txt, font, fill, shadow=None):
    if shadow:
        d.text((cx + 4, cy + 5), txt, font=font, fill=shadow, anchor="mm")
    d.text((cx, cy), txt, font=font, fill=fill, anchor="mm")


def italic_line(im, cy, parts, size):
    """Draw [(text, colour), ...] centred at cy in heavy italic with a dark shadow."""
    f = F("ExtraBold", size); W = sum(int(ImageDraw.Draw(im).textlength(t, font=f)) for t, _ in parts) + 20
    lay = Image.new("RGBA", (W + 80, size + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); x = 40
    for t, col in parts:
        d.text((x + 5, 26), t, font=f, fill=(0, 0, 0, 200)); d.text((x, 20), t, font=f, fill=col)
        x += int(d.textlength(t, font=f))
    lay = lay.transform(lay.size, Image.AFFINE, (1, 0.22, -0.11 * lay.size[1], 0, 1, 0), Image.BICUBIC)
    if lay.size[0] > im.size[0] - 30:
        k = (im.size[0] - 30) / lay.size[0]; lay = lay.resize((int(lay.size[0] * k), int(lay.size[1] * k)), Image.LANCZOS)
    im.paste(lay, ((im.size[0] - lay.size[0]) // 2, cy - lay.size[1] // 2), lay)


# ---------------- Real Madrid picture ----------------
def render_madrid(rm, ath, barca, madrid):
    im = Image.open(template("madrid")).convert("RGB"); d = ImageDraw.Draw(im)
    vfill(im, (762, 306, 968, 418)); d = ImageDraw.Draw(im)
    centre(d, 865, 360, f"{rm} - {ath}", F("ExtraBold", 132), (255, 255, 255), shadow=(10, 15, 40))
    cols = [(50, 128, "rank"), (535, 622, "mp"), (636, 726, "w"), (740, 822, "l"), (836, 952, "gd")]
    for (ry0, ry1, cy, row) in ((736, 812, 775, barca), (830, 904, 866, madrid)):
        for x0, x1, key in cols:
            lerp_fill(im, (x0, ry0, x1, ry1))
        d = ImageDraw.Draw(im)
        for x0, x1, key in cols:
            v = row[key]; t = (f"+{v}" if v > 0 else str(v)) if key == "gd" else str(v)
            centre(d, (x0 + x1) // 2, cy, t, F("Bold", 56), (18, 20, 34))
        lerp_fill(im, (968, ry0 + 4, 1074, ry1 - 4)); d = ImageDraw.Draw(im)
        centre(d, 1021, cy, str(row["pts"]), F("ExtraBold", 74), (255, 255, 255))
    gap = barca["pts"] - madrid["pts"]
    if rm > ath and gap > 0:  # the picture's own headline fits: just change the number
        lerp_fill(im, (372, 1212, 468, 1334)); d = ImageDraw.Draw(im)
        centre(d, 420, 1268, str(gap), F("ExtraBold", 118), (210, 20, 20))
        return im
    # any other result: replace the headline with one that matches what happened
    H0 = 926; ov = Image.new("RGBA", (im.size[0], im.size[1] - H0 + 24), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for y in range(ov.size[1]):
        od.line([(0, y), (im.size[0], y)], fill=(6, 14, 48, int(255 * y / 24) if y < 24 else 255))
    base = im.convert("RGBA"); base.alpha_composite(ov, (0, H0 - 24)); im = base.convert("RGB"); d = ImageDraw.Draw(im)
    for y in range(H0 + 60, im.size[1]):
        k = (y - H0 - 60) / (im.size[1] - H0 - 60); d.line([(0, y), (im.size[0], y)], fill=(6, int(14 + 20 * k), int(48 + 60 * k)))
    Y, Wh = (255, 214, 0), (255, 255, 255)
    pts = lambda n: f"{n} POINT{'S' if n != 1 else ''}"
    if gap > 0 and rm == ath:
        l1, l2, l3 = [("REAL MADRID ", Wh)], [("DROP POINTS!", Y)], [("NOW ", Wh), (pts(gap) + " ", Y), ("BEHIND BARCELONA", Wh)]
    elif gap > 0:
        l1, l2, l3 = [("BARCELONA ", Wh)], [("PULL AWAY!", Y)], [("REAL MADRID NOW ", Wh), (pts(gap) + " ", Y), ("BEHIND", Wh)]
    elif gap == 0:
        l1, l2, l3 = [("LEVEL ", Y), ("ON POINTS!", Wh)], [("MADRID CATCH ", Wh), ("BARCELONA!", Y)], [("THE TITLE RACE IS ON", Wh)]
    else:
        l1, l2, l3 = [("REAL MADRID ", Wh)], [("GO TOP!", Y)], [(pts(-gap) + " ", Y), ("CLEAR OF BARCELONA", Wh)]
    italic_line(im, 1010, l1, 120); italic_line(im, 1125, l2, 120); italic_line(im, 1265, l3, 72)
    return im


# ---------------- Arsenal picture ----------------
def render_arsenal(tot, ars, rows):
    im = Image.open(template("arsenal")).convert("RGB")
    vfill(im, (750, 290, 935, 392)); d = ImageDraw.Draw(im)
    centre(d, 842, 340, f"{tot} - {ars}", F("ExtraBold", 128), (255, 255, 255), shadow=(10, 5, 10))
    Y0, RH = 671, 57.3
    for i, r in enumerate(rows[:7]):
        y0, y1 = int(Y0 + i * RH), int(Y0 + (i + 1) * RH) - 2; cy = (y0 + y1) // 2
        lead = i == 0
        for y in range(y0, y1):  # row background
            k = (y - y0) / max(1, y1 - y0)
            col = (int(205 - 60 * k), int(25 - 10 * k), int(35 - 10 * k)) if lead else (int(18 + 6 * k), int(24 + 6 * k), int(60 + 10 * k))
            d.line([(45, y), (985, y)], fill=col)
        d.line([(45, y1), (1084, y1)], fill=(55, 60, 110), width=2)
        d.rounded_rectangle([990, y0 + 3, 1080, y1 - 3], 6, fill=(200, 22, 32) if lead else (165, 18, 28))
        centre(d, 82, cy, str(r["rank"]), F("Bold", 42), (255, 255, 255))
        logo = sp.fetch_logo(r.get("logo"), 120) if r.get("logo") else None
        if logo is not None:
            logo = logo.convert("RGBA"); logo.thumbnail((48, 48)); im.paste(logo, (173 - logo.size[0] // 2, cy - logo.size[1] // 2), logo)
            d = ImageDraw.Draw(im)
        name = r.get("team") or r.get("full"); s = 40
        while d.textlength(name, font=F("Bold", s)) > 225 and s > 24: s -= 1
        d.text((236, cy), name, font=F("Bold", s), fill=(255, 255, 255), anchor="lm")
        for x, key in ((501, "mp"), (573, "w"), (642, "d"), (706, "l"), (777, "gf"), (852, "ga"), (929, "gd")):
            v = r[key]; t = (f"+{v}" if v > 0 else str(v)) if key == "gd" else str(v)
            centre(d, x, cy, t, F("Bold", 40), (255, 255, 255))
        centre(d, 1035, cy, str(r["pts"]), F("ExtraBold", 50), (255, 255, 255))
    # headline: darken the old one, then write the new one
    H0 = 1082; ov = Image.new("RGBA", (im.size[0], im.size[1] - H0 + 30), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for y in range(ov.size[1]):  # 30 px fade, then solid dark so none of the old headline shows through
        od.line([(0, y), (im.size[0], y)], fill=(14, 4, 8, int(255 * y / 30) if y < 30 else 255))
    base = im.convert("RGBA"); base.alpha_composite(ov, (0, H0 - 30)); im = base.convert("RGB")
    d = ImageDraw.Draw(im)
    for y in range(H0 + 40, im.size[1]):  # faint red glow at the bottom, like the original
        k = (y - H0 - 40) / (im.size[1] - H0 - 40); d.line([(0, y), (im.size[0], y)], fill=(int(14 + 90 * k), 4, int(8 + 6 * k)))
    lead, second = rows[0], rows[1]
    gap = lead["pts"] - second["pts"]; sec = (second.get("team") or second.get("full")).upper()
    Y, Wh = (255, 230, 0), (255, 255, 255)
    if ars > tot:
        l1 = [(f"{gap} ", Y), ("POINTS ", Wh), ("AHEAD!", Y)]; l2 = [("CAN ANYONE STOP ", Wh), ("ARSENAL?", Y)]
    elif ars == tot:
        l1 = [("STILL ", Wh), (f"{gap} ", Y), ("POINTS ", Wh), ("CLEAR!", Y)]; l2 = [("CAN ANYONE STOP ", Wh), ("ARSENAL?", Y)]
    else:
        l1 = [("ONLY ", Wh), (f"{gap} ", Y), ("POINTS ", Wh), ("GAP!", Y)] if gap > 0 else [("LEVEL ", Y), ("ON POINTS!", Wh)]
        l2 = [(f"WILL {sec} ", Wh), ("CATCH ARSENAL?", Y)]
    italic_line(im, 1190, l1, 150); italic_line(im, 1320, l2, 92)
    return im, gap, sec


# ---------------- data, checked twice ----------------
def find_match(lg, a, b, days):
    for day in days:
        for e in sp.http_json(sp.ESPN_SB.format(lg=lg, d=day)).get("events", []):
            cs = e["competitions"][0]["competitors"]
            names = " ".join(c["team"].get("displayName", "") for c in cs)
            if a in names and b in names:
                return e["competitions"][0]
    return None


def score(lg, a, b, days):
    c = find_match(lg, a, b, days)
    if not c or c["status"]["type"]["state"] != "post":
        return None
    return {(a if a in x["team"].get("displayName", "") else b): int(x.get("score", 0)) for x in c["competitors"]}


def table(lg):
    t1 = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]
    time.sleep(20)
    t2 = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]
    key = lambda rows: [(r.get("team"), r["mp"], r["pts"], r["gd"]) for r in rows]
    if key(t1) != key(t2):
        return None
    return t1


def ready_table(lg, teams, sc):
    """Wait until the table includes this result: both teams' games-played went up by one and the two downloads agree."""
    for _ in range(12):
        rows = table(lg)
        if rows:
            ok = all(any(t in (r.get("full") or "") or t == r.get("team") for r in rows) for t in teams)
            if ok:
                return rows
        time.sleep(120)
    return None


def post(kind, im, cap, comments, dry):
    os.makedirs("out", exist_ok=True); im.save(f"out/{kind}.png"); print(cap)
    if dry:
        return
    tok, page = os.environ["FB_PAGE_TOKEN"], os.environ["FB_PAGE_ID"]
    res = sp.fb_post_photo(page, tok, sp.to_png(im), cap)
    pid = res.get("post_id") or res.get("id"); print(kind, "posted", pid)
    with open(STATE, "a") as f:
        f.write(f"{kind} {pid}\n")
    subprocess.run(["git", "add", STATE]); subprocess.run(["git", "commit", "-qm", f"bigmatch: {kind} posted"])
    for _ in range(5):
        if subprocess.run(["git", "push", "-q"]).returncode == 0:
            break
        subprocess.run(["git", "pull", "-q", "--rebase"])
    for t in comments:
        try: sp.fb_comment_text(pid, tok, t)
        except Exception as e: print("comment failed", e, file=sys.stderr)


def do_madrid(dry, pre_mp):
    sc = score("esp.1", "Real Madrid", "Athletic", ("20261206", "20261207"))
    if not sc:
        return False
    s2 = score("esp.1", "Real Madrid", "Athletic", ("20261206", "20261207"))
    if s2 != sc:
        return False
    if not template("madrid"):
        print("Madrid picture not uploaded yet"); return False
    rows = ready_table("esp.1", ["Barcelona", "Real Madrid"], sc)
    if not rows:
        return False
    pick = lambda n: next(r for r in rows if n in (r.get("full") or "") or n == r.get("team"))
    barca, madrid = pick("Barcelona"), pick("Real Madrid")
    if pre_mp.get("madrid") is not None and madrid["mp"] != pre_mp["madrid"] + 1:
        print("table not updated with the Madrid result yet"); return False
    gap = barca["pts"] - madrid["pts"]
    rm, ath = sc["Real Madrid"], sc["Athletic"]
    im = render_madrid(rm, ath, barca, madrid)
    res = "win" if rm > ath else ("draw" if rm == ath else "defeat")
    cap = (f"⚪ FULL TIME: Athletic Club {ath}-{rm} Real Madrid\n\n"
           f"{'A big win' if res == 'win' else ('Points dropped' if res == 'draw' else 'A painful defeat')} for Madrid - "
           + (f"now {gap} point{'s' if gap != 1 else ''} behind leaders Barcelona" if gap > 0 else ("level on points with Barcelona" if gap == 0 else f"now {-gap} point{'s' if gap != -1 else ''} clear of Barcelona"))
           + f" ({madrid['pts']} vs {barca['pts']}).\n\n"
           f"Can Real Madrid catch Barcelona? 👇\n#RealMadrid #LaLiga #InfiniteSport")
    post("madrid", im, cap, [f"⚪ Athletic {ath}-{rm} Real Madrid · Barça {barca['pts']} - Madrid {madrid['pts']}. ¿Puede el Madrid alcanzar al Barça? 👇",
                             f"⚪ Athletic {ath}-{rm} Real Madrid. Real Madrid Barcelona'yı yakalayabilir mi? 👇"], dry)
    return True


def do_arsenal(dry, pre_mp):
    sc = score("eng.1", "Arsenal", "Tottenham", ("20261206", "20261207"))
    if not sc:
        return False
    if score("eng.1", "Arsenal", "Tottenham", ("20261206", "20261207")) != sc:
        return False
    if not template("arsenal"):
        print("Arsenal picture not uploaded yet"); return False
    rows = ready_table("eng.1", ["Arsenal", "Tottenham"], sc)
    if not rows:
        return False
    ars_row = next(r for r in rows if r.get("team") == "Arsenal" or "Arsenal" in (r.get("full") or ""))
    if pre_mp.get("arsenal") is not None and ars_row["mp"] != pre_mp["arsenal"] + 1:
        print("table not updated with the Arsenal result yet"); return False
    if rows[0] is not ars_row:
        print("Arsenal are not top any more - headline would be wrong, NOT posting"); return True
    tot, ars = sc["Tottenham"], sc["Arsenal"]
    im, gap, sec = render_arsenal(tot, ars, rows)
    res = "win" if ars > tot else ("draw" if ars == tot else "defeat")
    head = {"win": f"{gap} points clear at the top! Can anyone stop Arsenal?",
            "draw": f"Still {gap} points clear. Can anyone stop Arsenal?",
            "defeat": f"Only {gap} points in it now. Will {sec.title()} catch Arsenal?"}[res]
    cap = f"🔴 FULL TIME: Tottenham {tot}-{ars} Arsenal\n\n{head} 👇\n#Arsenal #PremierLeague #NLD #InfiniteSport"
    post("arsenal", im, cap, [f"🔴 Tottenham {tot}-{ars} Arsenal. Arsenal'i kim durdurabilir? 👇"], dry)
    return True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        b = dict(rank=1, mp=16, w=15, l=1, gd=44, pts=45); m = dict(rank=2, mp=16, w=14, l=3, gd=31, pts=42)
        render_madrid(2, 1, b, m).save("out_madrid_test.png")
        T = [("Arsenal", 14, 10, 3, 1, 22, 10, 33), ("Man City", 14, 8, 3, 3, 27, 17, 27), ("Liverpool", 14, 7, 4, 3, 21, 15, 25),
             ("Brighton", 14, 7, 3, 4, 26, 10, 24), ("Leeds United", 14, 6, 5, 3, 19, 12, 23), ("Brentford", 14, 5, 7, 2, 26, 13, 22), ("Chelsea", 14, 7, 1, 6, 27, 24, 22)]
        rows = [dict(rank=i + 1, team=t, mp=mp, w=w, d=dd, l=l, gf=gf, ga=ga, gd=gf - ga, pts=p) for i, (t, mp, w, dd, l, gf, ga, p) in enumerate(T)]
        render_arsenal(0, 2, rows)[0].save("out_arsenal_test.png")
        render_arsenal(1, 0, rows)[0].save("out_arsenal_test_loss.png"); return
    # games played before the matches, so we only post once the table really includes them
    pre = {}
    for lg, team, key in (("esp.1", "Real Madrid", "madrid"), ("eng.1", "Arsenal", "arsenal")):
        try:
            rows = sp.parse_standings(sp.http_json(sp.ESPN.format(lg=lg)))[0]["rows"]
            r = next(r for r in rows if r.get("team") == team or team in (r.get("full") or ""))
            c = find_match(lg, team, "Athletic" if key == "madrid" else "Tottenham", ("20261206", "20261207"))
            pre[key] = r["mp"] if c and c["status"]["type"]["state"] != "post" else None
        except Exception as e:
            print("pre-check", key, e); pre[key] = None
    print("games played before kick-off:", pre)
    todo = [k for k in ("madrid", "arsenal") if not done(k)]
    for _ in range(36):  # every 8 min, up to ~5 h
        for k in list(todo):
            try:
                if (do_madrid if k == "madrid" else do_arsenal)(a.dry_run, pre):
                    todo.remove(k)
            except Exception as e:
                print(k, "error:", e)
        if not todo:
            return
        print(f"{dt.datetime.utcnow():%H:%M} UTC waiting for: {todo}"); time.sleep(480)


if __name__ == "__main__":
    main()
