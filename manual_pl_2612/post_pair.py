"""One-off (26 Dec 2026): post a ready-made picture on Infinite sport and/or Sports Premier,
then the page likes its own post and adds one comment. Usage: python post_pair.py is sp [--dry-run]"""
import json, os, sys, time, uuid, urllib.parse, urllib.request

G = "https://graph.facebook.com/v21.0"
D = os.path.dirname(os.path.abspath(__file__))
ENV = {"is": ("FB_PAGE_ID", "FB_PAGE_TOKEN"), "sp": ("FB_PAGE_ID_SP", "FB_PAGE_TOKEN_SP")}


def call(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode()[:300]}")


def page_key(page, tok):
    try:
        r = call(f"{G}/{page}?fields=access_token,name&access_token={tok}")
        print("page:", r.get("name"))
        return r.get("access_token") or tok
    except Exception as e:
        print("key swap skipped:", str(e)[:120]); return tok


def photo(page, tok, png, msg):
    b = uuid.uuid4().hex; parts = []
    for k, v in {"message": msg, "published": "true", "access_token": tok}.items():
        parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"post.png\"\r\nContent-Type: image/png\r\n\r\n".encode() + png + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    return call(f"{G}/{page}/photos", b"".join(parts), {"Content-Type": f"multipart/form-data; boundary={b}"})


def run(p, dry):
    idk, tk = ENV[p]
    page, tok = os.environ.get(idk), os.environ.get(tk)
    png = open(os.path.join(D, f"{p}.png"), "rb").read()
    cap = open(os.path.join(D, f"{p}_caption.txt"), encoding="utf-8").read().strip()
    com = open(os.path.join(D, "comment.txt"), encoding="utf-8").read().strip()
    print(f"[{p}] picture {len(png)} bytes, caption {len(cap)} chars")
    if not (page and tok):
        raise SystemExit(f"[{p}] {idk}/{tk} not set")
    tok = page_key(page, tok)
    if dry:
        print(f"[{p}] dry run, nothing posted"); return True
    r = photo(page, tok, png, cap)
    pid = r.get("post_id") or f"{page}_{r['id']}"
    print(f"[{p}] posted {pid}")
    time.sleep(5)
    try:
        chk = call(f"{G}/{pid}?fields=permalink_url,is_published,message&access_token={tok}")
        print(f"[{p}] live check: published={chk.get('is_published')} link={chk.get('permalink_url')} caption_ok={chk.get('message','').strip()==cap}")
    except Exception as e:
        print(f"[{p}] live check failed: {e}")
    ok = True
    try:
        call(f"{G}/{pid}/likes", urllib.parse.urlencode({"access_token": tok}).encode()); print(f"[{p}] liked")
    except Exception as e:
        print(f"[{p}] LIKE FAILED: {e}"); ok = False
    try:
        c = call(f"{G}/{pid}/comments", urllib.parse.urlencode({"message": com, "access_token": tok}).encode()); print(f"[{p}] comment posted {c.get('id')}")
    except Exception as e:
        print(f"[{p}] COMMENT FAILED: {e}"); ok = False
    return ok


if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    pages = [a for a in sys.argv[1:] if a in ENV]
    results = []
    for i, p in enumerate(pages):
        if i:
            time.sleep(20)
        results.append(run(p, dry))
    sys.exit(0 if all(results) else 1)
