"""1 Jan 2027 (Amisha: "delete them now"): deletes one post, the one-game Bundesliga preview, and nothing else."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
G = "https://graph.facebook.com/v21.0/"
def call(path, method=None, **q):
    d = urllib.parse.urlencode(q)
    try: return json.load(urllib.request.urlopen(urllib.request.Request(G + path, data=d.encode(), method=method) if method else G + path + "?" + d, timeout=40))
    except urllib.error.HTTPError as e:
        x = json.loads(e.read().decode("utf-8", "replace")).get("error", {}); return {"error": (x.get("code"), x.get("error_subcode"))}
e = os.environ.get; page, tok = e("FB_PAGE_ID_SP"), e("FB_PAGE_TOKEN_SP"); PID = "122113058685578339"
tok = call(page, fields="access_token", access_token=tok).get("access_token") or tok
pid = page + "_" + PID
p = call(pid, fields="id,message,created_time", access_token=tok)
m = p.get("message") or ""
if p.get("created_time", "")[:10] != "2027-01-01" or "Bundesliga" not in m or "1 games" not in m:
    print("Sports Premier: not the expected post, nothing deleted", p); sys.exit(1)
print("Sports Premier:", p["created_time"], m[:60].replace("\n", " "), "| delete:", call(pid, "DELETE", access_token=tok))
r = call(pid, fields="id", access_token=tok); print("after delete:", r)
sys.exit(0 if "error" in r else 1)
