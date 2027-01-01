"""1 Jan 2027: hides the broken Bundesliga preview (1 game of 9). Hiding can be undone on Facebook; nothing is deleted."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
G = "https://graph.facebook.com/v21.0/"
def call(path, post=False, **q):
    d = urllib.parse.urlencode(q)
    try: return json.load(urllib.request.urlopen(urllib.request.Request(G + path, data=d.encode()) if post else G + path + "?" + d, timeout=40))
    except urllib.error.HTTPError as e:
        x = json.loads(e.read().decode("utf-8", "replace")).get("error", {}); return {"error": (x.get("code"), x.get("error_subcode"))}
e = os.environ.get; PAGES = [("Infinite Sport", e("FB_PAGE_ID"), e("FB_PAGE_TOKEN")), ("Sports Premier", e("FB_PAGE_ID_SP"), e("FB_PAGE_TOKEN_SP"))]
bad = 0
for name, page, tok in PAGES:
    tok = call(page, fields="access_token", access_token=tok).get("access_token") or tok
    ps = [p for p in call(page + "/posts", fields="id,message,created_time", limit=15, access_token=tok).get("data", []) if p["created_time"][:10] == "2027-01-01" and "Bundesliga" in (p.get("message") or "") and "1 games" in p["message"]]
    print(name, "found", len(ps))
    for p in ps:
        print(" ", p["created_time"], p["message"][:60].replace("\n", " "), "| hide:", call(p["id"], True, is_hidden="true", access_token=tok))
        r = call(p["id"], fields="is_hidden", access_token=tok); print("  hidden now:", r.get("is_hidden", r)); bad += r.get("is_hidden") is not True
    bad += not ps
sys.exit(1 if bad else 0)
