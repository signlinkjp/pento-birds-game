"""PENTO BIRDS — 100 original bird illustrations, built as SVG and rendered.

Every bird is drawn from scratch here (no third-party image), so the art and the
puzzle silhouettes share one source and the rights are unambiguous. The same
drawing is rasterised small to become the pentomino mask, so the board is exactly
the bird's shape.

    python3 tools/birds_art.py --ids penguin_emperor,mallard   # preview two
    python3 tools/birds_art.py --all                           # every bird

Outputs:
    assets/birds/{id}.webp      book art, transparent, 640 px
    assets/cutouts/{id}.webp    park cut-out, transparent, tight crop
    downloads/pento-birds-contact.png   labelled contact sheet for review
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ---------------------------------------------------------------- palette
# One letter is one puzzle colour. Art and board both read this table.
PALETTE = {
    "k": "#2f3040",  # near-black / charcoal
    "w": "#f7f1e4",  # cream white
    "r": "#d9534a",  # red
    "o": "#e8862e",  # orange
    "y": "#f2c33f",  # yellow
    "g": "#4f9d58",  # green
    "c": "#2aa39b",  # teal
    "b": "#3d7cc9",  # blue
    "p": "#e87fa2",  # pink
    "v": "#8a6cbb",  # violet
    "n": "#8b5e3c",  # brown
    "u": "#8e99a6",  # grey
    "s": "#bfe3ef",  # sky
    "d": "#225f4a",  # deep green
    "t": "#d9c49b",  # tan
    "x": "#a83a32",  # dark red
    "i": "#cfe4ae",  # pale green
    "m": "#5f4677",  # deep purple
}
OUT = "#2b2c3a"          # outline colour for every bird
GROUND = 208             # feet rest here


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lighten(h: str, amount: float) -> str:
    r, g, b = hex_rgb(h)
    return "#%02x%02x%02x" % tuple(int(c + (255 - c) * amount) for c in (r, g, b))


def darken(h: str, amount: float) -> str:
    r, g, b = hex_rgb(h)
    return "#%02x%02x%02x" % tuple(int(c * (1 - amount)) for c in (r, g, b))


def col(letter: str) -> str:
    return PALETTE.get(letter, "#8e99a6")


# ---------------------------------------------------------------- primitives
class SVG:
    def __init__(self):
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def ellipse(self, cx, cy, rx, ry, fill, rot=0, stroke=OUT, sw=3.0):
        self.add(
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
            f'transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})" fill="{fill}" '
            + (f'stroke="{stroke}" stroke-width="{sw}"' if stroke else "")
            + "/>"
        )

    def path(self, d, fill="none", stroke=OUT, sw=3.0, cap="round", join="round", extra=""):
        self.add(
            f'<path d="{d}" fill="{fill}" '
            + (f'stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}" stroke-linejoin="{join}"' if stroke else "")
            + f" {extra}/>"
        )

    def polygon(self, pts, fill, stroke=OUT, sw=3.0):
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(
            f'<polygon points="{p}" fill="{fill}" '
            + (f'stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else "")
            + "/>"
        )

    def line(self, x1, y1, x2, y2, stroke, sw, cap="round"):
        self.add(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}"/>'
        )

    def circle(self, cx, cy, r, fill, stroke=None, sw=0):
        self.add(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" '
            + (f'stroke="{stroke}" stroke-width="{sw}"' if stroke else "")
            + "/>"
        )

    def render(self) -> str:
        return "".join(self.parts)


def leaf(x1, y1, x2, y2, width, bend=0.0):
    """A pointed leaf from (x1,y1) to (x2,y2); bend shifts the belly."""
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    nx, ny = -dy, dx
    ln = math.hypot(nx, ny) or 1
    nx, ny = nx / ln, ny / ln
    c1 = (mx + nx * width / 2 + bend * dx, my + ny * width / 2 + bend * dy)
    c2 = (mx - nx * width / 2 + bend * dx, my - ny * width / 2 + bend * dy)
    return (
        f"M{x1:.1f},{y1:.1f} Q{c1[0]:.1f},{c1[1]:.1f} {x2:.1f},{y2:.1f} "
        f"Q{c2[0]:.1f},{c2[1]:.1f} {x1:.1f},{y1:.1f} Z"
    )


# ---------------------------------------------------------------- archetypes
# Each archetype gives the base skeleton; species tweak it through `dims`.
ARCH = {
    "song": dict(bx=104, by=140, brx=40, bry=30, brot=-8, hx=138, hy=106, hr=17,
                 n1=(122, 124), n2=(132, 116), nw=10, tail=(68, 146, -1, .3, 34, "medium"),
                 legs=((98, 168), (112, 168), 40, 4), wing=(114, 122, 74, 150, 22, "fold")),
    "crow": dict(bx=102, by=138, brx=44, bry=32, brot=-6, hx=142, hy=102, hr=18,
                 n1=(120, 122), n2=(134, 112), nw=12, tail=(64, 144, -1, .25, 48, "long"),
                 legs=((96, 168), (112, 168), 40, 5), wing=(116, 120, 70, 152, 24, "fold")),
    "parrot": dict(bx=104, by=134, brx=34, bry=44, brot=-10, hx=124, hy=90, hr=19,
                   n1=(114, 112), n2=(120, 100), nw=16, tail=(84, 168, -.45, 1, 54, "long"),
                   legs=((98, 176), (110, 176), 32, 5), wing=(112, 116, 86, 158, 20, "fold")),
    "owl": dict(bx=102, by=142, brx=42, bry=38, brot=0, hx=124, hy=104, hr=26,
                n1=None, n2=None, nw=0, tail=(66, 150, -1, .5, 22, "short"),
                legs=((96, 176), (112, 176), 32, 9), wing=(112, 122, 76, 154, 26, "fold")),
    "raptor": dict(bx=100, by=136, brx=46, bry=30, brot=-4, hx=140, hy=102, hr=17,
                   n1=(122, 120), n2=(134, 112), nw=12, tail=(60, 146, -1, .35, 34, "fan"),
                   legs=((98, 164), (114, 164), 44, 6), wing=(116, 120, 72, 150, 24, "fold")),
    "duck": dict(bx=96, by=148, brx=52, bry=26, brot=-2, hx=146, hy=108, hr=15,
                 n1=(132, 136), n2=(142, 122), nw=14, tail=(46, 144, -1, -.45, 26, "up"),
                 legs=((98, 172), (112, 172), 36, 5), wing=(112, 132, 66, 156, 22, "fold")),
    "swan": dict(bx=92, by=150, brx=54, bry=28, brot=0, hx=172, hy=82, hr=13,
                 n1=(132, 138), n2=(164, 98), nw=10, tail=(40, 146, -1, -.2, 22, "short"),
                 legs=((96, 176), (110, 176), 32, 5), wing=(110, 134, 62, 158, 24, "fold")),
    "wader": dict(bx=100, by=134, brx=42, bry=26, brot=-2, hx=152, hy=76, hr=14,
                  n1=(130, 122), n2=(148, 90), nw=9, tail=(60, 140, -1, .2, 18, "short"),
                  legs=((98, 158), (112, 158), 50, 4), wing=(112, 122, 70, 148, 20, "fold")),
    "flamingo": dict(bx=98, by=136, brx=44, bry=26, brot=0, hx=158, hy=78, hr=13,
                     n1=(128, 124), n2=(150, 92), nw=9, tail=(58, 142, -1, .2, 18, "short"),
                     legs=((100, 160), (114, 160), 48, 4), wing=(110, 124, 66, 150, 20, "fold")),
    "penguin": dict(bx=104, by=142, brx=36, bry=50, brot=0, hx=104, hy=82, hr=18,
                    n1=None, n2=None, nw=0, tail=(74, 184, -1, .6, 16, "short"),
                    legs=((96, 194), (112, 194), 14, 6), wing=(116, 110, 120, 168, 20, "flipper")),
    "ratite": dict(bx=102, by=144, brx=54, bry=38, brot=0, hx=170, hy=60, hr=12,
                   n1=(140, 122), n2=(164, 72), nw=12, tail=(52, 150, -1, .2, 20, "short"),
                   legs=((90, 178), (114, 178), 30, 8), wing=(112, 128, 78, 156, 22, "fold")),
    "humming": dict(bx=108, by=136, brx=26, bry=22, brot=8, hx=132, hy=116, hr=12,
                    n1=(124, 126), n2=(130, 120), nw=8, tail=(86, 144, -1, .5, 14, "short"),
                    legs=((104, 156), (112, 156), 20, 3), wing=(104, 122, 90, 82, 18, "up")),
    "seabird": dict(bx=100, by=138, brx=48, bry=28, brot=-2, hx=144, hy=104, hr=16,
                    n1=(126, 122), n2=(138, 112), nw=11, tail=(56, 146, -1, .25, 30, "medium"),
                    legs=((98, 166), (112, 166), 40, 5), wing=(114, 122, 64, 152, 26, "long")),
    "pelican": dict(bx=98, by=140, brx=50, bry=30, brot=0, hx=146, hy=100, hr=16,
                    n1=(128, 124), n2=(140, 110), nw=13, tail=(52, 146, -1, .3, 26, "medium"),
                    legs=((96, 170), (112, 170), 38, 6), wing=(114, 124, 66, 156, 26, "fold")),
    "toucan": dict(bx=100, by=136, brx=38, bry=36, brot=-6, hx=134, hy=96, hr=20,
                   n1=(118, 116), n2=(128, 106), nw=14, tail=(70, 168, -1, .5, 34, "short"),
                   legs=((100, 172), (112, 172), 36, 5), wing=(112, 122, 80, 158, 22, "fold")),
    "hornbill": dict(bx=100, by=136, brx=40, bry=36, brot=-4, hx=136, hy=98, hr=18,
                     n1=(118, 116), n2=(130, 108), nw=12, tail=(66, 166, -1, .4, 32, "long"),
                     legs=((100, 172), (112, 172), 36, 5), wing=(112, 122, 78, 158, 22, "fold")),
    "peacock": dict(bx=104, by=140, brx=36, bry=30, brot=0, hx=136, hy=92, hr=13,
                    n1=(120, 118), n2=(128, 100), nw=10, tail=(76, 148, -1, .3, 70, "fan"),
                    legs=((100, 170), (112, 170), 38, 4), wing=(112, 124, 84, 154, 18, "fold")),
    "fowl": dict(bx=102, by=142, brx=42, bry=34, brot=0, hx=140, hy=96, hr=14,
                 n1=(120, 118), n2=(132, 106), nw=12, tail=(62, 144, -1, -.6, 34, "up"),
                 legs=((98, 176), (114, 176), 32, 5), wing=(112, 124, 78, 156, 22, "fold")),
    "kingfisher": dict(bx=104, by=140, brx=34, bry=28, brot=0, hx=138, hy=112, hr=17,
                       n1=(122, 128), n2=(132, 120), nw=12, tail=(74, 148, -1, .35, 16, "short"),
                       legs=((102, 168), (112, 168), 30, 4), wing=(114, 124, 82, 152, 18, "fold")),
    "swallow": dict(bx=106, by=136, brx=36, bry=22, brot=0, hx=136, hy=116, hr=12,
                    n1=(124, 128), n2=(130, 122), nw=8, tail=(74, 138, -1, .15, 38, "fork"),
                    legs=((104, 158), (112, 158), 38, 3), wing=(112, 124, 96, 92, 20, "long")),
    "woodpecker": dict(bx=104, by=138, brx=32, bry=42, brot=-6, hx=128, hy=96, hr=15,
                       n1=(118, 114), n2=(124, 104), nw=12, tail=(82, 176, -1, .8, 34, "down"),
                       legs=((100, 176), (112, 176), 24, 5), wing=(112, 118, 86, 158, 18, "fold")),
    "kiwi": dict(bx=104, by=148, brx=44, bry=32, brot=0, hx=136, hy=118, hr=13,
                 n1=(122, 134), n2=(130, 124), nw=10, tail=None,
                 legs=((94, 178), (114, 178), 30, 7), wing=None),
    "birdofparadise": dict(bx=104, by=136, brx=38, bry=28, brot=-4, hx=136, hy=106, hr=13,
                           n1=(122, 124), n2=(130, 114), nw=9, tail=(72, 146, -1, .2, 54, "plumes"),
                           legs=((100, 168), (112, 168), 38, 4), wing=(112, 122, 84, 152, 20, "fold")),
    "grebe": dict(bx=104, by=158, brx=48, bry=24, brot=0, hx=140, hy=112, hr=14,
                  n1=(126, 144), n2=(136, 128), nw=10, tail=(60, 154, -1, .2, 12, "short"),
                  legs=((96, 176), (110, 176), 26, 4), wing=(114, 144, 74, 168, 18, "fold")),
    "nightjar": dict(bx=100, by=144, brx=46, bry=26, brot=0, hx=138, hy=118, hr=17,
                     n1=(122, 132), n2=(132, 126), nw=10, tail=(54, 148, -1, .35, 44, "long"),
                     legs=((98, 168), (110, 168), 12, 4), wing=(112, 136, 66, 148, 22, "fold")),
    "puffin": dict(bx=100, by=138, brx=36, bry=40, brot=-6, hx=124, hy=96, hr=20,
                   n1=(112, 116), n2=(120, 108), nw=15, tail=(72, 166, -1, .6, 20, "short"),
                   legs=((98, 178), (110, 178), 30, 5), wing=(112, 120, 84, 160, 20, "fold")),
}

# ---------------------------------------------------------------- decorations
def draw_tail(svg: SVG, spec, t, body):
    if not t:
        return
    x, y, dx, dy, ln, kind = t
    bx, by, brx, bry, brot = body
    # root the tail at the rear edge of the body so it stays visible
    x = bx - brx * 0.78
    y = by + bry * 0.12
    ln = ln * (1 + (spec.get("tail_grow", 0)))
    body = col(spec["palette"]["body"])
    wing = col(spec["palette"]["wing"])
    if kind == "fan":
        spread = spec.get("fan", 78)
        n = 9
        base_ang = math.degrees(math.atan2(dy, dx))
        for i in range(n):
            a = math.radians(base_ang - spread / 2 + spread * i / (n - 1))
            ex, ey = x + math.cos(a) * ln, y + math.sin(a) * ln
            svg.line(x, y, ex, ey, OUT, 9)
        for i in range(n):
            a = math.radians(base_ang - spread / 2 + spread * i / (n - 1))
            ex, ey = x + math.cos(a) * ln, y + math.sin(a) * ln
            svg.line(x, y, ex, ey, wing if i % 2 else body, 5)
        if spec.get("eyespots"):
            for i in range(n):
                a = math.radians(base_ang - spread / 2 + spread * i / (n - 1))
                ex, ey = x + math.cos(a) * (ln * .86), y + math.sin(a) * (ln * .86)
                svg.circle(ex, ey, 4.6, col("b"), OUT, 1.6)
                svg.circle(ex, ey, 2.2, col("d"))
        return
    if kind == "fork":
        svg.polygon([(x, y - 7), (x + dx * ln, y + dy * ln - 14), (x + dx * ln * .72, y + dy * ln * .55)], body)
        svg.polygon([(x, y + 7), (x + dx * ln, y + dy * ln + 14), (x + dx * ln * .72, y + dy * ln * .55)], body)
        return
    if kind == "plumes":
        for k, off in enumerate((-7, 0, 7)):
            ex, ey = x + dx * ln, y + dy * ln + off
            svg.path(f"M{x},{y} Q{x + dx * ln * .6},{y + dy * ln * .4 + off * .5} {ex},{ey}",
                     "none", OUT, 5)
            svg.path(f"M{x},{y} Q{x + dx * ln * .6},{y + dy * ln * .4 + off * .5} {ex},{ey}",
                     "none", spec["palette"].get("plume", "y"), 2.4)
            svg.circle(ex, ey, 3.4, spec["palette"].get("plume", "y"), OUT, 1.4)
        return
    # straight tails
    w = 16 if kind == "short" else 20 if kind == "medium" else 22
    tipx, tipy = x + dx * ln, y + dy * ln
    if kind == "up":
        tipy = y + dy * ln
        w *= .8
    svg.polygon([(x, y - w / 2), (tipx, tipy - w * .22), (tipx, tipy + w * .22), (x, y + w / 2)],
                body if kind != "down" else wing)


def draw_legs(svg: SVG, spec, legs, feathered=False, webbed=False, talons=False, bent=False):
    if not legs:
        return
    (x1, y1), (x2, y2), ln, w = legs
    c = col(spec["palette"]["legs"])
    ground = GROUND
    for i, (x, y) in enumerate(((x2, y2), (x1, y1))):
        if bent and i == 0:
            knee = (x + 9, y + ln * .34)
            ankle = (x + 1, y + ln * .72)
        else:
            knee = (x + (3 if i else -2), y + ln * .36)
            ankle = (x - 3 if i else x + 1, y + ln * .72)
        if feathered:
            svg.line(x, y, knee[0], knee[1], OUT, w + 8)
            svg.line(x, y, knee[0], knee[1], c, w + 2)
        else:
            svg.line(x, y, knee[0], knee[1], OUT, w + 3)
            svg.line(x, y, knee[0], knee[1], c, w)
        svg.line(knee[0], knee[1], ankle[0], ground - 2, OUT, w + 3)
        svg.line(knee[0], knee[1], ankle[0], ground - 2, c, w)
        fx = ankle[0]
        if webbed:
            svg.polygon([(fx - 8, ground - 3), (fx + 9, ground - 3), (fx + 1, ground + 6)], c, OUT, 2.2)
        elif talons:
            for a in (-8, 0, 8):
                svg.line(fx, ground - 2, fx + a, ground + 6, OUT, 4)
                svg.line(fx, ground - 2, fx + a, ground + 6, c, 2)
        else:
            for a in (-7, 0, 7):
                svg.line(fx, ground - 2, fx + a, ground + 4, OUT, 2.6)
                svg.line(fx, ground - 2, fx + a, ground + 4, c, 1.4)


def draw_wing(svg: SVG, spec, body, kind="fold"):
    if not body or kind == "none":
        return
    bx, by, brx, bry, brot = body
    p = spec["palette"]
    fill = col(p["wing"])
    if kind == "up":
        sx, sy = bx + brx * .1, by - bry * .5
        svg.path(leaf(sx - 4, sy, sx - 26, sy - 52, 18), fill)
        svg.path(leaf(sx + 7, sy, sx + 24, sy - 50, 15), fill)
        return
    if kind == "flipper":
        sx, sy = bx + brx * .55, by - bry * .35
        svg.path(leaf(sx, sy, bx + brx * .9, by + bry * .8, 18, bend=.02), fill)
        return
    # folded wing: one soft shape on the rear of the body with feather grooves
    sx, sy = bx + brx * .28, by - bry * .18
    ex, ey = bx - brx * .98, by + bry * .62
    svg.path(leaf(sx, sy, ex, ey, bry * .82, bend=.04), fill)
    for i in range(3):
        t = .5 + i * .16
        mx = sx + (ex - sx) * t
        my = sy + (ey - sy) * t
        svg.line(mx, my - bry * .16, mx - 9, my + bry * .2, darken(fill, .28), 1.8)
    if p.get("wingbar"):
        for i in (0, 8):
            svg.line(sx - brx * .22, sy + bry * .34 + i, sx - brx * .82, sy + bry * .58 + i,
                     col(p["wingbar"]), 4)


def draw_neck(svg: SVG, spec, n1, n2, w, head_r, head_cy, curve=0.0):
    if not n1:
        return
    x1, y1 = n1
    x2, y2 = n2
    mx, my = (x1 + x2) / 2 + curve, (y1 + y2) / 2
    # tapered band: wide at the body, narrower at the head
    def band(width):
        px, py = -(y2 - y1), (x2 - x1)
        ln = math.hypot(px, py) or 1
        px, py = px / ln, py / ln
        w1, w2 = width / 2, width * .34
        return (f"M{x1 + px * w1:.1f},{y1 + py * w1:.1f} Q{mx + px * w1 * .8:.1f},{my + py * w1 * .8:.1f} "
                f"{x2 + px * w2:.1f},{y2 + py * w2:.1f} L{x2 - px * w2:.1f},{y2 - py * w2:.1f} "
                f"Q{mx - px * w1 * .8:.1f},{my - py * w1 * .8:.1f} {x1 - px * w1:.1f},{y1 - py * w1:.1f} Z")
    svg.path(band(w + 6), OUT, OUT, 0, join="round")
    svg.path(band(w), col(spec["palette"]["body"]), None, 0)
    p = spec["palette"]
    if p.get("neckfront"):
        svg.path(band(w * .4), col(p["neckfront"]), None, 0)
    p = spec["palette"]
    if p.get("neckfront"):
        svg.path(band(w * .42), col(p["neckfront"]), None, 0)
    if p.get("neckring"):
        t = .55
        bx = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t * t * x2
        by = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t * t * y2
        svg.line(bx - w * .55, by, bx + w * .55, by, col(p["neckring"]), 5)


def draw_bill(svg: SVG, spec, hx, hy, hr):
    p = spec["palette"]
    kind = spec.get("bill", "cone")
    ln = spec.get("bill_len", 14)
    fill = col(p["bill"])
    bx = hx + hr * .72
    by = hy + hr * .22
    if kind == "needle":
        svg.line(bx, by, bx + ln, by + 1, OUT, 5)
        svg.line(bx, by, bx + ln, by + 1, fill, 2.2)
        return
    if kind == "hook":
        svg.path(f"M{bx},{by - 6} L{bx + ln * .82},{by - 3} Q{bx + ln + 3},{by + 2} {bx + ln - 3},{by + 9} "
                 f"L{bx + ln - 7},{by + 4} L{bx},{by + 6} Z", fill)
        svg.line(bx, by + 1, bx + ln * .62, by + 1, darken(fill, .3), 1.6)
        return
    if kind == "flat":
        svg.path(f"M{bx},{by - 6} L{bx + ln},{by - 5} Q{bx + ln + 5},{by} {bx + ln},{by + 5} "
                 f"L{bx},{by + 6} Z", fill)
        return
    if kind == "dagger":
        svg.polygon([(bx, by - 5), (bx + ln, by + 1), (bx, by + 6)], fill)
        return
    if kind == "pouch":
        svg.path(f"M{bx},{by - 6} L{bx + ln * .9},{by - 4} Q{bx + ln + 4},{by} {bx + ln * .8},{by + 5} "
                 f"L{bx},{by + 4} Z", fill)
        svg.path(f"M{bx + 2},{by + 4} Q{bx + ln * .55},{by + ln * .62} {bx + ln * .82},{by + 4} Z",
                 col(p.get("pouch", "o")))
        return
    if kind == "toucan":
        svg.path(f"M{bx},{by - 9} C{bx + ln * .45},{by - 16} {bx + ln * .95},{by - 10} {bx + ln},{by} "
                 f"C{bx + ln},{by + 9} {bx + ln * .5},{by + 10} {bx},{by + 7} Z", fill)
        svg.path(f"M{bx + 4},{by - 2} Q{bx + ln * .55},{by + 3} {bx + ln - 2},{by + 1}",
                 "none", darken(fill, .25), 3)
        svg.circle(bx + ln * .3, by - 3, 3.4, col("y"))
        return
    if kind == "curvedown":
        svg.path(f"M{bx},{by - 3} Q{bx + ln * .7},{by + 1} {bx + ln * .92},{by + 13} "
                 f"Q{bx + ln * .55},{by + 8} {bx},{by + 6} Z", fill)
        return
    if kind == "spoon":
        svg.polygon([(bx, by - 4), (bx + ln * .7, by + 1), (bx, by + 5)], fill)
        svg.ellipse(bx + ln * .78, by + 1, ln * .26, ln * .2, fill)
        return
    if kind == "cross":
        svg.polygon([(bx, by - 4), (bx + ln, by - 8), (bx + ln * .7, by)], fill)
        svg.polygon([(bx, by + 4), (bx + ln, by + 8), (bx + ln * .7, by)], fill)
        return
    if kind == "chisel":
        svg.polygon([(bx, by - 5), (bx + ln, by - 3), (bx + ln, by + 3), (bx, by + 5)], fill)
        return
    # cone
    svg.polygon([(bx, by - 5), (bx + ln, by + 1), (bx, by + 6)], fill)


def draw_crest(svg: SVG, spec, hx, hy, hr):
    kind = spec.get("crest")
    if not kind:
        return
    c = col(spec.get("crest_color") or spec["palette"].get("crest") or spec["palette"]["body"])
    if kind == "spike":
        for dx, h, w in ((-7, 18, 5), (2, 24, 5), (10, 16, 5)):
            svg.polygon([(hx + dx - w, hy - hr + 3), (hx + dx + w, hy - hr + 3), (hx + dx + 2, hy - hr - h)], c)
    elif kind == "fan":
        for i in range(5):
            a = math.radians(-150 + i * 15)
            ex, ey = hx + math.cos(a) * (hr + 20), hy + math.sin(a) * (hr + 20)
            svg.line(hx, hy - hr + 2, ex, ey, OUT, 7)
            svg.line(hx, hy - hr + 2, ex, ey, c, 3)
    elif kind == "tuft":
        svg.path(f"M{hx - 2},{hy - hr + 4} Q{hx - 14},{hy - hr - 14} {hx - 6},{hy - hr - 20}", "none", OUT, 6)
        svg.path(f"M{hx - 2},{hy - hr + 4} Q{hx - 14},{hy - hr - 14} {hx - 6},{hy - hr - 20}", "none", c, 3)
        svg.path(f"M{hx + 4},{hy - hr + 3} Q{hx + 12},{hy - hr - 12} {hx + 16},{hy - hr - 18}", "none", OUT, 6)
        svg.path(f"M{hx + 4},{hy - hr + 3} Q{hx + 12},{hy - hr - 12} {hx + 16},{hy - hr - 18}", "none", c, 3)
    elif kind == "comb":
        for i, dx in enumerate((-8, 0, 8)):
            svg.circle(hx + dx, hy - hr + 1, 6, col("r"), OUT, 2)
    elif kind == "curl":
        svg.path(f"M{hx},{hy - hr + 4} Q{hx - 6},{hy - hr - 22} {hx + 16},{hy - hr - 18}", "none", OUT, 6)
        svg.path(f"M{hx},{hy - hr + 4} Q{hx - 6},{hy - hr - 22} {hx + 16},{hy - hr - 18}", "none", c, 3)


def draw_pattern(svg: SVG, spec, hx, hy, hr, bx, by, brx, bry):
    kind = spec.get("pattern")
    p = spec["palette"]
    c = col(p.get("pattern", "k"))
    if kind == "eyestripe":
        svg.line(hx - hr - 8, hy - 2, hx + hr * .4, hy - 5, c, 5)
    elif kind == "mask":
        svg.ellipse(hx + 1, hy - 3, hr * .95, hr * .78, c, 0)
    elif kind == "crown":
        svg.path(f"M{hx - hr + 2},{hy - hr * .45} A{hr},{hr} 0 0 1 {hx + hr - 2},{hy - hr * .45} "
                 f"L{hx + hr - 4},{hy - hr * .1} L{hx - hr + 4},{hy - hr * .1} Z", c)
    elif kind == "bib":
        svg.ellipse(hx + 2, hy + hr * .75, hr * .55, hr * .5, c)
    elif kind == "cheek":
        svg.ellipse(hx + hr * .16, hy + hr * .38, hr * .42, hr * .38, c)
    elif kind == "neckring":
        pass
    elif kind == "wingspots":
        for i in range(5):
            svg.circle(bx - 6 + (i % 3) * 9, by - 8 + (i // 3) * 12, 2.6, c)
    elif kind == "breastband":
        svg.path(f"M{bx - brx * .5},{by + bry * .35} Q{bx},{by + bry * .62} {bx + brx * .45},{by + bry * .3}",
                 "none", c, 7)
    elif kind == "flank":
        svg.ellipse(bx + brx * .55, by + bry * .25, brx * .22, bry * .35, c)
    elif kind == "facepatch":
        svg.ellipse(hx + hr * .35, hy + hr * .1, hr * .42, hr * .5, c)
    elif kind == "owlface":
        for dx in (-.42, .42):
            svg.circle(hx + hr * dx, hy - hr * .08, hr * .46, c, OUT, 2)
        svg.path(f"M{hx - hr * .1},{hy + hr * .3} L{hx + hr * .12},{hy + hr * .5} L{hx + hr * .34},{hy + hr * .3} Z",
                 col("y"), OUT, 2)
    elif kind == "brow":
        svg.path(f"M{hx - hr * .2},{hy - hr * .5} Q{hx + hr * .5},{hy - hr * .62} {hx + hr * .85},{hy - hr * .2}",
                 "none", c, 6)
    elif kind == "throat":
        svg.ellipse(hx + hr * .1, hy + hr * .85, hr * .5, hr * .42, c)


def draw_eye(svg: SVG, spec, hx, hy, hr):
    def one(ex, ey, r):
        svg.circle(ex, ey, r + 1.6, "#ffffff", OUT, 1.6)
        svg.circle(ex + .6, ey, r * .78, "#1d1d28")
        svg.circle(ex + r * .3, ey - r * .35, r * .22, "#ffffff")
    if spec.get("pattern") == "owlface":
        one(hx - hr * .4, hy - hr * .1, max(3, hr * .2))
        one(hx + hr * .4, hy - hr * .1, max(3, hr * .2))
        return
    one(hx + hr * .42, hy - hr * .18, max(2.6, hr * .2))


# ---------------------------------------------------------------- build
def build_svg(spec) -> str:
    arch = dict(ARCH[spec["arch"]])
    for k, v in spec.get("dims", {}).items():
        arch[k] = v
    p = spec["palette"]
    body_c = col(p["body"])
    svg = SVG()

    # defs: soft top-light gradients keyed by the bird id
    gid = spec["id"]
    svg.add(
        f'<defs><linearGradient id="bg{gid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{lighten(body_c, .22)}"/>'
        f'<stop offset="1" stop-color="{body_c}"/></linearGradient>'
        f'<linearGradient id="wg{gid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{lighten(col(p["wing"]), .18)}"/>'
        f'<stop offset="1" stop-color="{col(p["wing"])}"/></linearGradient>'
        f'<linearGradient id="hg{gid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{lighten(col(p.get("head", p["body"])), .22)}"/>'
        f'<stop offset="1" stop-color="{col(p.get("head", p["body"]))}"/></linearGradient></defs>'
    )

    sit = {"song": 12, "crow": 9, "parrot": 7, "owl": 5, "raptor": 7, "duck": 6,
           "swan": 3, "wader": 0, "flamingo": 0, "penguin": 0, "ratite": 0,
           "humming": 7, "seabird": 8, "pelican": 6, "toucan": 7, "hornbill": 7,
           "peacock": 5, "fowl": 7, "kingfisher": 10, "swallow": 12, "woodpecker": 6,
           "kiwi": 4, "birdofparadise": 7, "grebe": 0, "nightjar": 10, "puffin": 9}.get(spec["arch"], 6)
    svg.add(f'<g transform="translate(0,{sit})">')
    body = (arch["bx"], arch["by"], arch["brx"], arch["bry"], arch["brot"])
    wing_kind = spec.get("wing_kind") or (arch["wing"][5] if arch["wing"] else "fold")
    draw_tail(svg, spec, arch["tail"], body)
    draw_legs(svg, spec, arch["legs"], feathered=spec.get("feathered_legs"),
              webbed=spec.get("webbed"), talons=spec.get("talons"), bent=spec.get("one_leg"))
    # raised wings sit behind the body; folded wings on top of it
    if wing_kind == "up":
        draw_wing(svg, spec, body, wing_kind)
    draw_neck(svg, spec, arch["n1"], arch["n2"], arch["nw"], arch["hr"], arch["hy"], spec.get("neck_curve", 0))
    svg.ellipse(arch["bx"], arch["by"], arch["brx"], arch["bry"], f"url(#bg{gid})", arch["brot"])
    if p.get("belly"):
        svg.ellipse(arch["bx"] + arch["brx"] * .16, arch["by"] + arch["bry"] * .26,
                    arch["brx"] * .6, arch["bry"] * .55, col(p["belly"]), arch["brot"], stroke=None)
    if wing_kind != "up":
        draw_wing(svg, spec, body, wing_kind)
    # head over the neck, then bill / crest / pattern
    hx, hy, hr = arch["hx"], arch["hy"], arch["hr"]
    svg.circle(hx, hy, hr, f"url(#hg{gid})")
    draw_pattern(svg, spec, hx, hy, hr, arch["bx"], arch["by"], arch["brx"], arch["bry"])
    draw_crest(svg, spec, hx, hy, hr)
    draw_bill(svg, spec, hx, hy, hr)
    if spec.get("wattle"):
        svg.ellipse(hx + hr * .55, hy + hr * .75, 5, 7, col("r"), 0)
    draw_eye(svg, spec, hx, hy, hr)
    if spec.get("extras"):
        for e in spec["extras"]:
            e(svg, spec, arch)
    svg.add("</g>")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240" width="640" height="640">'
        + svg.render() + "</svg>"
    )


# ---------------------------------------------------------------- rasterise
def render_pngs(svgs: dict[str, str]) -> dict[str, bytes]:
    """One transparent sprite sheet, then crop each cell (fast)."""
    from playwright.sync_api import sync_playwright
    import io as _io

    cols, cell = 10, 512
    rows = (len(svgs) + cols - 1) // cols
    items = "".join(
        f'<div class="cell" id="c{i}">{s}</div>' for i, s in enumerate(svgs.values())
    )
    html = (
        "<!doctype html><meta charset='utf-8'>"
        f"<style>html,body{{margin:0;background:transparent}}"
        f".cell{{width:{cell}px;height:{cell}px;float:left}}"
        f".cell svg{{display:block;width:{cell}px;height:{cell}px}}</style>{items}"
    )
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": cols * cell, "height": rows * cell},
                        device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        sheet = Image.open(_io.BytesIO(pg.screenshot(omit_background=True, full_page=True)))
        b.close()
    for i, bird_id in enumerate(svgs):
        x, y = (i % cols) * cell, (i // cols) * cell
        out[bird_id] = sheet.crop((x, y, x + cell, y + cell))
    return out


def trim(im: Image.Image, margin: float = .04) -> Image.Image:
    bbox = im.getchannel("A").getbbox()
    if not bbox:
        return im
    im = im.crop(bbox)
    pad = int(max(im.size) * margin)
    canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(im, (pad, pad))
    return canvas


def grid_from_png(im: Image.Image, spec) -> tuple[list[str], int, int]:
    """Raster coverage -> shape string rows of palette letters."""
    bbox = im.getchannel("A").getbbox()
    im = im.crop(bbox)
    w, h = im.size
    long_side = spec.get("grid", 13)
    if w >= h:
        cols, rows = long_side, max(8, min(15, round(long_side * h / w)))
    else:
        rows, cols = long_side, max(8, min(15, round(long_side * w / h)))
    alpha = im.getchannel("A").resize((cols, rows), Image.BOX)
    rgb = im.convert("RGB").resize((cols, rows), Image.BOX)
    cand = {}
    for key in ("body", "belly", "wing", "head", "bill", "legs", "pattern", "crest", "pouch", "plume"):
        if key in spec["palette"]:
            v = spec["palette"][key]
            if isinstance(v, str) and v in PALETTE:
                cand.setdefault(v, PALETTE[v])
    cand.setdefault("k", PALETTE["k"])
    cand.setdefault("u", PALETTE["u"])
    cand_rgb = {k: hex_rgb(v) for k, v in cand.items()}
    ap, pp = alpha.load(), rgb.load()
    out_rows = []
    for ry in range(rows):
        line = ""
        for rx in range(cols):
            if ap[rx, ry] / 255 < 0.42:
                line += "."
                continue
            avg = pp[rx, ry]
            best = min(cand_rgb, key=lambda k: sum((avg[i] - cand_rgb[k][i]) ** 2 for i in range(3)))
            line += best
        out_rows.append(line)
    while out_rows and set(out_rows[0]) == {"."}:
        out_rows.pop(0)
    while out_rows and set(out_rows[-1]) == {"."}:
        out_rows.pop()
    min_left = min((len(r) - len(r.lstrip(".")) for r in out_rows if set(r) != {"."}), default=0)
    out_rows = [r[min_left:] for r in out_rows]
    width = max(len(r.rstrip(".")) for r in out_rows)
    out_rows = [r[:width].ljust(width, ".") for r in out_rows]
    return out_rows, width, len(out_rows)


# ---------------------------------------------------------------- contact sheet
def contact_sheet(items, path: Path, cols=10, label_h=20):
    cell = 200
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label_h) + 10), "#eef3f6")
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(str(ROOT / "assets/fonts/NotoSansJP-Bold.otf"), 13)
    except Exception:
        font = ImageFont.load_default()
    for i, (bid, im) in enumerate(items):
        cx, cy = (i % cols) * cell, (i // cols) * (cell + label_h)
        im = im.copy()
        im.thumbnail((cell - 8, cell - 8))
        sheet.paste(im, (cx + (cell - im.width) // 2, cy + (cell - im.height) // 2), im)
        d.text((cx + 8, cy + cell + 2), bid, fill="#33414d", font=font)
    sheet.save(path)
    print("contact sheet:", path)


def main():
    from birds_specs import SPECS

    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--sheet", default="downloads/pento-birds-contact.png")
    args = ap.parse_args()
    chosen = SPECS if args.all else [s for s in SPECS if s["id"] in args.ids.split(",")]
    if not chosen:
        print("no birds selected")
        return
    svgs = {s["id"]: build_svg(s) for s in chosen}
    pngs = render_pngs(svgs)
    (ROOT / "assets/birds").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets/cutouts").mkdir(parents=True, exist_ok=True)
    items = []
    shapes = {}
    for s in chosen:
        im = pngs[s["id"]].convert("RGBA")
        art = trim(im)
        art.thumbnail((640, 640), Image.LANCZOS)
        art.save(ROOT / "assets/birds" / f"{s['id']}.webp", "WEBP", quality=88, method=6)
        cut = trim(im, .03)
        cut.thumbnail((460, 460), Image.LANCZOS)
        cut.save(ROOT / "assets/cutouts" / f"{s['id']}.webp", "WEBP", quality=86, method=6)
        rows, w, h = grid_from_png(im, s)
        shapes[s["id"]] = "/".join(r.ljust(w, ".") for r in rows)
        items.append((s["id"], art))
    shape_file = ROOT / "tools" / "bird_shapes.json"
    merged = json.loads(shape_file.read_text()) if shape_file.exists() else {}
    merged.update(shapes)
    shape_file.write_text(json.dumps(merged, ensure_ascii=False, indent=0))
    contact_sheet(items, Path("/workspace") / args.sheet)
    for s in chosen:
        rows = shapes[s["id"]].split("/")
        filled = sum(1 for r in rows for c in r if c != ".")
        print(f"{s['id']:26s} {len(rows[0])}x{len(rows)}  cells={filled}")


if __name__ == "__main__":
    main()
