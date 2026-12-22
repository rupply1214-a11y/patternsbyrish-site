"""Make a Pinterest bulk-upload file: fresh 2:3 pins (1000x1500) built from the branded Instagram post images,
each linking to its own Etsy listing, plus video pins from the reels.
Usage: python make_file.py <plan.json> <out.csv>"""
import csv, json, os, re, sys, html
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..")
BASE = "https://rupply1214-a11y.github.io/patternsbyrish-site"
G = "/usr/share/fonts/truetype/google-fonts/"
IG = {x["sku"]: x for x in json.load(open(os.path.join(ROOT, "social/instagram/schedule.json")))}
CAT = {x["sku"]: x for x in json.load(open(os.path.join(ROOT, "static/catalog/catalog.json")))}
REELS = {x["label"].split("_")[0]: x for x in json.load(open(os.path.join(ROOT, "social/reels/schedule.json"))) + json.load(open(os.path.join(ROOT, "social/reels/extra.json")))}

def font(sz, w=700):
    f = ImageFont.truetype(G + "Lora-Variable.ttf", sz); f.set_variation_by_axes([w]); return f

def garment(title):
    t = html.unescape(title)
    g = re.split(r"\s+Sewing Pattern", t, maxsplit=1)[0].strip()
    return g

def sizes(title):
    m = re.search(r"(XS|S|XL|M)\s?-\s?\d?XL|Ages?\s\d+\s?-\s?\d+|\d+\s?-\s?\d+\s?(Years|Y)?", html.unescape(title).split(",")[-1])
    return m.group(0).replace(" ", "") if m else "XS-5XL"

def render(src, out, head, sub):
    W = 1000; c = Image.new("RGB", (W, 1500), "#f6efe9"); d = ImageDraw.Draw(c)
    c.paste(Image.open(src).convert("RGB").resize((W, 1250), Image.LANCZOS), (0, 250))
    for sz in (64, 56, 50, 44):
        f = font(sz); words = head.split(); lines = [""]
        for w in words:
            t = (lines[-1] + " " + w).strip()
            if d.textlength(t, font=f) > 920 and lines[-1]: lines.append(w)
            else: lines[-1] = t
        if len(lines) <= 2: break
    y = 125 - (len(lines) * (f.size + 10)) // 2 - 12
    for l in lines:
        d.text((W / 2, y), l, font=f, fill="#4a2f3a", anchor="ma"); y += f.size + 10
    d.text((W / 2, 203), sub, font=ImageFont.truetype(G + "Poppins-Medium.ttf", 30), fill="#8a6170", anchor="ma")
    c.save(out, quality=88, optimize=True)

def clean(cap):
    paras = [p.strip() for p in cap.split("\n\n") if p.strip()]
    keep = [p for p in paras[1:3] if not p.startswith(("#", "💌", "✂️"))]
    txt = " ".join(keep)
    return re.sub(r"[^\w\s,.'’&/+()–-]", "", txt).strip()

def main(plan_path, out_csv):
    plan = json.load(open(plan_path)); idx = {x["sku"]: x for x in json.load(open(os.path.join(H, "listings_index.json"))) if x.get("sku")}
    od = os.path.join(ROOT, "static", "pins"); os.makedirs(od, exist_ok=True); rows = []; seen = set()
    for p in plan["pins"]:
        if p["type"] == "image":
            l = idx[p["sku"]]; ig = IG[p["sku"]]; g = garment(l["title"]); sz = sizes(l["title"])
            name = f'{p["date"]}_{p["sku"]}.jpg'
            render(os.path.join(ROOT, "social/instagram", ig["image"]), os.path.join(od, name), g + " Sewing Pattern", (f"PDF pattern · Ages {sz[4:].replace('-', '–')} · Instant download" if sz.startswith('Ages') else f"PDF pattern · Sizes {sz.replace('-', '–')} · Instant download"))
            title = (p.get("title") or f"{g} Sewing Pattern | {p['hook']}")[:100]
            alts = iter(["Just Released PDF Pattern", "Easy Weekend Sewing Project", "Printable PDF Pattern", "Instant Download Pattern", "DIY Sewing Project", "Sew It Yourself"])
            while title in seen:  # Pinterest rejects rows that repeat a title inside one file
                title = f"{g} Sewing Pattern | {next(alts)}"[:100]
            seen.add(title)
            desc = f"{p['hook']}: {clean(ig['caption'])} Instant download PDF sewing pattern, {("for ages " + sz[4:].strip().replace("-", "–")) if sz.startswith("Age") else ("sizes " + sz)}, print at home on A4 or US Letter or at a copy shop on A0. By PatternsByRish on Etsy."
            kw = ", ".join(t.replace("_", " ") for t in (l.get("tags") or [])[:8])
            rows.append({"Title": title, "Media URL": f"{BASE}/static/pins/{name}", "Pinterest board": p["board"], "Thumbnail": "",
                         "Description": desc[:500], "Link": (CAT.get(p["sku"]) or {}).get("link") or l["url"], "Publish date": f'{p["date"]}T{p["time"]}:00', "Keywords": kw})
        else:
            r = REELS[p["reel"]]; num = r["label"].split("_")[0]
            link = ((CAT.get(p["sku"]) or {}).get("link") or idx[p["sku"]]["url"]) if p.get("sku") else "https://patternsbyrish.etsy.com"
            rows.append({"Title": p["title"][:100], "Media URL": f"{BASE}/static/reels/{num}.mp4", "Pinterest board": p["board"],
                         "Thumbnail": f"{BASE}/static/reels/{num}.jpg", "Description": p["desc"][:500], "Link": link,
                         "Publish date": f'{p["date"]}T{p["time"]}:00', "Keywords": p["kw"]})
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(len(rows), "pins ->", out_csv)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
