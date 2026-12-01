"""Small SKU -> Etsy listing index (link, title, views, favourites, main photo) for making Pinterest pins."""
import json, os
H = os.path.dirname(__file__)
src = os.path.join(H, "..", "..", "data", "listings.json")
d = json.load(open(src, encoding="utf-8"))
if d.get("sample"):
    raise SystemExit("sample data only, index not written")
ids = {}
try:
    ids = json.load(open(os.path.join(H, "sku_by_id.json")))
except Exception:
    pass
out = []
for l in d["listings"]:
    for sku in ((l.get("skus") or []) + [ids.get(str(l["listing_id"]), "")])[:1] or [""]:
        out.append({"sku": sku, "id": l["listing_id"], "url": f"https://www.etsy.com/listing/{l['listing_id']}", "title": l["title"],
                    "views": l.get("views"), "favs": l.get("num_favorers"), "created": l.get("original_creation_timestamp"),
                    "img": (l.get("images") or [{}])[0].get("full"), "tags": l.get("tags")})
out.sort(key=lambda x: x["sku"])
json.dump(out, open(os.path.join(H, "listings_index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(out), "listings indexed")
