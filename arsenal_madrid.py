"""One-off (7 Dec 2026): schedule the Arsenal vs Real Madrid picture on the Page for 22:00 Nepal time (16:15 UTC) with Facebook's own scheduler.
Picture: assets/arsenal_madrid.png (uploaded by Amisha). Records itself in state/arsenal_madrid_done.txt so it can never be scheduled twice."""
import glob, json, os, sys, time, urllib.request, urllib.parse
import standings_post as sp

AT = 1796660100  # 2026-12-07 16:15:00 UTC = 22:00 Nepal
CAP = ("\U0001F525 Arsenal vs Real Madrid - who wins this giant clash? \U0001F3C6\n\n"
       "Champions League league phase, Matchday 6 at the Emirates Stadium.\n"
       "\U0001F4C5 Wednesday 9 December | 8:00 PM UK time (GMT)\n\n"
       "Drop your score prediction below \U0001F447\n"
       "#ChampionsLeague #UCL #Arsenal #RealMadrid #InfiniteSport")
if os.path.exists("state/arsenal_madrid_done.txt"):
    sys.exit("already scheduled - nothing done")
files = sorted(glob.glob("assets/arsenal_madrid*"))
if not files:
    sys.exit("picture not found in assets/ - upload it as assets/arsenal_madrid.png first")
png = open(files[0], "rb").read()
ct = "image/jpeg" if files[0].lower().endswith((".jpg", ".jpeg")) else "image/png"
if time.time() > AT - 600:
    sys.exit("less than 10 minutes to 22:00 Nepal - Facebook cannot schedule that close; post it directly instead")
page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
fields = {"message": CAP, "access_token": token, "published": "false", "scheduled_publish_time": str(AT)}
body, c = sp.multipart(fields, {"source": ("arsenal_madrid" + os.path.splitext(files[0])[1], png, ct)})
req = urllib.request.Request(f"{sp.GRAPH}/{page}/photos", data=body, headers={"Content-Type": c})
with urllib.request.urlopen(req, timeout=120) as r:
    res = json.load(r)
print("scheduled:", res)
os.makedirs("state", exist_ok=True)
open("state/arsenal_madrid_done.txt", "w").write(json.dumps(res) + "\n")
os.system('git config user.name poster-bot; git config user.email poster-bot@users.noreply.github.com; git add state/arsenal_madrid_done.txt && git commit -qm "scheduled: arsenal_madrid" && git push -q origin HEAD:main')
