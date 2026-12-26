# Craft Index · India — December 2026

An independent, single-page price and specification index for craft cutting machines, heat presses, parts, accessories and consumables sold in India.

**Live page:** https://visualbyte.github.io/craft-selector/ (if Pages is enabled on the `craft-selector` repo)

## What is in the index

| Group | Count | Notes |
|---|---:|---|
| Cutting machines | 38 | Cricut, Silhouette, Brother ScanNCut, Siser, Sizzix, Spellbinders, AccuQuilt, xTool, Graphtec, Roland DG, SkyCut |
| Heat presses & specialty | 10 | Cricut EasyPress / Mug Press / AutoPress, Silhouette CloChé & Mint, Spellbinders Glimmer |
| Parts, tools & accessories | 85 | Blades, housings, mats, plates/pads, feeders, hand tools, heat-press mats |
| Consumables | 212 | Adhesive vinyl, HTV/Iron-On, paper/cards, stickers, foil, pens, transfer tape, dies/folders, stamp ink |
| **Total priced products** | **345** | 297 parts/accessories/consumables + 48 machines |
| Brands | 11 | — |
| Cricut India Store SKUs catalogued | 243 | All non-machine products from the official India store; 4 training sessions are excluded from the product count |

Each machine record carries: India price (or a clearly-labelled import estimate), US list price where relevant, availability, cut width, max length, thickness, speed, force, tools, connectivity, software, subscription requirement, scanner, print-then-cut, materials, dimensions, weight, power, warranty, box contents, highlights and buying notes.

## Files

- `index.html` — the entire site (HTML + CSS + JS; no build step, no external requests).
- `data.js` — generated data bundle (`window.CRAFT_DATA`).
- `data/machines.csv` — 48 machines with specs flattened.
- `data/all-products.csv` — 345 machines + supplies in one table.
- `data/parts-accessories.csv`, `data/consumables.csv`, `data/cricut-india-store.csv` — category exports.
- `data/craft-data.json` — full data as JSON.
- `tools/cricut_india_store_raw.json` — raw Shopify `products.json` snapshot of `cricutindiastore.com` (254 products).
- `tools/manual_data.py` — hand-curated machines, presses and non-Cricut supplies.
- `tools/meta_data.py` — sources and brand guides.
- `tools/build_data.py` — merges the Cricut snapshot + curated data, classifies Cricut SKUs, builds starter kits and writes `data.js` / CSV / JSON.

## How India prices are handled

1. **Official India store price** — fixed INR price from a brand's India store or an authorised India specialist (e.g. Cricut India Store, MY PRINT, Di-Why-Not, Crafters Corner, Crafters Emporio, Mechblock/Protomont).
2. **Marketplace / import listing** — a live Amazon.in listing from an importer/specialist. Real price, but import markup and seller/overseas warranty.
3. **Import-only estimate** — no Indian listing found at check date. `priceBasis: "estimate"` and a range computed as: US list price × ₹93 (26 Dec 2026) × a landed-cost factor between 1.25 and 2.0 for shipping, customs, GST and importer margin. Estimates are never shown as fixed prices in the UI.
4. **Dealer quote** — Graphtec, Roland and SkyCut prices come from published dealer ranges; final quotes vary with GST, stand, blades, installation and training.

All data was checked on **24–26 December 2026**. Marketplace and sale prices move; “In stock / listed” means the price source was live when checked, not that checkout was re-tested.

## Rebuilding

Requires Python 3.9+ with the standard library only.

```powershell
python craft-machines/tools/build_data.py
```

This regenerates `data.js`, `data/craft-data.json` and the CSV exports. Open `index.html` directly in a browser (works from `file://`) or serve the folder with any static server.

To edit content:

- **Cricut store supplies** — re-fetch `https://www.cricutindiastore.com/products.json?limit=250&page=1..N` into `tools/cricut_india_store_raw.json`; the classifier and mat/marker rules live in `tools/build_data.py`.
- **Machines, heat presses, non-Cricut supplies** — `tools/manual_data.py`.
- **Brand notes & sources** — `tools/meta_data.py`.
- **Starter kits** — `KITS_DEF` in `tools/build_data.py`.

## Scope & caveats

- Not affiliated with any brand. Trademarks belong to their owners.
- Third-party material colours/variants are not exhaustive; Cricut supplies are exhaustive against the India store snapshot at check date.
- Compatibility must be confirmed against your exact machine generation (notably Cricut Joy vs Joy 2 vs Joy Xtra, and Maker vs Explore tool sets).
- Import-only machines may be 120 V/US-spec or lack India warranty; the detail panel flags this where relevant.
- Detailed sources with URLs are listed in the **Prices & sources** section of the page and in `window.CRAFT_DATA.sources`.
