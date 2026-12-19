"""Plan and build the next 14-day Pinterest bulk file, starting the day after the last planned pin.
3 pins a day: 2 image pins (01:00, 14:00) + 1 video pin from an already-posted reel (03:00).
Skips Christmas/holiday listings, prefers listings and reels never pinned before, links to Share & Save.
Usage: python next_file.py            -> writes fileN_plan.json + Pinterest_Pins_FileN_<from>-<to>.csv
Prints the CSV path on the last line."""
import json, os, glob, re, datetime, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, "..", "..")
BAD = ["christmas", "holiday", "santa", "xmas"]
QUOTA = {"Dresses": 10, "Tops": 6, "Bottoms": 5, "Bundles": 3, "Men": 2, "Kids": 2}

def plans():
    out = []
    for f in glob.glob(os.path.join(H, "file*_plan.json")):
        n = int(re.search(r"file(\d+)_plan", f).group(1)); out.append((n, json.load(open(f))["pins"]))
    return sorted(out)

def board(t, c):
    t = t.lower()
    if "plus size" in t: return "Plus Size Sewing Patterns"
    if c == "Men" or " men" in t: return "Mens Sewing Patterns"
    if c == "Bottoms" or any(w in t for w in ["skirt", "pants", "trouser", "shorts", "jumpsuit"]): return "Skirt and Pants Sewing Patterns"
    if any(w in t for w in ["winter", "sweater", "coat", "velvet", "wool"]): return "Winter Sewing Patterns"
    return "Cottagecore and Linen Sewing Patterns"

def hook(t, c, month):
    t = t.lower(); spring = month in (1, 2, 3, 4)
    if any(w in t for w in ["winter", "sweater", "coat", "velvet", "wool"]) and month in (10, 11, 12, 1, 2): return "Cozy Winter Sewing Project"
    if c == "Men": return "Easy Menswear to Sew"
    if c == "Kids": return "Sweet Kids Outfit to Sew"
    if c == "Bundles": return "Pattern Bundle Deal"
    if "linen" in t: return "Linen Wardrobe Essential to Sew"
    if c == "Tops": return "Easy Top to Sew This Spring" if spring else "Easy Top to Sew"
    if c == "Bottoms": return "Everyday Piece to Sew"
    return "Your Next Spring Dress to Sew" if spring else "Your Next Dress to Sew"

def reel_pin(r):
    first = r["caption"].split("\n")[0]
    title = re.sub(r"[^\w\s,.'’&/?!:|()–-]", "", first).strip()[:95] or r["title"]
    desc = re.sub(r"[^\w\s,.'’&/?!:()–-]", "", " ".join(p for p in r["caption"].split("\n\n")[:2] if not p.startswith("#"))).strip()
    desc = (desc + " PDF sewing patterns in sizes XS–5XL by PatternsByRish on Etsy.")[:480]
    tags = [h.lstrip("#") for h in re.findall(r"#\w+", r["caption"])][:6] or ["sewing", "sewing inspiration"]
    return title, desc, ", ".join(tags + ["sewing video"])

def main():
    ps = plans(); n = ps[-1][0] + 1
    last = max(p["date"] for _, pl in ps for p in pl)
    d0 = datetime.date.fromisoformat(last) + datetime.timedelta(days=1)
    idx = json.load(open(os.path.join(H, "listings_index.json")))
    ig = {x["sku"]: x for x in json.load(open(os.path.join(ROOT, "social/instagram/schedule.json")))}
    cat = {x["sku"]: x for x in json.load(open(os.path.join(ROOT, "static/catalog/catalog.json")))}
    last_pin = {}
    for name in os.listdir(os.path.join(ROOT, "static/pins")):
        dt, sku = name[:-4].split("_", 1); last_pin[sku] = max(last_pin.get(sku, ""), dt)
    cand = [x for x in idx if x.get("sku") in ig and x["sku"] in cat and not any(w in x["title"].lower() for w in BAD)]
    cand.sort(key=lambda x: (last_pin.get(x["sku"], ""), -((x.get("favs") or 0) * 3 + (x.get("views") or 0))))
    quota = dict(QUOTA); pick = []
    for x in cand:
        c = cat[x["sku"]]["cat"]
        if quota.get(c, 0) > 0: quota[c] -= 1; pick.append(x)
    for x in cand:
        if len(pick) >= 28: break
        if x not in pick: pick.append(x)
    posted = json.load(open(os.path.join(ROOT, "social/instagram/posted.json")))
    R = {x["label"].split("_")[0]: x for x in json.load(open(os.path.join(ROOT, "social/reels/schedule.json"))) + json.load(open(os.path.join(ROOT, "social/reels/extra.json")))}
    done = {k.split()[-1].split("_")[0] for k in posted if k.startswith("reel ")}
    used = {}
    for i, (_, pl) in enumerate(ps):
        for p in pl:
            if p["type"] == "video": used[p["reel"]] = i
    reels = [k for k in R if k in done and os.path.exists(os.path.join(ROOT, "static/reels", k + ".mp4"))
             and not any(w in R[k]["caption"].lower() for w in BAD)]
    reels.sort(key=lambda k: (used.get(k, -1), k))
    pins = []; ii = 0
    for day in range(14):
        d = d0 + datetime.timedelta(days=day)
        for t in ("01:00", "14:00"):
            x = pick[ii % len(pick)]; ii += 1; c = cat[x["sku"]]["cat"]
            pins.append(dict(type="image", date=d.isoformat(), time=t, sku=x["sku"], board=board(x["title"], c), hook=hook(x["title"], c, d.month)))
        k = reels[day % len(reels)]; title, desc, kw = reel_pin(R[k])
        pins.append(dict(type="video", date=d.isoformat(), time="03:00", reel=k, board="Sewing Inspiration and Vintage Machines", title=title, desc=desc, kw=kw, sku=None))
    plan = os.path.join(H, f"file{n}_plan.json"); json.dump({"pins": pins}, open(plan, "w"), indent=1, ensure_ascii=False)
    d1 = d0 + datetime.timedelta(days=13)
    out = os.path.join(H, f"Pinterest_Pins_File{n}_{d0.day}{d0.strftime('%b')}-{d1.day}{d1.strftime('%b')}.csv")
    subprocess.run([sys.executable, os.path.join(H, "make_file.py"), plan, out], check=True)
    print(out)

if __name__ == "__main__":
    main()
