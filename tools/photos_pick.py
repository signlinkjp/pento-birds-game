#!/usr/bin/env python3
"""Review the candidate photos of one bird and choose the one that ships.

    python3 tools/photos_pick.py strip parrot_grey          # preview grid (0-11)
    python3 tools/photos_pick.py choose parrot_grey 3       # ship candidate 3
    python3 tools/photos_pick.py more parrot_grey           # widen the pool

A strip is written to downloads/pento-birds-photo-preview/pick-<id>.png.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "tools" / "photos"
PREVIEW = Path("/workspace/downloads/pento-birds-photo-preview")
UA = "PentoBirds/1.0 (https://signlinkjp.github.io/pento-birds-game/)"


def rows(bid: str) -> list[dict]:
    return json.loads((CACHE / "candidates" / f"{bid}.json").read_text())


def thumb(row: dict, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 2000:
        return True
    url = (row.get("original") or row["url"])
    for size in ("medium", "large", "small"):
        u = url.replace("/square.", f"/{size}.")
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                dest.write_bytes(r.read())
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


def strip(bid: str, start: int = 0, n: int = 12) -> None:
    PREVIEW.mkdir(parents=True, exist_ok=True)
    cache = CACHE / "preview" / bid
    cache.mkdir(parents=True, exist_ok=True)
    rs = rows(bid)
    part = list(enumerate(rs))[start:start + n]
    CW, CH, LH = 300, 225, 44
    cols = 4
    height = ((len(part) + cols - 1) // cols) * (CH + LH)
    sheet = Image.new("RGB", (cols * CW, max(height, CH + LH)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (i, row) in enumerate(part):
        f = cache / f"{i}.jpg"
        ok = thumb(row, f)
        x = (k % cols) * CW
        y = (k // cols) * (CH + LH)
        if ok:
            im = Image.open(f).convert("RGB")
            im.thumbnail((CW - 6, CH - 6))
            sheet.paste(im, (x + 3, y + 3))
        d.text((x + 4, y + CH + 2), f"[{i}] {row['license']} {row.get('width')}x{row.get('height')}", fill="black")
        d.text((x + 4, y + CH + 18), row["author"][:38], fill="#444")
    out = PREVIEW / f"pick-{bid}.png"
    sheet.save(out)
    print(out, len(part))


def board(ids: list[str], n: int = 6, start: int = 0) -> None:
    """One row per bird, its first n candidates labelled with their index."""
    PREVIEW.mkdir(parents=True, exist_ok=True)
    CW, CH, LH = 230, 172, 30
    LAB = 170
    sheet = Image.new("RGB", (LAB + n * CW, len(ids) * (CH + LH)), "white")
    d = ImageDraw.Draw(sheet)
    for r, bid in enumerate(ids):
        y = r * (CH + LH)
        d.text((5, y + 8), bid, fill="black")
        cache = CACHE / "preview" / bid
        cache.mkdir(parents=True, exist_ok=True)
        for k, (i, row) in enumerate(list(enumerate(rows(bid)))[start:start + n]):
            f = cache / f"{i}.jpg"
            x = LAB + k * CW
            if thumb(row, f):
                im = Image.open(f).convert("RGB")
                im.thumbnail((CW - 4, CH - 2))
                sheet.paste(im, (x + 2, y + 1))
            d.text((x + 3, y + CH), f"{i}:{row['license']} {row.get('width')}x{row.get('height')}", fill="black")
    out = PREVIEW / f"board-{'_'.join(b.split('_')[0] for b in ids)[:40]}-{ids[0]}.png"
    sheet.save(out)
    print(out)


def choose(bid: str, index: int) -> None:
    path = CACHE / "choices.json"
    choices = json.loads(path.read_text()) if path.exists() else {}
    choices[bid] = index
    path.write_text(json.dumps(choices, ensure_ascii=False, indent=1, sort_keys=True))
    print(f"{bid} -> candidate {index}: {rows(bid)[index]['license']} {rows(bid)[index]['author']}")


def more(bid: str) -> None:
    """Ask iNaturalist for deeper pages and Commons for more files."""
    import fetch_photos as fp
    taxa = json.loads((CACHE / "taxa.json").read_text())[bid]
    path = CACHE / "candidates" / f"{bid}.json"
    rs = rows(bid)
    seen = {r["photo_id"] for r in rs}
    extra: list[dict] = []
    t = taxa["taxon_id"]
    for page in range(1, 5):
        url = (f"{fp.INAT}/observations?taxon_id={t}&photo_license=cc0"
               f"&per_page=50&page={page}&order_by=votes&order=desc&quality_grade=research")
        data = fp.get_json(url)
        obs = data.get("results", [])
        for ob in obs:
            for ph in ob.get("photos", []):
                if (ph.get("license_code") or "").lower() != "cc0" or ph.get("id") in seen:
                    continue
                seen.add(ph["id"])
                dims = ph.get("original_dimensions") or {}
                login = (ob.get("user") or {}).get("login")
                extra.append({
                    "provider": "iNaturalist", "photo_id": ph["id"],
                    "url": ph["url"].replace("/square.", "/large."), "original": ph["url"],
                    "width": dims.get("width") or 0, "height": dims.get("height") or 0,
                    "license": "CC0", "author": f"iNaturalist: @{login}",
                    "source": f"https://www.inaturalist.org/observations/{ob.get('id')}",
                    "quality": ob.get("quality_grade"), "scientific": taxa.get("scientific"),
                })
        if len(obs) < 50:
            break
    extra = [e for e in extra if (e["width"] or 0) >= 900 and e["height"] and 1.05 <= e["width"] / e["height"] <= 2.4]
    rs += extra
    if len(extra) < 12 and taxa.get("scientific"):
        rs += [c for c in fp.commons_candidates(taxa["scientific"], 24) if c["photo_id"] not in seen]
    path.write_text(json.dumps(rs, ensure_ascii=False, indent=1))
    print(f"{bid}: {len(rs)} candidates ({len(extra)} new)")


if __name__ == "__main__":
    cmd = sys.argv[1]
    bid = sys.argv[2]
    if cmd == "strip":
        start = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        strip(bid, start)
    elif cmd == "choose":
        choose(bid, int(sys.argv[3]))
    elif cmd == "more":
        more(bid)
    elif cmd == "board":
        args = sys.argv[2:]
        start = 0
        if args and args[0].startswith("-"):
            start = int(args[0][1:])
            args = args[1:]
        board(args, start=start)
    else:
        raise SystemExit(__doc__)
