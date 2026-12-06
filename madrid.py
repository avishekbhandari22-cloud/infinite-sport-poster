"""One-off (6 Dec 2026): if Real Madrid beat Athletic, post Amisha's Mbappe picture with the real score and table.

python madrid.py [--dry-run] [--test]   (polls ESPN until the match is over, up to ~5 h)
"""
import argparse, datetime as dt, glob, os, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFilter
import standings_post as sp
from stadium import F

DONE = "state/madrid_done.txt"


def template():
    subprocess.run(["git", "pull", "-q"], capture_output=True)
    f = sorted(glob.glob("assets/*.png") + glob.glob("assets/*.jpg"))
    return f[0] if f else None


def lerp_fill(im, box):
    """Repaint a box by blending its left and right edge colours row by row (keeps the background gradient)."""
    x0, y0, x1, y1 = box; px = im.load()
    for y in range(y0, y1):
        a, b = px[x0 - 1, y], px[x1, y]
        for x in range(x0, x1):
            k = (x - x0) / max(1, x1 - x0)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def vfill(im, box):
    """Repaint a box by blending its top and bottom edge colours column by column, then soften it (photo background)."""
    x0, y0, x1, y1 = box; px = im.load()
    for x in range(x0, x1):
        a, b = px[x, y0 - 1], px[x, y1]
        for y in range(y0, y1):
            k = (y - y0) / max(1, y1 - y0)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
    reg = im.crop(box).filter(ImageFilter.GaussianBlur(6)); im.paste(reg, box[:2])


def centre(d, cx, cy, txt, font, fill, shadow=None):
    if shadow:
        d.text((cx + 4, cy + 5), txt, font=font, fill=shadow, anchor="mm")
    d.text((cx, cy), txt, font=font, fill=fill, anchor="mm")


def render(rm, ath, barca, madrid):
    im = Image.open(template()).convert("RGB"); d = ImageDraw.Draw(im)
    vfill(im, (762, 306, 968, 418)); d = ImageDraw.Draw(im)                       # score
    centre(d, 865, 360, f"{rm} - {ath}", F("ExtraBold", 132), (255, 255, 255), shadow=(10, 15, 40))
    cols = [(535, 622, "mp"), (636, 726, "w"), (740, 822, "l"), (836, 952, "gd")]  # table cells (x0, x1, field)
    for (ry0, ry1, cy, row) in ((736, 812, 775, barca), (830, 904, 866, madrid)):
        for x0, x1, key in cols:
            lerp_fill(im, (x0, ry0, x1, ry1))
        d = ImageDraw.Draw(im)
        for x0, x1, key in cols:
            v = row[key]; t = (f"+{v}" if v > 0 else str(v)) if key == "gd" else str(v)
            centre(d, (x0 + x1) // 2, cy, t, F("Bold", 56), (18, 20, 34))
        lerp_fill(im, (968, ry0 + 4, 1074, ry1 - 4)); d = ImageDraw.Draw(im)       # points box
        centre(d, 1021, cy, str(row["pts"]), F("ExtraBold", 74), (255, 255, 255))
    gap = barca["pts"] - madrid["pts"]
    lerp_fill(im, (372, 1212, 468, 1334)); d = ImageDraw.Draw(im)                 # "6" in JUST 6 POINTS BEHIND
    centre(d, 420, 1268, str(gap), F("ExtraBold", 118), (210, 20, 20))
    return im, gap


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        b = dict(mp=16, w=15, l=1, gd=44, pts=45); m = dict(mp=16, w=14, l=3, gd=31, pts=42)
        render(2, 1, b, m)[0].save("out_madrid_test.png"); return
    subprocess.run(["git", "pull", "-q"], capture_output=True)
    if os.path.exists(DONE):
        print("already posted"); return
    for _ in range(40):  # every 8 min for up to ~5 h
        ev = None
        for day in ("20261206", "20261207"):
            for e in sp.http_json(sp.ESPN_SB.format(lg="esp.1", d=day)).get("events", []):
                names = " ".join(c["team"].get("displayName", "") for c in e["competitions"][0]["competitors"])
                if "Real Madrid" in names and "Athletic" in names:
                    ev = e
        if ev is None:
            print("match not found"); return
        c = ev["competitions"][0]; state = c["status"]["type"]["state"]
        if state == "post":
            break
        print(f"{dt.datetime.utcnow():%H:%M} UTC: match state {state}, waiting"); time.sleep(480)
    else:
        print("match did not finish in time"); return
    sc = {("rm" if "Real Madrid" in x["team"].get("displayName", "") else "ath"): int(x.get("score", 0)) for x in c["competitors"]}
    print(f"Real Madrid {sc['rm']} - {sc['ath']} Athletic")
    if sc["rm"] <= sc["ath"]:
        print("Real Madrid did not win - nothing posted (as asked)"); return
    time.sleep(600)  # let ESPN update the table
    for _ in range(30):  # the picture must be in assets/ (Amisha uploads it); wait up to ~1 h for it
        if template():
            break
        print("waiting for the picture in assets/"); time.sleep(120)
    else:
        print("no picture uploaded - nothing posted"); return
    rows = sp.parse_standings(sp.http_json(sp.ESPN.format(lg="esp.1")))[0]["rows"]
    pick = lambda n: next(r for r in rows if n in (r.get("full") or "") or n == r.get("team"))
    barca, madrid = pick("Barcelona"), pick("Real Madrid")
    im, gap = render(sc["rm"], sc["ath"], barca, madrid)
    if gap <= 0:
        print(f"Madrid are not behind any more (gap {gap}) - headline would be wrong, nothing posted"); return
    os.makedirs("out", exist_ok=True); im.save("out/madrid.png")
    cap = (f"⚪ FULL TIME: Real Madrid {sc['rm']}-{sc['ath']} Athletic Club\n\n"
           f"Madrid now {gap} point{'s' if gap != 1 else ''} behind leaders Barcelona "
           f"({madrid['pts']} vs {barca['pts']}).\n\nCan Real Madrid catch Barcelona? 👇\n#RealMadrid #LaLiga #InfiniteSport")
    print(cap)
    if a.dry_run:
        return
    res = sp.fb_post_photo(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"], sp.to_png(im), cap)
    pid = res.get("post_id") or res.get("id"); print("posted", pid)
    open(DONE, "w").write(f"{pid}\n")
    try: sp.fb_comment_text(pid, os.environ["FB_PAGE_TOKEN"], f"⚪ Real Madrid {sc['rm']}-{sc['ath']} Athletic: ¿Puede el Madrid alcanzar al Barça? 👇")
    except Exception as e: print("comment failed", e, file=sys.stderr)


if __name__ == "__main__":
    main()
