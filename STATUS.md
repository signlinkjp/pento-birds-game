# PENTO BIRDS v1.0.0 — App Store build

- **100 birds** across 7 habitats (sea 15, wetland 17, forest 13, meadow 16, mountain 14, tropics 16, night 10) and **515 boards**:
  500 bird boards (five levels each) plus 15 pure-pentomino boards of 60 cells (12 pieces, each used once).
- **Difficulty is measured in pieces, and one app stops at 15.** EASY 3-5, NORMAL 6-8, HARD 9-11, EXPERT 12-14,
  MASTER 15 pieces; the silhouette still grows with the level (scale 1.0-2.0), so pieces stay big enough to grab while
  the count climbs. `engine.js` peels each board from its sharpest free point so the rest of the bird never splits, and
  gives every piece near-equal area. Boards of 16 pieces and up are kept for T-maks Game Box.
- **Every silhouette is the bird.** `tools/birds_specs.py` holds the drawing recipe for each species; `tools/birds_art.py`
  renders the illustration and rasterises the same drawing into the pentomino mask, so a board is exactly that bird's shape.
  All 100 illustrations are original work created for this app — no third-party photos or art are included.
- **Free / PRO boundary (v1.0.0)** — each bird's five boards are grouped into three tiers:
  - **Beginner** (EASY, NORMAL): free.
  - **Intermediate** (HARD, EXPERT): free once both Beginner boards of that bird are cleared. Progress is shown on the
    difficulty screen (初級 n/2).
  - **Advanced** (MASTER): PRO only.
  The rules live in `progression.js` and are unit-tested for all 100 birds; PRO also opens Intermediate immediately.
- **PRO — one-time purchase ¥200** (`jp.signlink.PentoBirds.pro`, non-consumable): all 100 Advanced (MASTER) boards,
  Intermediate right away, no ads and no further charges. The bird book stays free to browse; clearing HARD or an Advanced
  board adds that bird's card to the Collection and brings the bird into the park. Buy and Restore purchases are on the PRO
  screen and in Settings; the price is read from StoreKit 2 and only falls back to a per-language display price before Apple
  answers (`progression.js` → `PRO_PRICE_FALLBACK`, ¥200 Japan).
- **StoreKit 2 on iOS**: `ios/App/App/AppDelegate.swift` registers a local Capacitor plugin (`StoreKitPlugin`) with
  getProducts / entitlement / purchase / restore; verified, non-revoked transactions only. The JS side is `pro.js`.
  The browser build runs the same screens in preview mode (a local unlock, never a charge); a native build without the
  plugin stays locked.
- **12 languages**: Japanese, English, Simplified Chinese, Traditional Chinese, Korean, Spanish, Portuguese, French,
  German, Italian, Thai and Indonesian UI (`locales.js`, keyed by the English string; tests check every key in every
  language). Bird names, descriptions and the four facts ship in Japanese and English, as in PENTO ATLAS.
- **Bird book**: 16 species per page with page turning (7 pages), filters by habitat, four facts per bird
  (length, wingspan, habitat, food) and a favourite mark. No endless scroll.
- **Bird park**: one full-screen illustrated map with seven habitats, drag with inertia, pinch/double-tap/+/− zoom,
  habitat pins and a minimap. Birds appear as transparent cut-outs once their HARD board is cleared; PRO shows every bird.
- **Trademark check**: `data.js` uses common species names only (コウテイペンギン / Emperor penguin, マガモ / Mallard, …).
  `node test.cjs` fails if a protected character or brand appears in a name or description.
- **The bird book now shows real photographs.** 100 species, each a CC0 / public-domain / CC BY photo from iNaturalist
  (Wikimedia Commons fills a few gaps): 97 CC0, 2 CC BY 2.0, 1 public domain, 640×480 WebP, ~3 MB in total.
  Photographer, licence and source are in `photo-credits.js` and on the in-app 「写真クレジット」 screen, and under each
  species photo in the book. The puzzle art, win screen, quiz and park cut-outs stay original illustrations.
- Existing PENTO source trees are untouched.
