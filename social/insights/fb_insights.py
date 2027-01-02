"""Read-only: list the Facebook Page's posts and reels of the last 60 days with their views, so we can see
when reach dropped. Prints a table and saves social/insights/fb_media.json. Nothing is posted or changed."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "instagram"))
import post_instagram as pi

page = pi.FB_PAGE_ID
since = int((dt.datetime.utcnow() - dt.timedelta(days=60)).timestamp())
out = []

def metric(obj, names):
    vals = {}
    for n in names:
        try:
            r = pi.api("GET", f"{obj}/insights", metric=n)
            for m in r.get("data", []):
                v = m.get("values", [{}])[0].get("value")
                vals[m["name"]] = v
        except Exception as e:
            vals[n] = f"ERR {str(e)[:80]}"
    return vals

try:
    info = pi.api("GET", page, fields="name,followers_count,fan_count")
    print("PAGE", info)
except Exception as e:
    print("PAGE info error", e)

# reels
try:
    r = pi.api("GET", f"{page}/video_reels", fields="id,created_time,description,length", limit=100)
    for v in r.get("data", []):
        m = metric(v["id"], ["blue_reels_play_count", "post_impressions_unique", "fb_reels_total_plays"])
        out.append({"kind": "reel", "id": v["id"], "t": v["created_time"], "d": (v.get("description") or "")[:50], **m})
except Exception as e:
    print("reels error", e)

# posts (photos + videos)
try:
    r = pi.api("GET", f"{page}/posts", fields="id,created_time,message,status_type", since=since, limit=100)
    for p in r.get("data", []):
        m = metric(p["id"], ["post_impressions_unique", "post_impressions", "post_media_view"])
        out.append({"kind": p.get("status_type", "post"), "id": p["id"], "t": p["created_time"], "d": (p.get("message") or "")[:50], **m})
except Exception as e:
    print("posts error", e)

out.sort(key=lambda x: x["t"])
for o in out:
    vals = {k: v for k, v in o.items() if k not in ("id", "d", "t", "kind")}
    print(o["t"][:10], o["kind"][:14].ljust(14), json.dumps(vals)[:160], "|", o["d"].replace("\n", " "))
json.dump(out, open(os.path.join(os.path.dirname(__file__), "fb_media.json"), "w"), indent=0)

# daily page totals
for n in ["page_impressions_unique", "page_post_engagements", "page_video_views", "page_views_total"]:
    try:
        r = pi.api("GET", f"{page}/insights", metric=n, period="day", since=since)
        vals = r["data"][0]["values"]
        print("DAILY", n, " ".join(f'{x["end_time"][5:10]}:{x["value"]}' for x in vals))
    except Exception as e:
        print("DAILY", n, "error", str(e)[:120])
