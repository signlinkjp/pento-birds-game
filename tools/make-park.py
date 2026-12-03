"""PENTO BIRDS — the bird park background (2000 x 1150), drawn as SVG."""
import io
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
W, H = 2000, 1150


def hill(cx, cy, rx, ry, fill, op=1):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{op}"/>'


def tree(x, y, s, dark="#3f8a58", light="#5aa86a", trunk="#7b5535"):
    return (
        f'<rect x="{x-4*s}" y="{y-8*s}" width="{8*s}" height="{20*s}" rx="{3*s}" fill="{trunk}"/>'
        f'<circle cx="{x}" cy="{y-20*s}" r="{22*s}" fill="{dark}"/>'
        f'<circle cx="{x-12*s}" cy="{y-12*s}" r="{15*s}" fill="{light}"/>'
        f'<circle cx="{x+13*s}" cy="{y-14*s}" r="{16*s}" fill="{light}"/>'
    )


def pine(x, y, s, fill="#357a52"):
    return (f'<polygon points="{x},{y-58*s} {x-22*s},{y-10*s} {x+22*s},{y-10*s}" fill="{fill}"/>'
            f'<polygon points="{x},{y-40*s} {x-26*s},{y+6*s} {x+26*s},{y+6*s}" fill="{fill}"/>'
            f'<rect x="{x-4*s}" y="{y+4*s}" width="{8*s}" height="{16*s}" fill="#7b5535"/>')


def palm(x, y, s, lean=1):
    return (
        f'<path d="M{x},{y} Q{x+8*s*lean},{y-40*s} {x+14*s*lean},{y-78*s}" stroke="#9c7448" stroke-width="{9*s}" fill="none" stroke-linecap="round"/>'
        f'<g stroke="#3f9b62" stroke-width="{11*s}" fill="none" stroke-linecap="round">'
        f'<path d="M{x+14*s*lean},{y-78*s} Q{x-30*s},{y-96*s} {x-58*s},{y-78*s}"/>'
        f'<path d="M{x+14*s*lean},{y-78*s} Q{x+50*s},{y-102*s} {x+78*s},{y-84*s}"/>'
        f'<path d="M{x+14*s*lean},{y-78*s} Q{x-6*s},{y-114*s} {x-24*s},{y-118*s}"/>'
        f'<path d="M{x+14*s*lean},{y-78*s} Q{x+34*s},{y-118*s} {x+52*s},{y-112*s}"/>'
        f'<path d="M{x+14*s*lean},{y-78*s} Q{x+10*s},{y-52*s} {x+40*s},{y-46*s}"/>'
        f'</g>'
    )


def cloud(x, y, s, op=.8):
    return (f'<g fill="#ffffff" opacity="{op}">'
            f'<ellipse cx="{x}" cy="{y}" rx="{40*s}" ry="{20*s}"/>'
            f'<ellipse cx="{x-34*s}" cy="{y+6*s}" rx="{26*s}" ry="{15*s}"/>'
            f'<ellipse cx="{x+36*s}" cy="{y+7*s}" rx="{28*s}" ry="{16*s}"/>'
            f'</g>')


def svg():
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    p.append('<defs>'
             '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9f0ee"/><stop offset=".45" stop-color="#eaf6e8"/><stop offset="1" stop-color="#f7f3dd"/></linearGradient>'
             '<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7cc9d8"/><stop offset="1" stop-color="#58b0c6"/></linearGradient>'
             '<linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a4a5e"/><stop offset="1" stop-color="#376358"/></linearGradient>'
             '<linearGradient id="mtn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b9c9d4"/><stop offset="1" stop-color="#8fa6b4"/></linearGradient>'
             '</defs>')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    # sun
    p.append('<circle cx="1520" cy="150" r="80" fill="#ffe9a8" opacity=".9"/>')
    for x, y, s in ((300, 120, 1.2), (900, 90, 1), (1250, 190, .8), (1750, 120, 1.1)):
        p.append(cloud(x, y, s))
    # sea (left)
    p.append('<path d="M0 240 Q180 200 360 260 Q520 320 470 430 L470 1150 L0 1150 Z" fill="url(#sea)"/>')
    p.append('<path d="M0 250 Q200 220 350 280" stroke="#ffffff" stroke-width="9" fill="none" opacity=".45"/>')
    for y in range(340, 900, 90):
        p.append(f'<path d="M40 {y} q30 -14 60 0 q30 14 60 0" stroke="#d8f4f7" stroke-width="6" fill="none" opacity=".7"/>')
    # islands
    p.append('<ellipse cx="230" cy="430" rx="120" ry="34" fill="#f0dfae"/>')
    p.append('<ellipse cx="230" cy="424" rx="92" ry="24" fill="#c9e5a7"/>')
    p.append(palm(230, 430, .75))
    p.append('<ellipse cx="120" cy="760" rx="86" ry="24" fill="#f0dfae"/>')
    # land base
    p.append('<path d="M420 420 Q700 330 1000 380 Q1300 430 1500 400 Q1750 370 2000 300 L2000 1150 L420 1150 Z" fill="#a8d5a2"/>')
    p.append(hill(760, 760, 420, 150, "#9ccf97"))
    p.append(hill(1300, 840, 500, 170, "#93c98f"))
    p.append(hill(1720, 700, 360, 130, "#a2d29c"))
    # wetland lake (centre-left)
    p.append('<path d="M470 640 Q560 590 700 620 Q820 650 840 720 Q850 800 740 820 Q600 842 500 790 Q430 740 470 640 Z" fill="#8fd4d6"/>')
    p.append('<path d="M480 660 Q580 620 700 646" stroke="#e6fbfb" stroke-width="7" fill="none" opacity=".7"/>')
    # reeds
    for i in range(14):
        x = 470 + i * 24
        p.append(f'<path d="M{x} 790 q-8 -40 2 -70" stroke="#4a8f52" stroke-width="6" fill="none" stroke-linecap="round"/>')
        p.append(f'<ellipse cx="{x+2}" cy="716" rx="5" ry="12" fill="#8a5a3b"/>')
    # forest (centre)
    for x, y, s in ((980, 520, 1.1), (1060, 500, .9), (1120, 540, 1.2), (940, 560, .8),
                    (1180, 560, .9), (1030, 600, 1.0), (1100, 620, .85), (1210, 610, 1.1),
                    (960, 660, .95), (1150, 680, .8)):
        p.append(tree(x, y, s))
    for x, y, s in ((900, 500, .9), (1230, 500, .8)):
        p.append(pine(x, y, s))
    # meadow (right-centre)
    for x in range(1180, 1560, 60):
        p.append(f'<circle cx="{x}" cy="{720+ (x%3)*14}" r="7" fill="#f7e08a"/>')
        p.append(f'<circle cx="{x+22}" cy="{748+ (x%4)*10}" r="5" fill="#ffffff"/>')
    p.append('<path d="M1120 760 Q1300 700 1500 760" stroke="#c8e6b8" stroke-width="14" fill="none" opacity=".8"/>')
    # mountains (right)
    p.append('<polygon points="1620,520 1800,230 1980,520" fill="url(#mtn)"/>')
    p.append('<polygon points="1800,230 1856,326 1746,326" fill="#ffffff"/>')
    p.append('<polygon points="1480,540 1640,320 1810,540" fill="#a3b8c4"/>')
    p.append('<polygon points="1640,320 1688,392 1596,392" fill="#ffffff"/>')
    p.append('<path d="M1520 560 Q1700 470 1900 540" stroke="#cfe3cf" stroke-width="16" fill="none" opacity=".7"/>')
    # tropics (far right bottom)
    p.append('<path d="M1780 760 Q1880 720 2000 740 L2000 1150 L1740 1150 Q1700 940 1780 760 Z" fill="#f2e3b8"/>')
    p.append(palm(1850, 900, 1.15))
    p.append(palm(1940, 810, .9, -1))
    p.append('<ellipse cx="1800" cy="1010" rx="70" ry="26" fill="#8fd4d6"/>')
    # night grove (bottom-left)
    p.append('<path d="M0 920 Q180 860 380 930 Q470 970 470 1150 L0 1150 Z" fill="url(#night)"/>')
    for x, y, s in ((70, 1010, .9), (160, 980, 1.0), (260, 1030, .8), (350, 990, .85), (430, 1040, .8)):
        p.append(tree(x, y, s, dark="#2f5c50", light="#3d7060", trunk="#4c3a2c"))
    for x, y in ((90, 940), (200, 930), (300, 960), (380, 925), (140, 1000), (320, 1010), (60, 970)):
        p.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#f9e6a0" opacity=".9"/>')
    # paths
    p.append('<path d="M470 900 Q760 860 1000 880 Q1250 900 1500 860" stroke="#e8dcb0" stroke-width="26" fill="none" opacity=".65" stroke-linecap="round"/>')
    p.append('</svg>')
    return "".join(p)


def main():
    out_dir = ROOT / "assets/park"
    out_dir.mkdir(parents=True, exist_ok=True)
    html = ("<!doctype html><meta charset='utf-8'><style>html,body{margin:0;background:#fff}"
            f"svg{{display:block;width:{W}px;height:{H}px}}</style>" + svg())
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.set_content(html, wait_until="load")
        png = pg.screenshot(full_page=True)
        b.close()
    im = Image.open(io.BytesIO(png)).convert("RGB")
    im.save(out_dir / "bird-park.webp", "WEBP", quality=84, method=6)
    print("wrote", out_dir / "bird-park.webp", im.size)


if __name__ == "__main__":
    main()
