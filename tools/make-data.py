"""Write data.js from tools/birds_specs.py + tools/bird_shapes.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from birds_art import PALETTE          # noqa: E402
from birds_specs import SPECS          # noqa: E402

shapes = json.loads((ROOT / "tools" / "bird_shapes.json").read_text())


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


rows = []
for s in SPECS:
    shape = shapes.get(s["id"])
    if not shape:
        raise SystemExit("missing shape for " + s["id"])
    rows.append(
        "[%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s]" % (
            q(s["id"]), q(s["cat"]), q(s["ja"]), q(s["en"]),
            q(s["desc_ja"]), q(s["desc_en"]), str(s["length"]), str(s["span"]),
            q(s["habitat_ja"]), q(s["habitat_en"]), q(s["food_ja"]), q(s["food_en"]),
            q(shape),
        )
    )

colors = ",".join(f'{k}:"{v}"' for k, v in PALETTE.items())

body = """// PENTO BIRDS — 100 birds and 515 boards.
// Every silhouette and every puzzle illustration is original work generated from
// tools/birds_specs.py, so the shape strings are rasterised straight from the
// same drawings and a board is exactly the bird's shape. The encyclopedia shows
// separately licensed real photographs (assets/photos, see photo-credits.js).
const RAW=[
%s
];
const COLORS={%s};
const BIRDS=RAW.map(([id,category,ja,en,descJa,descEn,length,span,habitatJa,habitatEn,foodJa,foodEn,shape])=>({id,category,ja,en,descJa,descEn,length,span,habitatJa,habitatEn,foodJa,foodEn,shape}));
""" % (",\n".join(rows), colors)

(ROOT / "data.js").write_text(body)
print("data.js", len(body), "chars,", len(rows), "birds")
