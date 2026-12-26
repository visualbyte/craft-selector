# -*- coding: utf-8 -*-
"""Build data.js and CSV exports for the craft-machines site."""
import csv, json, os, re, sys
from collections import Counter, OrderedDict
from urllib.parse import quote
sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import manual_data as MD
import meta_data as MT

CHECK_DATE = MD.CHECK_DATE
RAW = os.path.join(HERE, "cricut_india_store_raw.json")
ps = json.load(open(RAW, encoding="utf-8-sig"))

# ---------------------------------------------------------------------------
# 1) Cricut India Store → normalised parts / accessories / consumables
# ---------------------------------------------------------------------------
MACHINE_HANDLES = {
    "cricut-maker-5-essential-bundle", "cricut-joy-xtra-creative-essentials-bundle", "cricut-explore™-5",
    "cricut-joy-xtra", "cricut-joy-2-coral-deluxe-bundle", "cricut-joy-2", "cricut-joy-machine",
}

def classify_cricut(t):
    s = t.lower()
    if "machine training" in s:
        return ("service", "Training")
    if any(k in s for k in ["blade", "housing", "knife", "scoring wheel", "scoring stylus", "scoring tool", "debossing tip",
                            "engraving tip", "foil transfer tool", "perforation", "wavy blade", "replacement tips", "quickswap",
                            "fine point cutting tool"]):
        return ("part", "Blades, housings & specialty tools")
    if re.search(r"\bmats?\b", s) and "watercolor" not in s:
        return ("part", "Cutting mats")
    if any(k in s for k in ["tool set", "tool kit", "weeding tool", "scraper", "trimmer", "rotary cutter", "applicator",
                            "organizer", "tote", "roll holder", "paper tool"]):
        return ("accessory", "Hand tools, storage & accessories")
    if any(k in s for k in ["iron-on", "iron on", "ironon", "htv"]):
        return ("consumable", "Heat-transfer vinyl (Iron-On / HTV)")
    if any(k in s for k in ["vinyl", "stencil"]):
        return ("consumable", "Adhesive vinyl & stencil film")
    if "foil" in s:
        if "transfer foil" in s or "foil transfer sheet" in s:
            return ("consumable", "Foil transfer sheets")
        return ("consumable", "Foil, metallic & specialty vinyl")
    if any(k in s for k in ["pen", "marker", "gel pen"]):
        return ("consumable", "Pens & markers")
    if any(k in s for k in ["sticker", "tattoo", "magnet", "waterproof"]):
        return ("consumable", "Sticker, tattoo & magnet paper")
    if any(k in s for k in ["card", "paper", "kraftboard", "adhesive-backed deluxe paper", "adhesive-backed deluxe", "deluxe paper", "adh dlxp", "adhsiv"]):
        return ("consumable", "Paper, cardstock & cards")
    if any(k in s for k in ["transfer tape", "transfer film"]):
        return ("consumable", "Transfer tape & film")
    if any(k in s for k in ["felt", "wood veneer", "fabric"]):
        return ("consumable", "Specialty materials (felt, wood, fabric)")
    return ("consumable", "Other materials & kits")

OVERRIDES = {
    "Cricut Joy Smrtvnl P Write White 5.5X48": ("consumable", "Adhesive vinyl & stencil film"),
    "Premium Fine Point Cutting Tool for Cricut Joy™ machines": ("part", "Blades, housings & specialty tools"),
    "Cricut Joy 2 Scoring Tool": ("part", "Blades, housings & specialty tools"),
    "JOY CT AWAY CRD CORSAGE Sampler A2(8)": ("consumable", "Paper, cardstock & cards"),
    "Cricut Joy Adhsiv P D Ptt Morrocan": ("consumable", "Paper, cardstock & cards"),
    "Cricut Joy Ins Crd Cs Mx Emea Macarons A1(15)": ("consumable", "Paper, cardstock & cards"),
    "Cricut Joy Adh Dlxp Pat Kaleidoscope 4.5X12(10)": ("consumable", "Paper, cardstock & cards"),
    "Cricut Joy Adh Dlxp Pat By Design 4.5X12(10)": ("consumable", "Paper, cardstock & cards"),
    "Joy Ins Crd Cs Spl Gry Slvr Mholo A2(12)": ("consumable", "Paper, cardstock & cards"),
}

def slugify(s):
    s = s.lower().replace("™", "").replace("®", "").replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return "cricut-" + s[:70]

cricut_items, skipped_machines, services = [], [], []
for p in ps:
    handle = p["handle"]
    if handle in MACHINE_HANDLES:
        skipped_machines.append((p["title"], float(p["variants"][0]["price"])))
        continue
    title = p["title"].strip()
    v0 = p["variants"][0]
    price = float(v0["price"])
    cat, sub = OVERRIDES.get(title, classify_cricut(title))
    if cat == "service":
        services.append({"id": "svc-" + handle, "brand": "Cricut", "name": title, "category": "service", "sub": "Training",
                         "price": price, "priceBasis": "fixed", "priceNote": "Optional in-person training at Cricut India Store; Basic ₹599, Advanced ₹999.",
                         "availability": "in_stock", "sourceName": "Cricut India Store", "sourceUrl": MD.CRICUT_STORE + handle,
                         "pack": "Session", "compat": "Machine owners", "note": "Not a physical product; listed separately from the catalogue."})
        continue
    variants = [{"title": v.get("title") or "Default", "price": float(v["price"])} for v in p["variants"]]
    it = OrderedDict([
        ("id", slugify(title)), ("brand", "Cricut"), ("name", title), ("category", cat), ("sub", sub),
        ("price", int(round(price)) if abs(price - round(price)) < 0.01 else round(price, 2)),
        ("priceBasis", "fixed"),
        ("priceNote", ("Cricut India Store listed price (INR, incl. GST as displayed)." + (" Variants: " + "; ".join(f"{x['title']} ₹{x['price']:,.0f}" for x in variants[1:]) + "." if len(variants) > 1 else ""))),
        ("availability", "in_stock"), ("sourceName", "Cricut India Store"), ("sourceUrl", MD.CRICUT_STORE + quote(handle)),
        ("pack", variants[0]["title"] if len(variants) > 1 else "1 unit"),
        ("compat", "Cricut machines — check tool/material compatibility with your model"),
        ("note", ""), ("_cricut_store", True),
    ])
    if len(variants) > 1:
        it["variants"] = variants
    cricut_items.append(it)

# Dedupe Cricut store by normalised name + price (the store has a few duplicate listings)
seen, deduped = {}, []
for it in cricut_items:
    key = (re.sub(r"[^a-z0-9]+", "", it["name"].lower()), it["price"])
    if key in seen:
        # keep the one with the cleaner/shorter title
        if len(it["name"]) < len(seen[key]["name"]):
            seen[key]["name"] = it["name"]
        continue
    seen[key] = it
    deduped.append(it)
cricut_dupes = len(cricut_items) - len(deduped)
cricut_items = deduped

# Known compat strings for key Cricut items (keeps the "compat" column useful)
COMPAT_HINTS = {
    "Cricut Maker 5": "Maker 5 / compatible Cricut tools",
    "Cricut Joy 2": "Joy 2 only",
    "Cricut Joy Xtra": "Joy Xtra only",
    "Joy Foil Transfer Tool": "Joy (original) / Joy 2 — check",
}
for it in cricut_items:
    n = it["name"].lower()
    if "joy xtra" in n:
        it["compat"] = "Cricut Joy Xtra"
    elif "joy 2" in n:
        it["compat"] = "Cricut Joy 2"
    elif "joy" in n:
        it["compat"] = "Cricut Joy family (original Joy / Joy 2 / Joy Xtra — check size)"
    elif any(k in n for k in ["maker", "quickswap", "knife blade", "rotary blade", "scoring wheel", "debossing tip", "engraving tip", "wavy blade", "perforation"]):
        it["compat"] = "Cricut Maker series (check generation)"
    elif any(k in n for k in ["explore", "fine point blade", "deep-point", "foil transfer tool"]):
        it["compat"] = "Cricut Explore / Maker series (check generation)"
    elif "12x12" in n or "12 x 12" in n or "12\" x 12\"" in n or "12” x 12”" in n:
        it["compat"] = "Cricut Explore / Maker (12 × 12 in)"
    elif "12x24" in n or "12 x 24" in n:
        it["compat"] = "Cricut Explore / Maker (12 × 24 in)"
    elif "4.5" in n and ("mat" in n or "card mat" in n):
        it["compat"] = "Cricut Joy / Joy 2 (4.5 in width)"
    elif it["brand"] == "Cricut" and "vinyl" in n:
        it["compat"] = "All Cricut cutters (Smart Vinyl needs Explore 3/4/5, Maker 3/4/5, Joy or Joy Xtra)"
    elif it["brand"] == "Cricut" and ("iron-on" in n or "htv" in n):
        it["compat"] = "All Cricut cutters (Smart Iron-On needs compatible Smart machine)"

# ---------------------------------------------------------------------------
# 2) Assemble
# ---------------------------------------------------------------------------
machines = []
for m in MD.CUTTERS:
    m = dict(m); m["kind"] = "cutter"; machines.append(m)
for m in MD.PRESSES:
    m = dict(m); m["kind"] = "press"; machines.append(m)

extra_items = [dict(x) for x in MD.EXTRA_ITEMS]
all_items = extra_items + cricut_items

# Sanity: unique ids
def assert_unique(rows, label):
    c = Counter(r["id"] for r in rows)
    dup = [k for k, v in c.items() if v > 1]
    if dup:
        raise SystemExit(f"Duplicate ids in {label}: {dup}")

assert_unique(machines, "machines")
assert_unique(all_items, "items")

# ---------------------------------------------------------------------------
# 3) Starter kits / builds
# ---------------------------------------------------------------------------
def price_of(mid):
    for m in machines:
        if m["id"] == mid:
            return m.get("price") or m.get("priceLow") or 0
    for it in all_items:
        if it["id"] == mid:
            return it.get("price") or it.get("priceLow") or 0
    raise KeyError(mid)

KITS_DEF = [
    {"id": "kit-cards", "name": "Cards & small labels", "budget": "Under ₹15,000", "audience": "First machine for cards, labels, gift tags",
     "items": [("cricut-joy-2", "Cricut Joy 2 Essential Bundle (tools, mats, pen & starter materials included)")],
     "why": "Joy 2 Essential includes blade, scoring tool, mats, pen and starter materials. Add nothing else to start cutting cards and labels today."},
    {"id": "kit-allround", "name": "All-round vinyl, HTV & stickers", "budget": "Under ₹30,000", "audience": "One machine for shirts, decals, stickers and cards",
     "items": [("cricut-explore-5", "Cricut Explore 5 Essential Bundle"), ("siser-easyweed-electric", "Siser EasyWeed HTV roll (top-up)")],
     "why": "Explore 5 combines 12-in cutting, scoring, foil, Print Then Cut (up to A3) and 65 projects of supplies. Cheaper than Maker 5 unless you need fabric/wood/engraving."},
    {"id": "kit-apparel", "name": "Apparel / T-shirt starter", "budget": "≈ ₹50,000", "audience": "Small HTV shirt business or serious side hustle",
     "items": [("cricut-maker-5", "Cricut Maker 5 Essential Bundle"), ("cricut-easypress-mini-lt", "EasyPress Mini LT (small areas)"), ("siser-easyweed-electric", "Siser EasyWeed HTV"), ("cricut-vinyl-100", "Vinyl value pack (100 sheets)")],
     "why": "Maker 5 cuts HTV, fabric, leather and more; EasyPress Mini LT covers small prints and the HTV/vinyl packs get you production-ready. Upgrade to a 15×15 press for full fronts."},
    {"id": "kit-subscription-free", "name": "No-subscription sticker & vinyl setup", "budget": "≈ ₹35,000", "audience": "Sticker sellers who want offline software and any-brand vinyl",
     "items": [("silhouette-cameo-5-alpha", "Silhouette CAMEO 5α"), ("sil-autoblade-b", "AutoBlade Type B spare"), ("siser-easyweed-electric", "Siser EasyWeed HTV"), ("cricut-easypress-mat-hs", "EasyPress Mat + pressing sheet")],
     "why": "CAMEO 5α cuts any lined vinyl matless, reads 4-point registration marks and runs offline in free Studio. No monthly subscription; budget a heat press separately."},
    {"id": "kit-cardmaking", "name": "Card making & hot foil (manual)", "budget": "≈ ₹35,000", "audience": "Paper crafters who prefer dies and embossing over digital cutters",
     "items": [("sizzix-big-shot", "Sizzix Big Shot Starter Kit"), ("spellbinders-glimmer-hot-foil", "Spellbinders Glimmer Hot Foil System"), ("sp-foil-gold", "Glimmer Gold foil roll"), ("siz-pads-bigshot", "Standard cutting pads (spare pair)")],
     "why": "Big Shot + Glimmer gives die cutting, embossing and metallic foiling. Sidekick at ₹4,000 is a cheaper toe-dip if you only make small cards."},
    {"id": "kit-stickers-printcut", "name": "Print-and-cut sticker studio (no separate printer)", "budget": "≈ ₹68,000", "audience": "Sticker/label sellers who want print + cut in one machine",
     "items": [("xtool-c1", "xTool C1 Color Cutter Basic (pre-order)"), ("cricut-easypress-mini-lt", "EasyPress Mini LT (HTV add-on)")],
     "why": "C1 prints CMYK, scans and cuts in one pass (12 × 12 in). Pre-order product — confirm delivery and ink supply before committing. Lower-risk alternative: Joy Xtra/Explore 5 + your existing inkjet."},
    {"id": "kit-24in", "name": "24-inch production cutter", "budget": "₹39,000 – ₹1.25 L", "audience": "Signage, radium/reflective decals, mobile skins, larger HTV",
     "items": [("skycut-c24", "SkyCut C24 (budget, India stock)"), ("graphtec-ce8000-60", "Graphtec CE8000-60 (pro upgrade — choose one)"), ("roland-gs2-24", "Roland GS2-24 (dealer alternative — choose one)")],
     "why": "Start with C24 if budget is tight; Graphtec CE8000-60 or Roland GS2-24 bring dealer support, Ethernet/servo reliability and better software for daily production. Siser Romeo (₹75k) is for HTV-only shops."},
]

kits = []
for k in KITS_DEF:
    rows, total = [], 0
    for mid, label in k["items"]:
        is_alt = "choose one" in label
        p = price_of(mid)
        rows.append({"id": mid, "label": label, "price": p, "alternative": is_alt})
        if not is_alt:
            total += p
    kits.append({"id": k["id"], "name": k["name"], "budget": k["budget"], "audience": k["audience"], "why": k["why"], "items": rows, "total": total})

# ---------------------------------------------------------------------------
# 4) Meta + export
# ---------------------------------------------------------------------------
avail_label = {"in_stock": "In stock", "limited": "Limited / check stock", "out_of_stock": "Sold out", "import_only": "Import only", "preorder": "Pre-order"}
subcounts = Counter(i["sub"] for i in all_items)
brandcounts = Counter(i["brand"] for i in all_items)
catcounts = Counter(i["category"] for i in all_items)

meta = {
    "title": "Craft Cutters & Heat Presses — India price & spec index",
    "checkDate": CHECK_DATE,
    "usdInr": MD.USD_INR,
    "counts": {
        "cutters": sum(1 for m in machines if m["kind"] == "cutter"),
        "presses": sum(1 for m in machines if m["kind"] == "press"),
        "machines": len(machines),
        "partsAccessories": sum(1 for i in all_items if i["category"] in ("part", "accessory")),
        "consumables": sum(1 for i in all_items if i["category"] == "consumable"),
        "items": len(all_items),
        "brands": len(set([m["brand"] for m in machines] + [i["brand"] for i in all_items])),
        "cricutStoreSkus": len(cricut_items),
        "cricutDupesRemoved": cricut_dupes,
        "trainingServices": len(services),
    },
    "availLabels": avail_label,
    "subcounts": dict(subcounts.most_common()),
    "brandcounts": dict(brandcounts.most_common()),
    "catcounts": dict(catcounts),
}

data = {"meta": meta, "brands": MT.BRANDS, "machines": machines, "items": all_items, "services": services, "kits": kits, "sources": MT.SOURCES}

js = "window.CRAFT_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
with open(os.path.join(ROOT, "data.js"), "w", encoding="utf-8") as f:
    f.write(js)

# JSON exports for reuse
os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
with open(os.path.join(ROOT, "data", "craft-data.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

# CSV: machines
mach_cols = ["id", "brand", "name", "kind", "type", "price", "priceLow", "priceHigh", "priceBasis", "priceNote", "availability",
             "sourceName", "sourceUrl", "usd", "cutWidth", "cutWidthText", "maxLength", "thickness", "speed", "force", "tools",
             "connectivity", "software", "subscription", "scanner", "printCut", "materials", "dimensions", "weight", "power",
             "warranty", "bestFor", "highlights", "box", "notes"]
with open(os.path.join(ROOT, "data", "machines.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(mach_cols)
    for m in machines:
        s = m.get("specs", {})
        row = []
        for c in mach_cols:
            v = m.get(c) if c in m else s.get(c)
            if c == "kind": v = m.get("kind")
            if isinstance(v, list): v = " | ".join(str(x) for x in v)
            row.append(v if v is not None else "")
        w.writerow(row)

# CSV: all items (machines + parts/accessories/consumables)
item_cols = ["id", "brand", "name", "kind", "category", "sub", "type", "price", "priceLow", "priceHigh", "priceBasis", "priceNote",
             "availability", "sourceName", "sourceUrl", "pack", "compat", "note"]
with open(os.path.join(ROOT, "data", "all-products.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(item_cols)
    for m in machines:
        w.writerow([m.get("id"), m.get("brand"), m.get("name"), m.get("kind"), "machine", m.get("type"), m.get("type"),
                    m.get("price") if m.get("price") is not None else "", m.get("priceLow") or "", m.get("priceHigh") or "",
                    m.get("priceBasis") or "", m.get("priceNote") or "", m.get("availability") or "", m.get("sourceName") or "",
                    m.get("sourceUrl") or "", "", "", m.get("notes") or ""])
    for it in all_items:
        w.writerow([it.get("id"), it.get("brand"), it.get("name"), "item", it.get("category"), it.get("sub") or "", "",
                    it.get("price") if it.get("price") is not None else "", it.get("priceLow") or "", it.get("priceHigh") or "",
                    it.get("priceBasis") or "", it.get("priceNote") or "", it.get("availability") or "", it.get("sourceName") or "",
                    it.get("sourceUrl") or "", it.get("pack") or "", it.get("compat") or "", it.get("note") or ""])

# CSV: parts & accessories / consumables / cricut store
for fname, pred in [
    ("parts-accessories.csv", lambda i: i["category"] in ("part", "accessory")),
    ("consumables.csv", lambda i: i["category"] == "consumable"),
    ("cricut-india-store.csv", lambda i: i.get("_cricut_store")),
]:
    with open(os.path.join(ROOT, "data", fname), "w", encoding="utf-8-sig", newline="") as f:
        cols = ["id", "brand", "name", "category", "sub", "price", "priceBasis", "priceNote", "availability", "sourceName", "sourceUrl", "pack", "compat", "note"]
        w = csv.writer(f); w.writerow(cols)
        for it in all_items:
            if pred(it):
                w.writerow([it.get(c) if it.get(c) is not None else "" for c in cols])

print("MACHINES", len(machines), Counter(m["kind"] for m in machines), Counter(m["brand"] for m in machines))
print("ITEMS", len(all_items), dict(catcounts), "| cricut store:", len(cricut_items), "dupes removed:", cricut_dupes, "services:", len(services))
print("SKIPPED CRICUT MACHINE PRODUCTS:")
for t, p in skipped_machines: print("  ", p, t)
print("SUBS:")
for k, v in subcounts.most_common(): print(f"  {v:3d}  {k}")
print("KITS:")
for k in kits: print("  ", k["name"], "total", k["total"], [(i["label"][:35], i["price"], i["alternative"]) for i in k["items"]])
print("data.js bytes:", len(js.encode("utf-8")))
