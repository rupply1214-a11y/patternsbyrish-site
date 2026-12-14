"""Upload one long video (with optional custom thumbnail) to our YouTube channel.
Usage: upload_video.py video.mp4 meta.json [thumb.jpg]"""
import json, os, sys, requests

def token():
    r = requests.post("https://oauth2.googleapis.com/token", data=dict(
        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
        refresh_token=os.environ["YT_REFRESH_TOKEN"], grant_type="refresh_token"), timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]

def main():
    video, meta = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
    thumb = sys.argv[3] if len(sys.argv) > 3 else ""
    tok = token()
    size = os.path.getsize(video)
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code != 200:
        sys.exit(f"Upload could not start: {r.status_code} {r.text[:500]}")
    with open(video, "rb") as f:
        r2 = requests.put(r.headers["Location"], headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"},
                          data=f, timeout=3600)
    if r2.status_code not in (200, 201):
        sys.exit(f"Upload failed: {r2.status_code} {r2.text[:500]}")
    v = r2.json()
    print(f"Uploaded: https://youtu.be/{v['id']} (privacy {v.get('status', {}).get('privacyStatus')})")
    if thumb and os.path.exists(thumb):
        r3 = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={v['id']}&uploadType=media",
                           headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/jpeg"},
                           data=open(thumb, "rb"), timeout=120)
        print("Thumbnail set." if r3.status_code == 200 else f"Thumbnail not set: {r3.status_code} {r3.text[:400]}")
    log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "videos.json")
    d = json.load(open(log)) if os.path.exists(log) else {}
    d[meta["snippet"]["title"]] = v["id"]
    json.dump(d, open(log, "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__":
    main()
