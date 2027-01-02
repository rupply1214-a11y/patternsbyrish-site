"""Publish the Instagram post planned for today (India time).

Reads schedule.json, posts every planned post whose date is today (or the date given with --date)
and that is not yet in posted.json, using the Instagram Graph API (Facebook Login for Business),
and the same post on the Facebook Page (needs the pages_manage_posts permission on the token).

Needs two GitHub secrets:
  IG_USER_ID       the Instagram professional account id (a long number)
  IG_ACCESS_TOKEN  a Page access token that never expires (see README.md in this folder)

Images are read by Instagram from this public repository (raw.githubusercontent.com).
"""
import argparse
import datetime as dt
import json
import re
import os
import sys
import time
from zoneinfo import ZoneInfo

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://graph.facebook.com/v26.0"
REPO = os.environ.get("GITHUB_REPOSITORY", "rupply1214-a11y/patternsbyrish-site")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")


def load(name, default):
    try:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def api(method, path, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    r = requests.request(method, f"{API}/{path}", data=params if method == "POST" else None,
                         params=None if method == "POST" else params, timeout=60)
    try:
        body = r.json()
    except ValueError:
        body = {"error": {"message": r.text[:300]}}
    if r.status_code >= 400 or "error" in body:
        err = body.get("error", {})
        raise RuntimeError(f"Instagram said: {err.get('message', 'unknown error')} (code {err.get('code')}, {err.get('error_subcode', '')})")
    return body


# Facebook: no hashtags, no outside link in the post text (Facebook shows link posts to fewer people).
# Hashtags become a plain keyword line people search for; the shop link goes in the first comment.
KW_SKIP = {"memade", "isew", "sewist", "sewersofinstagram", "sewingreels", "asmr", "aesthetic", "satisfying",
           "oddlysatisfying", "satisfyingvideos", "fromscratch", "goldenhour", "beachvibes", "roadtrip", "space",
           "racecar", "monstertruck", "modeltrain", "tinypeople", "diorama", "pov", "unboxing"}
KW_WORDS = ["sewing", "pattern", "patterns", "pdf", "dress", "dresses", "making", "spring", "fashion", "summer", "winter",
            "top", "tops", "blouse", "for", "men", "mens", "wear", "plus", "size", "layering", "season", "plans", "humor",
            "vintage", "machine", "life", "love", "miniature", "world", "skirt", "diy", "pants", "trouser", "singer",
            "antique", "kids", "fun", "cottagecore", "jumpsuit", "one", "piece", "outfit", "wedding", "guest", "occasion",
            "new", "handmade", "wardrobe", "girls", "abaya", "modest", "hijab", "ramadan", "ren", "faire", "renaissance",
            "fabric", "slow", "sustainable", "christmas", "tailoring", "party", "holiday", "valentines", "date", "night",
            "tiny", "linen", "beginner", "hoodie", "cozy", "style", "living", "mistakes", "treadle", "cutting", "room",
            "process", "zipper", "denim", "jacket", "patchwork", "quilting", "toddler", "peter", "pan", "collar", "twirl",
            "circle", "shorts", "pajama", "pajamas", "sleepwear", "year", "student", "design", "school", "tools", "fashionschool",
            "unboxing", "dressmaking", "menswear", "pantspattern"]

def _split(tag):
    t = tag.lower(); out = []; i = 0
    while i < len(t):
        for w in sorted(KW_WORDS, key=len, reverse=True):
            if t.startswith(w, i):
                out.append(w); i += len(w); break
        else:
            return None
    return " ".join(out)


def fb_text(caption, drop_hook=False):
    """Facebook version of a caption: no hashtags, no links; hashtags turned into a keyword line.
    drop_hook: leave out the first (seasonal, reused) hook line, so every Facebook photo post opens with its own
    product sentence; Facebook shows repeated, templated posts to fewer people."""
    tags = re.findall(r"#(\w+)", caption)
    body = re.sub(r"#\w+", "", caption)
    if drop_hook:
        parts = body.strip().split("\n\n", 1)
        if len(parts) == 2 and len(parts[0]) < 90:
            body = parts[1]
    lines = [l.rstrip() for l in body.splitlines()]
    lines = [l for l in lines if not re.search(r"https?://|etsy\.com", l)]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    kws = []
    for t in tags:
        if t.lower() in KW_SKIP or re.search(r"\d", t):
            continue
        k = _split(t)
        if k and k not in kws:
            kws.append(k)
    if "pdf sewing pattern" not in kws:
        kws.append("pdf sewing pattern")
    text += "\n\n🔎 Find it on Etsy: search PatternsByRish"
    if kws:
        text += "\n\n" + ", ".join(kws[:10])
    return text


def link_of(caption):
    m = re.search(r"https?://\S+", caption)
    return m.group(0) if m else "https://patternsbyrish.etsy.com"


def fb_comment_link(obj_id, caption):
    """Put the shop link as the first comment. Never fails the run."""
    try:
        api("POST", f"{obj_id}/comments", message=f"🛒 Get the PDF sewing pattern here: {link_of(caption)}")
        print(f"Added the shop link as the first comment on {obj_id}.")
    except Exception as e:
        print(f"Could not add the link comment on {obj_id}: {e}")


START_DATE = "2026-11-16"  # automatic posting starts on this day (India time)
FB_PAGE_ID = os.environ.get("FB_PAGE_ID") or "1331685616683803"  # Facebook Page "Patterns by Rish"


def check():
    me = api("GET", os.environ["IG_USER_ID"], fields="username,media_count")
    print(f"Connected to Instagram account @{me.get('username')} ({me.get('media_count')} posts). Instagram is set up.")
    try:
        pg = api("GET", FB_PAGE_ID, fields="name")
    except RuntimeError as e:
        print(f"Facebook Page: not ready ({e})")
        return
    on = os.environ.get("POST_TO_FACEBOOK", "no").lower() == "yes"
    print(f"Connected to Facebook Page '{pg.get('name')}'. Facebook posting is {'ON' if on else 'OFF'}.")


def publish_facebook(post, image_url):
    cap = post.get("fb_caption") or post["caption"]
    r = api("POST", f"{FB_PAGE_ID}/photos", url=image_url, message=fb_text(cap, drop_hook=True), published="true")
    pid = r.get("post_id") or r["id"]
    fb_comment_link(pid, cap)
    return pid


def publish(post):
    image_url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/social/instagram/{post['image']}"
    ig = os.environ["IG_USER_ID"]
    params = dict(image_url=image_url, caption=post["caption"])
    if post.get("alt_text"):
        params["alt_text"] = post["alt_text"]
    try:
        c = api("POST", f"{ig}/media", **params)
    except RuntimeError as e:
        if "alt_text" in params and "alt_text" in str(e).lower():
            params.pop("alt_text")
            c = api("POST", f"{ig}/media", **params)
        else:
            raise
    cid = c["id"]
    for _ in range(30):
        st = api("GET", cid, fields="status_code").get("status_code")
        if st == "FINISHED":
            break
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the image ({st}).")
        time.sleep(5)
    m = api("POST", f"{ig}/media_publish", creation_id=cid)
    return m["id"], image_url


# ---- posting window -------------------------------------------------------
# GitHub starts scheduled runs late (often 4-8 hours) and sometimes skips one.
# So the workflow tries several times a night, and this gate makes sure exactly
# one post goes out per "posting night": 6 pm to 9 am India time
# (= morning to late evening in the USA, where most buyers are).
def posting_night(now=None):
    """Return (night, open): night is the India date the evening started on."""
    now = now or dt.datetime.now(ZoneInfo("Asia/Kolkata"))
    shifted = now - dt.timedelta(hours=9)       # 6 pm..9 am  ->  9..23 h on the same date
    return shifted.date().isoformat(), shifted.hour >= 9


def last_night(name):
    try:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def mark_night(name, night):
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        f.write(night + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="", help="YYYY-MM-DD to post instead of today")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not os.environ.get("IG_USER_ID") or not os.environ.get("IG_ACCESS_TOKEN"):
        sys.exit("Missing IG_USER_ID or IG_ACCESS_TOKEN secret. See social/instagram/README.md.")
    if a.check:
        check()
        return
    night, is_open = posting_night()
    if not a.date:
        if not is_open:
            print("Outside the posting window (6 pm - 9 am India time). Nothing posted.")
            return
        if last_night("last_photo_night.txt") == night:
            print(f"Already posted for the night of {night}. Nothing more to do.")
            return
    day = a.date or night
    if not a.date and day < START_DATE:
        print(f"Paused until {START_DATE}. Nothing posted today ({day}).")
        return
    schedule = load("schedule.json", [])
    posted = load("posted.json", {})
    if a.date:
        todo = [p for p in schedule if p["date"] == day and f"{p['date']} {p['sku']}" not in posted]
    else:
        # catch-up queue: one post per day, the oldest planned post not yet posted
        # (days missed during a pause or an expired token are not lost, the plan just shifts)
        todo = [p for p in sorted(schedule, key=lambda p: p["date"])
                if p["date"] <= day and f"{p['date']} {p['sku']}" not in posted][:1]
    if not todo:
        print(f"Nothing to post for {day}.")
        return
    failed = False
    for p in todo:
        key = f"{p['date']} {p['sku']}"
        if a.dry_run:
            print(f"[dry run] Would post {key}: {p['image']}")
            continue
        try:
            mid, image_url = publish(p)
            posted[key] = mid
            print(f"Posted {key} to Instagram (media id {mid}).")
        except Exception as e:  # keep going with the next post, report at the end
            failed = True
            print(f"FAILED {key}: {e}")
            continue
        if os.environ.get("POST_TO_FACEBOOK", "no").lower() == "yes" and f"fb {key}" not in posted:
            try:
                posted[f"fb {key}"] = publish_facebook(p, image_url)
                print(f"Posted {key} to Facebook Page.")
            except Exception as e:  # Facebook is extra: never fails the Instagram run
                print(f"Facebook not posted for {key}: {e}")
    with open(os.path.join(HERE, "posted.json"), "w", encoding="utf-8") as f:
        json.dump(posted, f, indent=1)
    if not a.date and not a.dry_run and any(f"{p['date']} {p['sku']}" in posted for p in todo):
        mark_night("last_photo_night.txt", night)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
