"""Post one ready-made picture to Infinite Sport with a caption, then like it and add comments.
Usage: python post_image.py <picture.png> <caption.txt> [comment.txt ...]"""
import os, sys
import standings_post as sp

img, cap = sys.argv[1], sys.argv[2]
page, token = os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]
res = sp.fb_post_photo(page, token, open(img, "rb").read(), open(cap, encoding="utf-8").read().strip())
pid = res.get("post_id") or res["id"]
print("posted", pid)
try:
    sp.fb_like(pid, token); print("liked")
except Exception as e:
    print("like failed:", e)
for c in sys.argv[3:]:
    try:
        sp.fb_comment_text(pid, token, open(c, encoding="utf-8").read().strip()); print("comment posted:", c)
    except Exception as e:
        print("comment failed:", e)
