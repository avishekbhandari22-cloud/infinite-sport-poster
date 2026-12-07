"""One-off (7 Dec 2026): schedule the Barcelona vs Man City picture on the Page for 20:00 Nepal time (14:15 UTC) with Facebook's own scheduler.
Picture: assets/barca_city.png (uploaded by Amisha). Records itself in state/barca_city_done.txt so it can never be scheduled twice."""
import glob, json, os, sys, time, urllib.request, urllib.parse
import standings_post as sp

AT = 1796652900  # 2026-12-07 14:15:00 UTC = 20:00 Nepal
CAP = ("\U0001F525 Barcelona vs Manchester City - who takes it? \U0001F3C6\n\n"
       "Champions League league phase, Matchday 6 at Spotify Camp Nou.\n"
       "\U0001F4C5 Tuesday 8 December | 8:00 PM UK time (GMT)\n\n"
       "Drop your score prediction below \U0001F447\n"
       "#ChampionsLeague #UCL #Barcelona #ManCity #InfiniteSport")
if os.path.exists("state/barca_city_done.txt"):
    sys.exit("already scheduled - nothing done")
files = sorted(glob.glob("assets/barca*")) or sorted(glob.glob("assets/*arc*city*"))
if not files:
    sys.exit("picture not found in assets/ - upload it as assets/barca_city.png first")
png = open(files[0], "rb").read()
ct = "image/jpeg" if files[0].lower().endswith((".jpg", ".jpeg")) else "image/png"
if time.time() > AT - 600:
    sys.exit("less than 10 minutes to 20:00 Nepal - Facebook cannot schedule that close; post it directly instead")
page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
fields = {"message": CAP, "access_token": token, "published": "false", "scheduled_publish_time": str(AT)}
body, c = sp.multipart(fields, {"source": ("barca_city" + os.path.splitext(files[0])[1], png, ct)})
req = urllib.request.Request(f"{sp.GRAPH}/{page}/photos", data=body, headers={"Content-Type": c})
with urllib.request.urlopen(req, timeout=120) as r:
    res = json.load(r)
print("scheduled:", res)
os.makedirs("state", exist_ok=True)
open("state/barca_city_done.txt", "w").write(json.dumps(res) + "\n")
os.system('git config user.name poster-bot; git config user.email poster-bot@users.noreply.github.com; git add state/barca_city_done.txt && git commit -qm "scheduled: barca_city" && git push -q origin HEAD:main')
