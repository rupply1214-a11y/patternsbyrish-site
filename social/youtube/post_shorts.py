"""Upload our reels to the PatternsByRish YouTube channel as Shorts.

Picks reels that already went out on Instagram (social/instagram/posted.json),
oldest first, that are not yet on YouTube (social/youtube/posted.json).
Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""
import datetime
import argparse, json, os, re, sys, requests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = lambda *a: os.path.join(ROOT, *a)
YT_POSTED = P("social", "youtube", "posted.json")
SHOP = "https://patternsbyrish.etsy.com"
CATALOG = "https://rupply1214-a11y.github.io/patternsbyrish-site/static/catalog/"

def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d

def token():
    r = requests.post("https://oauth2.googleapis.com/token", data=dict(
        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
        refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"), timeout=30)
    if r.status_code != 200:
        sys.exit(f"Could not get a YouTube access token: {r.status_code} {r.text[:300]}")
    return r.json()["access_token"]

def reels():
    out = []
    for f in ("schedule.json", "extra.json"):
        for r in load(P("social", "reels", f), []):
            out.append(r)
    return out

def meta(r):
    cap = r.get("caption") or r.get("title") or ""
    lines = [l for l in cap.split("\n")]
    first = lines[0].strip() if lines else r["label"]
    title = re.sub(r"\s+", " ", first)[:90].rstrip()
    if "#shorts" not in title.lower():
        title = (title + " #Shorts")[:100]
    tags = re.findall(r"#(\w+)", cap)
    body = "\n".join(l for l in lines if not l.strip().startswith("#")).strip()
    body = body.replace("Link in bio.", "").replace("Link in bio", "").strip()
    desc = (f"{body}\n\n🧵 Shop our PDF sewing patterns: {SHOP}\n📖 Pattern catalog: {CATALOG}\n\n"
            + " ".join("#" + t for t in list(dict.fromkeys(["Shorts", "sewing"] + tags))[:12]))[:4900]
    lab = r["label"]
    synthetic = not lab.startswith(("TL", "TP", "RX", "BUN"))  # AI-generated realistic footage gets disclosed
    return dict(snippet=dict(title=title, description=desc, tags=[t for t in tags][:15], categoryId="26",
                             defaultLanguage="en", defaultAudioLanguage="en"),
                status=dict(privacyStatus="public", selfDeclaredMadeForKids=False, containsSyntheticMedia=synthetic))

def video_path(r):
    m = re.search(r"/static/reels/([^/]+\.mp4)", r.get("video", ""))
    return P("static", "reels", m.group(1)) if m else None

def upload(tok, path, body):
    h = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
         "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(os.path.getsize(path))}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers=h, data=json.dumps(body), timeout=60)
    if r.status_code != 200:
        sys.exit(f"Upload could not start: {r.status_code} {r.text[:500]}")
    with open(path, "rb") as f:
        r2 = requests.put(r.headers["Location"], headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"},
                          data=f, timeout=600)
    if r2.status_code not in (200, 201):
        sys.exit(f"Upload failed: {r2.status_code} {r2.text[:500]}")
    return r2.json()

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--label", default="", help="upload this reel label")
    a.add_argument("--max", type=int, default=1)
    a.add_argument("--private", action="store_true", help="upload as private (test)")
    a.add_argument("--daily-cap", type=int, default=0, help="stop if this many uploads already happened today (India time)")
    a = a.parse_args()
    ig = load(P("social", "instagram", "posted.json"), {})
    done = load(YT_POSTED, {})
    seen, todo = set(), []
    for r in sorted(reels(), key=lambda r: r["date"]):
        if r["label"] in seen:
            continue
        seen.add(r["label"])
        if a.label:
            if r["label"] == a.label:
                todo = [r]
            continue
        if r["label"] in done or f"reel {r['date']} {r['label']}" not in ig:
            continue
        todo.append(r)
    todo.sort(key=lambda r: r["date"], reverse=True)  # newest reel first, then the backlog
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
    if a.daily_cap and not a.label:
        left = a.daily_cap - sum(1 for v in done.values() if v.get("uploaded") == today)
        if left <= 0:
            print(f"Daily YouTube cap reached ({a.daily_cap} today).")
            return
        a.max = min(a.max, left)
    todo = todo[: a.max]
    if not todo:
        print("No reel waiting for YouTube.")
        return
    tok = token()
    for r in todo:
        path = video_path(r)
        if not path or not os.path.exists(path):
            print(f"Skipped {r['label']}: video file not found.")
            continue
        body = meta(r)
        if a.private:
            body["status"]["privacyStatus"] = "private"
        v = upload(tok, path, body)
        st = v.get("status", {})
        print(f"Uploaded {r['label']} to YouTube: https://youtube.com/shorts/{v['id']} "
              f"(privacy {st.get('privacyStatus')}, upload {st.get('uploadStatus')})")
        done[r["label"]] = dict(id=v["id"], date=r["date"], privacy=st.get("privacyStatus"), uploaded=today)
        json.dump(done, open(YT_POSTED, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

if __name__ == "__main__":
    main()
