"""Pull views/reach/likes/saves/shares for the latest Instagram posts and reels into social/insights/media.json.
Read-only: only GET calls to the Graph API."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "instagram"))
import post_instagram as pi  # noqa: E402

def main():
    out, url_fields = [], "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count"
    page = pi.api("GET", f"{os.environ['IG_USER_ID']}/media", fields=url_fields, limit=100)
    items = page.get("data", [])
    nxt = page.get("paging", {}).get("cursors", {}).get("after")
    if nxt:
        items += pi.api("GET", f"{os.environ['IG_USER_ID']}/media", fields=url_fields, limit=100, after=nxt).get("data", [])
    for m in items:
        row = {k: m.get(k) for k in ("id", "media_type", "media_product_type", "timestamp", "permalink", "like_count", "comments_count")}
        row["caption"] = (m.get("caption") or "").split("\n")[0][:90]
        for metrics in ("views,reach,saved,shares,total_interactions", "reach,saved,shares,total_interactions", "reach,saved"):
            try:
                ins = pi.api("GET", f"{m['id']}/insights", metric=metrics)
                for d in ins.get("data", []):
                    row[d["name"]] = (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value"))
                break
            except Exception as e:
                row["err"] = str(e)[:120]
        out.append(row)
    json.dump(out, open(os.path.join(HERE, "media.json"), "w"), indent=1, ensure_ascii=False)
    print("===INSIGHTS===")
    for r in out:
        print(r["timestamp"][:10], r["media_product_type"], r.get("views"), r.get("reach"), r.get("saved"), r.get("shares"), r.get("like_count"), "|", r["caption"])
    print("===END===")

if __name__ == "__main__":
    main()
