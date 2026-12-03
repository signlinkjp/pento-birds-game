#!/usr/bin/env python3
"""Collect licence-safe real bird photographs for the PENTO BIRDS encyclopedia.

Stage 1  taxa        English name -> iNaturalist taxon (species) + scientific name
Stage 2  candidates  CC0 / public-domain observations first (iNaturalist open data),
                     then Wikimedia Commons (CC0 / PD, then CC BY / CC BY-SA)
Stage 3  build       download the chosen photo, crop + resize to WebP and write
                     assets/photos/<id>.webp plus tools/photos/credits.json

    python3 tools/fetch_photos.py taxa
    python3 tools/fetch_photos.py candidates --limit 12
    python3 tools/fetch_photos.py build
    python3 tools/fetch_photos.py credits      # photo-credits.js from credits.json

Everything is cached under tools/photos/, so re-running a stage is cheap.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / "photos"
OUT = ROOT / "assets" / "photos"
UA = "PentoBirds/1.0 (https://signlinkjp.github.io/pento-birds-game/; photo sourcing)"

INAT = "https://api.inaturalist.org/v1"
COMMONS = "https://commons.wikimedia.org/w/api.php"

# Common-name search on iNaturalist is unreliable for a few words ("Ostrich"
# matched oysters), so those species are pinned to their scientific name.
OVERRIDES = {
    "ostrich": "Struthio camelus",
    "gull_herring": "Larus argentatus",          # セグロカメメ = European herring gull
    "owl_barn": "Tyto alba",                     # メンフクロウ = western barn owl
    "nightjar_japanese": "Caprimulgus jotaka",
    "kiwi_northisland": "Apteryx mantelli",      # North Island brown kiwi
}


# --------------------------------------------------------------------------- http
def get_json(url: str, tries: int = 3) -> dict:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 - network flake, retried
            last = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"GET failed {url}: {last}")


def get_bytes(url: str, tries: int = 3) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"download failed {url}: {last}")


# --------------------------------------------------------------------------- birds
def birds() -> list[dict]:
    """Read the shipped species table out of data.js without a JS engine."""
    src = (ROOT / "data.js").read_text()
    out = []
    for m in re.finditer(r'^\["([a-z0-9_]+)","([^"]+)","([^"]+)","([^"]+)",', src, re.M):
        out.append({"id": m.group(1), "category": m.group(2), "ja": m.group(3), "en": m.group(4)})
    if len(out) != 100:
        raise SystemExit(f"expected 100 birds in data.js, found {len(out)}")
    return out


# --------------------------------------------------------------------------- stage 1
def stage_taxa(force: bool = False) -> dict:
    path = CACHE / "taxa.json"
    if path.exists() and not force:
        return json.loads(path.read_text())
    result = {}
    for b in birds():
        query = OVERRIDES.get(b["id"], b["en"])
        q = urllib.parse.quote(query)
        data = get_json(f"{INAT}/taxa?q={q}&per_page=10&locale=en")
        best = None
        for t in data.get("results", []):
            if t.get("iconic_taxon_id") != 3:  # Aves
                continue
            names = {n.strip().lower() for n in [t.get("preferred_common_name") or "", t.get("name") or ""]}
            score = 0
            if b["en"].strip().lower() in names:
                score += 2
            if query.strip().lower() == (t.get("name") or "").strip().lower():
                score += 6
            if t.get("rank") == "species":
                score += 2
            if t.get("rank") == "subspecies":
                score -= 3
            if best is None or score > best[0]:
                best = (score, t)
        if not best or best[0] < 2:
            result[b["id"]] = {"ok": False, "query": query,
                               "candidates": [(t.get("name"), t.get("preferred_common_name"), t.get("rank"))
                                              for t in data.get("results", [])[:6]]}
        else:
            t = best[1]
            result[b["id"]] = {
                "ok": True, "query": query, "taxon_id": t["id"], "scientific": t["name"],
                "common": t.get("preferred_common_name"), "rank": t.get("rank"), "score": best[0],
            }
        time.sleep(0.35)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    bad = [k for k, v in result.items() if not v.get("ok")]
    print(f"taxa: {len(result) - len(bad)} resolved, {len(bad)} need a look: {bad}")
    return result


# --------------------------------------------------------------------------- stage 2
def inat_candidates(taxon_id: int, limit: int) -> list[dict]:
    """CC0 photos on research-grade observations, then any observation.

    Only each observation's first photo is taken: the extra photos in an
    observation are often habitat shots, feathers or a wide scene rather than
    the bird itself.
    """
    found, seen = [], set()
    for grade in ("research", "any"):
        page = 1
        while len(found) < limit and page <= 4:
            url = (f"{INAT}/observations?taxon_id={taxon_id}&photo_license=cc0"
                   f"&per_page=50&page={page}&order_by=votes&order=desc")
            if grade == "research":
                url += "&quality_grade=research"
            data = get_json(url)
            rows = data.get("results", [])
            for ob in rows:
                photos = [p for p in (ob.get("photos") or []) if (p.get("license_code") or "").lower() == "cc0"]
                if not photos:
                    continue
                ph = photos[0]
                if ph.get("id") in seen:
                    continue
                seen.add(ph.get("id"))
                dims = ph.get("original_dimensions") or {}
                who = (ph.get("attribution") or "").strip()
                if who.lower() in ("no rights reserved", "", "(c)"):
                    login = (ob.get("user") or {}).get("login")
                    who = f"iNaturalist: @{login}" if login else "iNaturalist contributor"
                else:
                    who = re.sub(r"\s*,?\s*some rights reserved.*$", "", who)
                    who = re.sub(r"^\(c\)\s*", "", who).strip()
                found.append({
                    "provider": "iNaturalist",
                    "photo_id": ph.get("id"),
                    "url": (ph.get("url") or "").replace("/square.", "/large."),
                    "original": ph.get("url"),
                    "width": dims.get("width") or 0,
                    "height": dims.get("height") or 0,
                    "license": "CC0",
                    "author": who,
                    "source": f"https://www.inaturalist.org/observations/{ob.get('id')}",
                    "observation_id": ob.get("id"),
                    "quality": ob.get("quality_grade"),
                    "taxon": (ob.get("taxon") or {}).get("name"),
                })
                if len(found) >= limit:
                    break
            if len(rows) < 50:
                break
            page += 1
            time.sleep(0.3)
        if len(found) >= max(4, limit // 2):
            break
    return found


COMMONS_LICENSES = {
    "cc0": ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "public domain": ("Public domain", "https://commons.wikimedia.org/wiki/Commons:Public_domain"),
    "pd": ("Public domain", "https://commons.wikimedia.org/wiki/Commons:Public_domain"),
    "cc by 2.0": ("CC BY 2.0", "https://creativecommons.org/licenses/by/2.0/"),
    "cc by 3.0": ("CC BY 3.0", "https://creativecommons.org/licenses/by/3.0/"),
    "cc by 4.0": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "cc by 2.5": ("CC BY 2.5", "https://creativecommons.org/licenses/by/2.5/"),
    "cc by-sa 2.0": ("CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"),
    "cc by-sa 3.0": ("CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/"),
    "cc by-sa 4.0": ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
    "cc by-sa 2.5": ("CC BY-SA 2.5", "https://creativecommons.org/licenses/by-sa/2.5/"),
}


def strip_html(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", s).strip()


def commons_candidates(scientific: str, limit: int) -> list[dict]:
    """Photos of the species on Wikimedia Commons, licence-filtered."""
    out, seen = [], set()
    skip = re.compile(r"(map|distribution|range|egg|illustration|drawing|plate|stamp|coin|skull|"
                      r"skeleton|feather|scat|logo|diagram|anatomy|\.svg|\.png|\.tif)", re.I)
    queries = [f"{scientific} filetype:bitmap"]
    for q in queries:
        url = (COMMONS + "?" + urllib.parse.urlencode({
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 40,
            "prop": "imageinfo", "iiprop": "url|size|extmetadata",
            "iiurlwidth": 1400,
        }))
        data = get_json(url)
        pages = (data.get("query") or {}).get("pages") or {}
        for page in pages.values():
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            title = page.get("title", "")
            if skip.search(title):
                continue
            lic_raw = strip_html((meta.get("LicenseShortName") or {}).get("value", ""))
            key = re.sub(r"\s+", " ", lic_raw.strip().lower())
            key = key.replace("cc-by", "cc by").replace("cc-by-sa", "cc by-sa")
            if key not in COMMONS_LICENSES:
                continue
            lic, lic_url = COMMONS_LICENSES[key]
            author = strip_html((meta.get("Artist") or {}).get("value", "")) or "Wikimedia Commons contributor"
            author = re.sub(r"^User:", "", author)
            if title in seen:
                continue
            seen.add(title)
            out.append({
                "provider": "Wikimedia Commons",
                "photo_id": title,
                "url": info.get("thumburl") or info.get("url"),
                "original": info.get("url"),
                "width": info.get("thumbwidth") or info.get("width") or 0,
                "height": info.get("thumbheight") or info.get("height") or 0,
                "license": lic,
                "license_url": lic_url,
                "author": author,
                "source": info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(title)}",
                "quality": "commons",
            })
        time.sleep(0.3)
    # CC0 / PD first, then CC BY, then CC BY-SA
    order = {"CC0": 0, "Public domain": 1, "CC BY 2.0": 2, "CC BY 2.5": 2, "CC BY 3.0": 2, "CC BY 4.0": 2}
    out.sort(key=lambda c: (order.get(c["license"], 3), -(c["width"] or 0)))
    return out[:limit]


def stage_candidates(limit: int = 12) -> None:
    taxa = stage_taxa()
    CACHE.mkdir(parents=True, exist_ok=True)
    dir_ = CACHE / "candidates"
    dir_.mkdir(exist_ok=True)
    for b in birds():
        path = dir_ / f"{b['id']}.json"
        if path.exists():
            continue
        t = taxa.get(b["id"], {})
        rows: list[dict] = []
        if t.get("ok"):
            rows = inat_candidates(t["taxon_id"], limit)
        need_commons = len(rows) < 4
        if need_commons and t.get("scientific"):
            rows += commons_candidates(t["scientific"], limit)
        for r in rows:
            r["scientific"] = t.get("scientific")
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
        print(f"{b['id']:26s} {len(rows):2d} candidates "
              f"({rows[0]['provider'] if rows else 'none'})")
        time.sleep(0.5)


# --------------------------------------------------------------------------- stage 3
TARGET_W, TARGET_H = 900, 675          # 4:3 landscape card photo
STORE_W, STORE_H = 640, 480            # what ships


def centre_crop(im: Image.Image, ratio: float) -> Image.Image:
    """Crop to the card ratio; portrait photos keep the upper half, where the
    bird's head usually is, instead of the exact middle."""
    w, h = im.size
    if w / h > ratio:                  # too wide
        nw = int(h * ratio)
        im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h))
    else:                              # too tall
        nh = int(w / ratio)
        anchor = 0.34 if h / w > 1.15 else 0.5
        top = int((h - nh) * anchor)
        im = im.crop((0, top, w, top + nh))
    return im


def pick_index(rows: list[dict]) -> int:
    """Prefer a landscape, reasonably large photo near the top of the list."""
    for i, r in enumerate(rows[:6]):
        w, h = r.get("width") or 0, r.get("height") or 0
        if w >= 900 and h and 1.05 <= w / h <= 2.4:
            return i
    return 0


def build(force: bool = False, only: list[str] | None = None) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    choices_path = CACHE / "choices.json"
    choices = json.loads(choices_path.read_text()) if choices_path.exists() else {}
    credits = json.loads((CACHE / "credits.json").read_text()) if (CACHE / "credits.json").exists() else {}
    for b in birds():
        bid = b["id"]
        if only and bid not in only:
            continue
        dest = OUT / f"{bid}.webp"
        if dest.exists() and not force and bid in credits:
            continue
        rows = json.loads((CACHE / "candidates" / f"{bid}.json").read_text())
        if not rows:
            print(f"!! {bid}: no candidates")
            continue
        pick_index_ = choices.get(bid, pick_index(rows))
        row = rows[min(pick_index_, len(rows) - 1)]
        raw = get_bytes(row["url"])
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        if im.width < 480:
            print(f"!! {bid}: small source {im.size}")
        im = centre_crop(im, TARGET_W / TARGET_H)
        im = im.resize((STORE_W, STORE_H), Image.LANCZOS)
        im.save(dest, "WEBP", quality=76, method=6)
        credits[bid] = {
            "ja": b["ja"], "en": b["en"], "file": f"assets/photos/{bid}.webp",
            "provider": row["provider"], "license": row["license"],
            "licenseUrl": row.get("license_url") or (
                "https://creativecommons.org/publicdomain/zero/1.0/" if row["license"] == "CC0" else ""),
            "author": row["author"], "source": row["source"],
            "scientific": row.get("scientific"),
        }
        print(f"{bid:26s} {dest.stat().st_size/1024:5.1f} KB  {row['license']:14s} {row['author'][:40]}")
        time.sleep(0.4)
    (CACHE / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=1))
    total = sum((OUT / f"{b['id']}.webp").stat().st_size for b in birds() if (OUT / f"{b['id']}.webp").exists())
    print(f"credits: {len(credits)}  total {total/1024:.0f} KB")


# --------------------------------------------------------------------------- stage 4
def stage_credits() -> None:
    """photo-credits.js — the data behind the in-app credits screen."""
    credits = json.loads((CACHE / "credits.json").read_text())
    ordered = {b["id"]: credits[b["id"]] for b in birds() if b["id"] in credits}
    js = ["// PENTO BIRDS — real bird photographs and their licences.",
          "// Generated by tools/fetch_photos.py from tools/photos/credits.json; do not edit by hand.",
          "// Every photo is CC0 / public domain, or CC BY / CC BY-SA with the photographer credited.",
          "const PHOTO_CREDITS=" + json.dumps(ordered, ensure_ascii=False, separators=(",", ":")) + ";",
          "window.PHOTO_CREDITS=PHOTO_CREDITS;"]
    (ROOT / "photo-credits.js").write_text("\n".join(js) + "\n")
    from collections import Counter
    counts = Counter(c["license"] for c in ordered.values())
    print("photo-credits.js:", dict(counts))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["taxa", "candidates", "build", "credits", "all"])
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    if a.stage in ("taxa", "all"):
        stage_taxa(a.force)
    if a.stage in ("candidates", "all"):
        stage_candidates(a.limit)
    if a.stage in ("build", "all"):
        build(a.force, [x for x in a.only.split(",") if x])
    if a.stage in ("credits", "all"):
        stage_credits()


if __name__ == "__main__":
    main()
