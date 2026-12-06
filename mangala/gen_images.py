#!/usr/bin/env python3
"""Generate the pit and store SVGs used by the README board.

Run once (or after changing the look):  python3 mangala/gen_images.py

The look follows a traditional carved Turkish Mangala board: weathered,
unvarnished grey-brown oak; round carved bowls whose insides are lighter
wood with concave shading; smooth, matte, slightly irregular river pebbles;
tall rectangular stores with a carved leaf panel.

GitHub draws its own table borders, padding and striped rows around every
cell and they can't be styled. Each image is therefore a full-bleed
weathered-wood tile, so the board reads as one slab cut by GitHub's thin
grid lines.

Files (N = 0..48 stones):
    pit-N.svg            plain pit
    pit-N-on.svg         playable (warm amber glow), N >= 1
    pit-N-from.svg       the pit played last move (dashed blue ring)
    pit-N-land.svg       where the last stone landed (solid blue ring + dot)
    pit-N-from-on.svg, pit-N-land-on.svg    both at once, N >= 1
    store-N.svg, store-N-land.svg

The art is drawn in an 80-unit-wide viewBox and shown at width=64.
"""
import math
import os
import random

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
TOTAL = 48
STYLE = os.environ.get("MANGALA_STYLE", "tile")   # "tile" or "bowl"

# Muted river-pebble palette: sage, grey-green, blue-grey, cream, olive,
# slate, pale jade, moss.
PEBBLES = ["#9fb19c", "#7f958a", "#8a9fab", "#dcd4bf", "#8b8550",
           "#6f8492", "#aebfae", "#62796a"]

FONT = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
GOLD, GOLD_DEEP = "#ffc94a", "#e89a0c"   # playable
MARK, MARK_EDGE = "#3d9df2", "#0d3558"   # last move


def _mix(hex_color, other, t):
    a = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def defs(seed, w, h, extra=""):
    pebbles = "".join(
        f'<radialGradient id="p{i}" cx=".4" cy=".36" r=".72">'
        f'<stop offset="0" stop-color="{_mix(c, "#ffffff", .28)}"/>'
        f'<stop offset=".55" stop-color="{c}"/>'
        f'<stop offset="1" stop-color="{_mix(c, "#1a1a14", .38)}"/>'
        f'</radialGradient>'
        for i, c in enumerate(PEBBLES))
    return (
        "<defs>"
        # weathered oak: grey-brown, a touch lighter top left
        '<linearGradient id="oak" x1="0" y1="0" x2=".6" y2="1">'
        '<stop offset="0" stop-color="#8f7a63"/>'
        '<stop offset="1" stop-color="#6c5947"/></linearGradient>'
        # long streaky grain from stretched noise
        f'<filter id="grain" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency=".012 .42" '
        f'numOctaves="3" seed="{seed}"/>'
        '<feColorMatrix values="0 0 0 0 .2  0 0 0 0 .14  0 0 0 0 .09  '
        '2.6 0 0 0 -1.12"/>'
        '<feComposite in2="SourceGraphic" operator="in"/></filter>'
        # bowl insides: lighter wood, shadow under the top rim, lit bottom
        '<linearGradient id="dish" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#5a4433"/>'
        '<stop offset=".3" stop-color="#94735a"/>'
        '<stop offset=".75" stop-color="#c7a582"/>'
        '<stop offset="1" stop-color="#d6b893"/></linearGradient>'
        # extra shade under the top lip (centre pushed down)
        '<radialGradient id="lipshade" cx=".5" cy=".72" r=".72">'
        '<stop offset=".62" stop-color="#2a1d12" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#2a1d12" stop-opacity=".75"/>'
        '</radialGradient>'
        '<radialGradient id="cup" cx=".5" cy=".58" r=".55">'
        '<stop offset=".6" stop-color="#3a2a1c" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#3a2a1c" stop-opacity=".45"/>'
        '</radialGradient>'
        '<linearGradient id="walls" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#3a2a1c" stop-opacity=".4"/>'
        '<stop offset=".18" stop-color="#3a2a1c" stop-opacity="0"/>'
        '<stop offset=".82" stop-color="#3a2a1c" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#3a2a1c" stop-opacity=".3"/>'
        '</linearGradient>'
        f'<filter id="ring" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency=".05 .22" '
        f'numOctaves="2" seed="{seed + 7}"/>'
        '<feColorMatrix values="0 0 0 0 .35  0 0 0 0 .25  0 0 0 0 .16  '
        '1.4 0 0 0 -.62"/>'
        '<feComposite in2="SourceGraphic" operator="in"/></filter>'
        # soft pebble shadows and highlights
        '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%">'
        '<feGaussianBlur stdDeviation="1.1"/></filter>'
        '<radialGradient id="hl">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f"{pebbles}{extra}</defs>")


def blob(x, y, rx, ry, rot, rnd):
    """A smooth, slightly irregular oval as a closed cubic path."""
    k = 8
    pts = []
    for i in range(k):
        a = 2 * math.pi * i / k
        j = 1 + rnd.uniform(-.06, .06)
        px, py = rx * j * math.cos(a), ry * j * math.sin(a)
        c, s = math.cos(rot), math.sin(rot)
        pts.append((x + px * c - py * s, y + px * s + py * c))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(k):           # Catmull-Rom -> Bezier
        p0, p1, p2, p3 = (pts[(i - 1) % k], pts[i], pts[(i + 1) % k],
                          pts[(i + 2) % k])
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += (f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} "
              f"{p2[0]:.1f},{p2[1]:.1f}")
    return d + "Z"


def pebbles(items, r, rnd):
    """items: (x, y, colour) list. Shadows in one blurred group, then
    pebbles back to front with a soft highlight."""
    if not items:
        return ""
    items = sorted(items, key=lambda t: t[1])
    shapes = []
    for x, y, ci in items:
        rx = r * rnd.uniform(1.08, 1.22)
        ry = r * rnd.uniform(.8, .9)
        rot = rnd.uniform(0, math.pi)
        shapes.append((x, y, ci, rx, ry, rot, blob(x, y, rx, ry, rot, rnd)))
    shadows = "".join(
        f'<path d="{d}" transform="translate({r * .2:.1f} {r * .32:.1f})"/>'
        for *_, d in shapes)
    out = [f'<g fill="#24180e" fill-opacity=".55" filter="url(#soft)">'
           f'{shadows}</g>']
    for x, y, ci, rx, ry, rot, d in shapes:
        out.append(f'<path d="{d}" fill="url(#p{ci})"/>'
                   f'<ellipse cx="{x - r * .3:.1f}" cy="{y - r * .32:.1f}" '
                   f'rx="{r * .5:.1f}" ry="{r * .32:.1f}" fill="url(#hl)" '
                   f'transform="rotate(-25 {x - r * .3:.1f} {y - r * .32:.1f})"/>')
    return "".join(out)


def bowl_pebbles(n, cx, cy, R, seed):
    """Sunflower-pack n pebbles into a round bowl; big piles overlap."""
    if n == 0:
        return ""
    rnd = random.Random(seed)
    r = max(4.4, min(9.0, .82 * R / math.sqrt(n)))
    golden = math.pi * (3 - math.sqrt(5))
    off = rnd.uniform(0, 2 * math.pi)
    items = []
    for i in range(n):
        d = math.sqrt((i + 0.5) / n) if n > 1 else 0
        a = i * golden + off + rnd.uniform(-.25, .25)
        reach = R - r * 1.15
        items.append((cx + reach * d * math.cos(a) + rnd.uniform(-.8, .8),
                      cy + reach * d * math.sin(a) + rnd.uniform(-.8, .8),
                      rnd.randrange(len(PEBBLES))))
    return pebbles(items, r, rnd)


def trough_pebbles(n, cx, cy, half_w, half_h, seed):
    """Fill a rectangular trough with pebbles growing from the middle."""
    if n == 0:
        return ""
    rnd = random.Random(seed)
    r = 7.6
    while True:
        dx, dy = 2.15 * r, 2.15 * r * .82
        w, h = half_w - r * 1.2, half_h - r
        pts = []
        j = -int(h / dy) - 1
        while j * dy <= h + .01:
            off = dx / 2 if j % 2 else 0
            i = -int(w / dx) - 2
            while i * dx + off <= w + .01:
                x = i * dx + off
                if abs(x) <= w + .01 and abs(j * dy) <= h + .01:
                    pts.append((x, j * dy))
                i += 1
            j += 1
        if len(pts) >= n or r < 4.4:
            break
        r -= .2
    pts.sort(key=lambda p: p[0] ** 2 + (p[1] * .7) ** 2 + rnd.uniform(0, 25))
    items = [(cx + x + rnd.uniform(-1, 1), cy + y + rnd.uniform(-1, 1),
              rnd.randrange(len(PEBBLES)))
             for x, y in (pts[k % len(pts)] for k in range(n))]
    return pebbles(items, r, rnd)


def badge(x, y, n, on):
    w = 22 if n < 10 else 28
    bg, fg, edge = (("#ffcc4d", "#2e1b05", "#fff3cf") if on
                    else ("#2f241b", "#f3eadb", "#b49a7c"))
    return (f'<rect x="{x - w / 2}" y="{y - 9}" width="{w}" height="18" rx="9" '
            f'fill="{bg}" stroke="{edge}" stroke-width="1.2"/>'
            f'<text x="{x}" y="{y + 4.6}" font-family="{FONT}" font-size="13" '
            f'font-weight="700" fill="{fg}" text-anchor="middle">{n}</text>')


def slab(w, h, rx):
    """Full-bleed weathered oak tile with streaky grain and a worn edge."""
    return (f'<rect width="{w}" height="{h}" rx="{rx}" fill="url(#oak)"/>'
            f'<rect width="{w}" height="{h}" rx="{rx}" fill="#000" '
            f'filter="url(#grain)"/>'
            f'<rect x=".7" y=".7" width="{w - 1.4}" height="{h - 1.4}" '
            f'rx="{rx}" fill="none" stroke="#3f3023" stroke-opacity=".7" '
            f'stroke-width="1.4"/>'
            f'<rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="{rx - 1}" '
            f'fill="none" stroke="#c8b49a" stroke-opacity=".25" '
            f'stroke-width="1"/>')


def hollow(shape, inner_grain=True):
    """Carved hollow: light wood, shadow under the top lip, lit bottom."""
    return (shape('fill="url(#dish)"')
            + (shape('fill="#000" filter="url(#ring)" opacity=".8"')
               if inner_grain else "")
            + shape('fill="url(#cup)"') + shape('fill="url(#lipshade)"')
            + shape('fill="url(#walls)"')
            + shape('fill="none" stroke="#2e2117" stroke-width="1.3"'))


GLOW = ('<filter id="glow" x="-30%" y="-30%" width="160%" height="160%">'
        '<feGaussianBlur stdDeviation="2.2"/></filter>')
PULSE = ('<animate attributeName="opacity" values=".55;1;.55" dur="2.4s" '
         'repeatCount="indefinite"/>')


def mark_ring(ring, dot_x, dot_y, mark):
    """Last-move marks in a cool blue, drawn just inside the carved edge so
    they sit apart from the warm amber playable ring outside it."""
    if mark is None:
        return ""
    if mark == "from":
        return ring(f'fill="none" stroke="{MARK}" stroke-width="2.4" '
                    f'stroke-dasharray="4.5 3.2" stroke-linecap="round"')
    return (ring(f'fill="none" stroke="{MARK}" stroke-width="2.4"')
            + f'<circle cx="{dot_x}" cy="{dot_y}" r="4.2" fill="{MARK}" '
              f'stroke="{MARK_EDGE}" stroke-width="1.2"/>')


def _pit_static(on, mark, cx=40, cy=37, R=29):
    """Everything of a pit except its stones and count: lip, playable glow,
    carved hollow and last-move mark, in 80x90 tile coordinates."""
    def circ(r):
        return lambda attrs: f'<circle cx="{cx}" cy="{cy}" r="{r}" {attrs}/>'

    # light catching the outer lip at the bottom of the carving
    lip = (f'<path d="M{cx - R + 3},{cy + 9} A{R + 1.5},{R + 1.5} 0 0 0 '
           f'{cx + R - 3},{cy + 9}" fill="none" stroke="#e6d3b5" '
           f'stroke-opacity=".45" stroke-width="1.4"/>')
    ring = ""
    if on:
        ring = (f'<g>{PULSE}<circle cx="{cx}" cy="{cy}" r="{R + 3.4}" '
                f'fill="none" stroke="{GOLD}" stroke-width="5" '
                f'filter="url(#glow)"/></g>'
                f'<circle cx="{cx}" cy="{cy}" r="{R + 2.6}" fill="none" '
                f'stroke="{GOLD_DEEP}" stroke-width="2.6"/>')
    return (f'{lip}{ring}{hollow(circ(R))}'
            f'{mark_ring(circ(R - 2.2), cx, cy - R + 2.2, mark)}')


def _pit_stones(n, on, seed, cx=40, cy=37, R=29):
    return bowl_pebbles(n, cx, cy + 1.5, R - 1, seed) + badge(cx, 79, n, on)


def pit(n, on, mark=None, chip=None):
    cx, cy, R = 40, 37, 29
    seed = n * 7 + (3 if on else 0) + {"from": 1, "land": 2}.get(mark, 0)

    if STYLE == "tile":
        base = slab(80, 90, 6)
    else:   # a carved wooden cup on a transparent background
        base = (f'<circle cx="{cx}" cy="{cy}" r="{R + 6}" fill="url(#oak)"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{R + 6}" fill="#000" '
                f'filter="url(#grain)"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{R + 5.4}" fill="none" '
                f'stroke="#3f3023" stroke-width="1.4"/>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="72" '
        f'viewBox="0 0 80 90">{defs(seed, 80, 90, GLOW if on else "")}'
        f'{base}{_pit_static(on, mark)}{_pit_stones(n, on, n)}'
        f'{chip_svg(chip, cx, 1.5) if chip else ""}</svg>')


def leaf_panel(x, y, w, h):
    """A small carved panel with a diamond and a leaf, as on the board."""
    cx, cy = x + w / 2, y + h / 2
    dw, dh = w / 2 - 4, h / 2 - 3.5
    diamond = (f"M{cx},{cy - dh} L{cx + dw},{cy} L{cx},{cy + dh} "
               f"L{cx - dw},{cy} Z")
    leaf = (f"M{cx - dw + 5},{cy} Q{cx},{cy - dh + 3} {cx + dw - 5},{cy} "
            f"Q{cx},{cy + dh - 3} {cx - dw + 5},{cy} Z")
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" '
            f'fill="#3a2b1e" fill-opacity=".28" stroke="#2e2117" '
            f'stroke-width="1"/>'
            f'<path d="{diamond}" fill="#a88b6c" fill-opacity=".55" '
            f'stroke="#2e2117" stroke-width="1"/>'
            f'<path d="{leaf}" fill="#c4a684" stroke="#3a2b1e" '
            f'stroke-width=".9"/>'
            f'<path d="M{cx - dw + 6},{cy} L{cx + dw - 6},{cy}" '
            f'stroke="#3a2b1e" stroke-width=".8"/>'
            f'<path d="M{x + 1},{y + h - 1} L{x + w - 1},{y + h - 1}" '
            f'stroke="#e6d3b5" stroke-opacity=".35" stroke-width="1"/>')


STORE_TROUGH = (12, 44, 56, 130, 8)   # x, y, w, h, rx in 80x200 coordinates


def _store_static(mark):
    tx, ty, tw, th, rx = STORE_TROUGH

    def rect(d):
        return lambda attrs: (f'<rect x="{tx + d}" y="{ty + d}" '
                              f'width="{tw - 2 * d}" height="{th - 2 * d}" '
                              f'rx="{rx - d / 2}" {attrs}/>')

    lip = (f'<path d="M{tx + 4},{ty + th + 1.5} L{tx + tw - 4},{ty + th + 1.5}" '
           f'stroke="#e6d3b5" stroke-opacity=".45" stroke-width="1.4"/>')
    mark_svg = ""
    if mark:
        mark_svg = (rect(2.2)(f'fill="none" stroke="{MARK}" stroke-width="2.4"')
                    + f'<circle cx="40" cy="{ty + 2.2}" r="4.2" fill="{MARK}" '
                      f'stroke="{MARK_EDGE}" stroke-width="1.2"/>')
    return leaf_panel(16, 10, 48, 28) + lip + hollow(rect(0)) + mark_svg


def _store_stones(n):
    tx, ty, tw, th, _ = STORE_TROUGH
    return (trough_pebbles(n, 40, ty + th / 2 + 1, tw / 2 - 2, th / 2 - 3,
                           100 + n)
            + badge(40, 187, n, False))


def store(n, mark=None):
    seed = 500 + n * 3 + (1 if mark else 0)
    base = slab(80, 200, 6) if STYLE == "tile" else (
        f'<rect x="4" y="4" width="72" height="192" rx="10" fill="url(#oak)"/>'
        f'<rect x="4" y="4" width="72" height="192" rx="10" fill="#000" '
        f'filter="url(#grain)"/>'
        f'<rect x="4.7" y="4.7" width="70.6" height="190.6" rx="10" '
        f'fill="none" stroke="#3f3023" stroke-width="1.4"/>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="160" '
        f'viewBox="0 0 80 200">{defs(seed, 80, 200)}'
        + base + _store_static(mark) + _store_stones(n) + "</svg>")


# ------------------------------------------------------------ public API ---

def pit_svg(n, on=False, mark=None, chip=None):
    """One pit tile (80x90 art shown at 64px). mark: None/"from"/"land".
    chip: short move preview such as "+1 ↻", "+5", "↻", "🏁" or "·"."""
    return pit(int(n), bool(on), mark, chip)


def store_svg(n, land=False):
    """One store tile (80x200 art shown at 64px)."""
    return store(int(n), "land" if land else None)


# ----------------------------------------------------------------- chips ---

CHIP_GOOD = ("#f4e6c4", "#2b1a0b", "#7a5530")    # fill, ink, edge: bone inlay
CHIP_NONE = ("#2f241b", "#cdb99c", "#8c7459")    # dark carved, muted ink


def _chip_icon(tok, x, y, ink):
    """Draw ↻ and 🏁 as paths so they look the same everywhere.
    (x, y) is the left edge / vertical centre. Returns (svg, width)."""
    if tok == "↻":
        r = 4.6
        cx, cy = x + r + .6, y
        a0, a1 = math.radians(-60), math.radians(235)
        sx, sy = cx + r * math.cos(a0), cy + r * math.sin(a0)
        ex, ey = cx + r * math.cos(a1), cy + r * math.sin(a1)
        return (f'<path d="M{sx:.1f},{sy:.1f} A{r},{r} 0 1 1 {ex:.1f},{ey:.1f}" '
                f'fill="none" stroke="{ink}" stroke-width="2" '
                f'stroke-linecap="round"/>'
                f'<path d="M{sx - 3.6:.1f},{sy - 1.6:.1f} L{sx + .9:.1f},'
                f'{sy - .2:.1f} L{sx - 1.1:.1f},{sy + 4:.1f} Z" fill="{ink}"/>',
                2 * r + 1.6)
    if tok == "🏁":
        px, top = x + 1, y - 6
        cells = "".join(
            f'<rect x="{px + 1.2 + c * 2.6:.1f}" y="{top + r * 2.6:.1f}" '
            f'width="2.6" height="2.6" fill="{ink}"/>'
            for r in range(3) for c in range(3) if (r + c) % 2 == 0)
        return (f'<rect x="{px + 1.2}" y="{top}" width="7.8" height="7.8" '
                f'fill="#fffaf0" stroke="{ink}" stroke-width=".8"/>{cells}'
                f'<path d="M{px},{top - .6} L{px},{y + 6.4}" stroke="{ink}" '
                f'stroke-width="1.6" stroke-linecap="round"/>', 10.5)
    if tok == "·":
        return (f'<circle cx="{x + 3}" cy="{y}" r="2.3" fill="{ink}"/>', 6)
    w = 7.6 * len(tok)
    return (f'<text x="{x + w / 2:.1f}" y="{y + 4.6:.1f}" font-family="{FONT}" '
            f'font-size="13.5" font-weight="800" fill="{ink}" '
            f'text-anchor="middle">{_esc(tok)}</text>', w)


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def chip_svg(text, cx, top):
    """A small inlaid pill centred at cx with its top edge at `top`."""
    toks = str(text).split()
    if not toks:
        return ""
    good = toks != ["·"]
    fill, ink, edge = CHIP_GOOD if good else CHIP_NONE
    h, gap, pad = 17, 3, 6
    parts, x, y = [], 0.0, top + h / 2
    for k, tok in enumerate(toks):
        svg, w = _chip_icon(tok, x, y, ink)
        parts.append((svg, w))
        x += w + gap
    inner = x - gap
    w = max(h, inner + 2 * pad)
    left = cx - w / 2
    shift = left + (w - inner) / 2
    return (f'<g><rect x="{left:.1f}" y="{top + 1.2:.1f}" width="{w:.1f}" '
            f'height="{h}" rx="{h / 2}" fill="#1c130b" fill-opacity=".45"/>'
            f'<rect x="{left:.1f}" y="{top}" width="{w:.1f}" height="{h}" '
            f'rx="{h / 2}" fill="{fill}" stroke="{edge}" stroke-width="1.1"/>'
            f'<g transform="translate({shift:.1f} 0)">'
            + "".join(s for s, _ in parts) + "</g></g>")


# ----------------------------------------------------------- whole board ---
#
# One continuous slab, laid out like the README table:
#
#     [P2 store] 12 11 10  9  8  7 [P1 store]
#                 0  1  2  3  4  5
#
# Pits and stores reuse the tile art in their own 80x90 / 80x200 frames,
# translated into place; all ids live in one shared <defs>.

BOARD_W, MARGIN, CELL = 712, 14, 84
ROW_TOP, ROW_BOT, BAND = 30, 140, 30
SLAB_H = 260
CAPTION_H = 40


def _cell(i):
    """Top-left of the 80-wide frame of index i (pit or store)."""
    if i == 13:
        return MARGIN, ROW_TOP
    if i == 6:
        return BOARD_W - MARGIN - 80, ROW_TOP
    col, y = (i, ROW_BOT) if i < 6 else (12 - i, ROW_TOP)
    return MARGIN + 80 + 10 + col * CELL + 2, y


def _centre(i):
    x, y = _cell(i)
    if i in (6, 13):
        tx, ty, tw, th, _ = STORE_TROUGH
        return x + 40, y + ty + th / 2
    return x + 40, y + 37


def _pit_seed(i, n):
    return n * 7 + (i % 3) * 1000


def _board_defs(extra=""):
    return defs(11, BOARD_W, SLAB_H, GLOW + extra)


def _board_base(height):
    """Slab, centre groove, P1/P2 labels and all carved hollows (empty)."""
    lx, rx = _cell(13)[0] + 40, _cell(6)[0] + 40
    g0, g1 = _cell(12)[0] - 4, _cell(7)[0] + 84
    gy = (ROW_TOP + 90 + ROW_BOT) / 2
    label = (lambda x, y, t: f'<text x="{x}" y="{y}" font-family="{FONT}" '
             f'font-size="15" font-weight="800" letter-spacing="1.5" '
             f'fill="#e6d3b5" fill-opacity=".4" text-anchor="middle">{t}'
             f'</text><text x="{x}" y="{y - 1}" font-family="{FONT}" '
             f'font-size="15" font-weight="800" letter-spacing="1.5" '
             f'fill="#24180e" fill-opacity=".92" text-anchor="middle">{t}'
             f'</text>')
    return (slab(BOARD_W, height, 14)
            + f'<path d="M{g0},{gy} L{g1},{gy}" stroke="#2e2117" '
              f'stroke-opacity=".7" stroke-width="1.6"/>'
            + f'<path d="M{g0},{gy + 1.6} L{g1},{gy + 1.6}" stroke="#e6d3b5" '
              f'stroke-opacity=".25" stroke-width="1"/>'
            + label(lx, 22, "P2") + label(rx, SLAB_H - 9, "P1"))


def _at(i, body):
    x, y = _cell(i)
    return f'<g transform="translate({x} {y})">{body}</g>'


def _caption(text, height):
    if not text:
        return ""
    y0 = SLAB_H - 2
    w = BOARD_W - 2 * MARGIN
    size = 15
    est = sum(.62 if ord(c) < 128 else 1.1 for c in str(text)) * size
    fit = (f' textLength="{w - 28}" lengthAdjust="spacingAndGlyphs"'
           if est > w - 28 else "")
    return (f'<rect x="{MARGIN}" y="{y0}" width="{w}" height="{height - y0 - 8}" '
            f'rx="7" fill="#20160e" fill-opacity=".62" stroke="#2e2117" '
            f'stroke-width="1"/>'
            f'<path d="M{MARGIN + 6},{height - 8.5} L{BOARD_W - MARGIN - 6},'
            f'{height - 8.5}" stroke="#e6d3b5" stroke-opacity=".3"/>'
            f'<text x="{BOARD_W / 2}" y="{(y0 + height - 8) / 2 + 5.2:.1f}" '
            f'font-family="{FONT}" font-size="{size}" font-weight="600" '
            f'fill="#f3eadb" text-anchor="middle"{fit}>{_esc(text)}</text>')


FOCUS, FOCUS_EDGE = "#fffaf0", "#1a120b"


FOCUS_R = 35


def _focus_ring(i):
    """Bold pulsing ring just outside the carving: 'this is your move'."""
    cx, cy = _centre(i)
    R = FOCUS_R
    return (f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" '
            f'stroke="{FOCUS_EDGE}" stroke-opacity=".8" stroke-width="8"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" '
            f'stroke="{FOCUS}" stroke-width="4"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{FOCUS}" '
            f'stroke-width="3"><animate attributeName="r" values="{R};{R + 7}" '
            f'dur="1.4s" repeatCount="indefinite"/><animate '
            f'attributeName="stroke-opacity" values=".9;0" dur="1.4s" '
            f'repeatCount="indefinite"/></circle>')


def _focus_arrow(i):
    """An arrow from the outer band pointing at pit i."""
    cx, cy = _centre(i)
    if 7 <= i <= 12:    # top row: from the top band, pointing down
        tip, base, d = cy - FOCUS_R - 4, 1.5, 1
    else:               # bottom row: from below the count, pointing up
        tip, base, d = SLAB_H - 28, SLAB_H - 2, -1
    h = 11
    arrow = (f'M{cx},{tip} L{cx + 12},{tip - d * h} L{cx + 5},{tip - d * h} '
             f'L{cx + 5},{base} L{cx - 5},{base} L{cx - 5},{tip - d * h} '
             f'L{cx - 12},{tip - d * h} Z')
    bob = (f'<animateTransform attributeName="transform" type="translate" '
           f'values="0 0;0 {-d * 3};0 0" dur="1.4s" repeatCount="indefinite"/>')
    return (f'<g><path d="{arrow}" fill="{FOCUS}" stroke="{FOCUS_EDGE}" '
            f'stroke-width="2.2" stroke-linejoin="round"/>{bob}</g>')


def board_svg(pits, playable=(), marks=None, chips=None, circle=None,
              caption=None):
    """The whole board as one carved slab (712 px wide).

    pits: 14 counts. playable: indices with the amber glow. marks: {i:
    "from"|"land"}. chips: {i: "+1 ↻"}. circle: index to emphasise as the
    chosen move. caption: text in a band under the board."""
    pits = [int(v) for v in pits]
    playable = set(playable or ())
    marks = dict(marks or {})
    chips = dict(chips or {})
    height = SLAB_H + (CAPTION_H if caption else 0)
    order = list(range(12, 6, -1)) + list(range(6))
    body = [_at(i, _store_static(marks.get(i))) for i in (13, 6)]
    body += [_at(i, _pit_static(i in playable, marks.get(i))) for i in order]
    if circle is not None:
        body.append(_focus_ring(int(circle)))
    body += [_at(i, _store_stones(pits[i])) for i in (13, 6)]
    body += [_at(i, _pit_stones(pits[i], i in playable,
                                _pit_seed(i, pits[i]))) for i in order]
    for i, text in sorted(chips.items()):
        if text and i not in (6, 13):
            body.append(_at(i, chip_svg(text, 40, 1.5)))
    if circle is not None:
        body.append(_focus_arrow(int(circle)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{BOARD_W}" '
            f'height="{height}" viewBox="0 0 {BOARD_W} {height}">'
            + _board_defs() + _board_base(height) + "".join(body)
            + _caption(caption, height) + "</svg>")


# ---------------------------------------------------------------- replay ---

DROP, HOLD = .35, 2.5


def _fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") or "0"


class _Timeline:
    """Collects timed changes, then emits SMIL animations over one loop."""

    def __init__(self):
        self.total = 0.0

    def discrete_vis(self, windows):
        """visibility animation, visible inside the [start, end) windows."""
        pts = [(0.0, "hidden")]
        for a, b in sorted(windows):
            pts += [(a, "visible"), (b, "hidden")]
        return self._discrete("visibility", pts)

    def _discrete(self, attr, pts):
        merged = []
        for t, v in sorted(pts, key=lambda p: p[0]):
            t = max(0.0, min(t, self.total)) / self.total
            if merged and abs(merged[-1][0] - t) < 1e-6:
                merged[-1] = (merged[-1][0], v)
            else:
                merged.append((t, v))
        return (f'<animate attributeName="{attr}" calcMode="discrete" '
                f'values="{";".join(v for _, v in merged)}" '
                f'keyTimes="{";".join(_fmt(t) for t, _ in merged)}" '
                f'dur="{_fmt(self.total)}s" repeatCount="indefinite"/>')

    def linear(self, attr, pts, transform=False):
        """pts: (time, value-string) with linear interpolation between."""
        merged = []
        for t, v in sorted(pts, key=lambda p: p[0]):
            t = max(0.0, min(t, self.total)) / self.total
            if merged and t - merged[-1][0] < 1e-5:
                t = merged[-1][0] + 1e-5
            merged.append((min(t, 1.0), v))
        if merged[0][0] > 0:
            merged.insert(0, (0.0, merged[0][1]))
        if merged[-1][0] < 1:
            merged.append((1.0, merged[-1][1]))
        tag = "animateTransform" if transform else "animate"
        extra = ' type="translate"' if transform else ""
        return (f'<{tag} attributeName="{attr}"{extra} '
                f'values="{";".join(v for _, v in merged)}" '
                f'keyTimes="{";".join(_fmt(t) for t, _ in merged)}" '
                f'dur="{_fmt(self.total)}s" repeatCount="indefinite"/>')


def _flat_stones(k, seed, r=6.2):
    """A small cluster of simplified pebbles (for things in motion)."""
    rnd = random.Random(seed)
    spots = [(0, 0), (-8, 3), (7, 4), (-2, -6), (5, -5)][:max(1, min(k, 5))]
    return "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="{r * 1.12:.1f}" ry="{r * .86:.1f}" '
        f'fill="url(#p{rnd.randrange(len(PEBBLES))})" stroke="#24180e" '
        f'stroke-opacity=".5" stroke-width=".8"/>' for x, y in spots)


def replay_svg(before, steps, after, caption=None):
    """Animated replay of one move (SMIL, loops). The un-animated frame is
    the AFTER position. steps: ("pick", i, n), ("drop", i),
    ("capture", src, store, n), ("sweep", indices, store, n)."""
    before = [int(v) for v in before]
    after = [int(v) for v in after]
    counts = list(before)
    hist = {i: [(0.0, before[i])] for i in range(14)}
    hand_pos, hand_op, hand_n = [], [(0.0, "0")], []
    flights = []          # (t0, t1, from_xy, to_xy, n, seed)
    marks_t = {"from": None, "land": None}
    t = .9                # show the starting position first
    pos, holding, visible = None, 0, False

    def hover(i):
        x, y = _centre(i)
        return x, y - 6

    def set_count(i, v, when):
        counts[i] = max(0, v)
        hist[i].append((when, counts[i]))

    def hide_hand(when):
        nonlocal visible
        if visible:
            hand_op.extend([(when, "1"), (when + .2, "0")])
            visible = False
            return .25
        return 0

    for ev in steps:
        kind = ev[0]
        if kind == "pick":
            i, n = int(ev[1]), int(ev[2])
            if marks_t["from"] is None:
                marks_t["from"] = i
            x, y = hover(i)
            if not visible:
                hand_op.extend([(t, "0"), (t + .2, "1")])
                hand_pos.append((t, f"{x:.1f} {y + 8:.1f}"))
                visible = True
            elif pos != (x, y):
                hand_pos.append((t, f"{pos[0]:.1f} {pos[1]:.1f}"))
            hand_pos.append((t + .3, f"{x:.1f} {y:.1f}"))
            set_count(i, counts[i] - n, t + .15)
            holding = n
            hand_n.append((t + .15, holding))
            pos = (x, y)
            t += .5
        elif kind == "drop":
            i = int(ev[1])
            x, y = hover(i)
            if pos is None:
                pos = (x, y)
            arrive = t + .24
            hand_pos.append((t, f"{pos[0]:.1f} {pos[1]:.1f}"))
            if pos != (x, y):
                mx, my = (pos[0] + x) / 2, min(pos[1], y) - 16
                hand_pos.append((t + .12, f"{mx:.1f} {my:.1f}"))
            hand_pos.append((arrive, f"{x:.1f} {y:.1f}"))
            pos = (x, y)
            set_count(i, counts[i] + 1, arrive)
            holding = max(0, holding - 1)
            hand_n.append((arrive, holding))
            marks_t["land"] = (i, arrive)
            t += DROP
        elif kind in ("capture", "sweep"):
            t += hide_hand(t)
            store_i, n = int(ev[2]), int(ev[3])
            srcs = [int(ev[1])] if kind == "capture" else \
                [int(j) for j in ev[1] if counts[int(j)] > 0]
            dur = .8
            stagger = .12
            for k, src in enumerate(srcs):
                got = n if kind == "capture" else counts[src]
                t0 = t + .05 + k * stagger
                set_count(src, counts[src] - got, t0)
                flights.append((t0, t0 + dur, _centre(src),
                                _centre(store_i), got, src * 31 + store_i))
            end = t + .05 + (len(srcs) - 1) * stagger + dur
            set_count(store_i, counts[store_i] + n, end)
            t = end + .25
    t += hide_hand(t + .1) + .1
    for i in range(14):
        if counts[i] != after[i]:
            set_count(i, after[i], t)
    T = _Timeline()
    T.total = t + HOLD

    # --- stones: one shared arrangement per (kind, count), placed by <use>
    used = {}
    layers = []
    for i in range(14):
        segs = []
        for k, (ts, v) in enumerate(hist[i]):
            te = hist[i][k + 1][0] if k + 1 < len(hist[i]) else T.total
            if te > ts:
                segs.append((ts, te, v))
        by_value = {}
        for ts, te, v in segs:
            by_value.setdefault(v, []).append((ts, te))
        x, y = _cell(i)
        for v, wins in sorted(by_value.items()):
            if i in (6, 13):
                key = ("s", v, 0)
            else:
                key = ("p", v, i % 3)
            used[key] = True
            ref = f"{key[0]}{v}_{key[2]}"
            final = v == after[i]
            layers.append(
                f'<use href="#{ref}" x="{x}" y="{y}" '
                f'visibility="{"visible" if final else "hidden"}">'
                f'{T.discrete_vis(wins)}</use>')
    stone_defs = []
    for kind, v, var in sorted(used):
        if kind == "s":
            body = _store_stones(v)
        else:
            body = _pit_stones(v, False, _pit_seed(var, v))
        stone_defs.append(f'<g id="{kind}{v}_{var}">{body}</g>')

    # --- static board with last-move marks
    marks = {}
    if marks_t["from"] is not None:
        marks[marks_t["from"]] = "from"
    statics = [_at(13, _store_static(None)), _at(6, _store_static(None))]
    for i in list(range(12, 6, -1)) + list(range(6)):
        statics.append(_at(i, _pit_static(False, marks.get(i))))
    land = ""
    if marks_t["land"]:
        li, lt = marks_t["land"]
        lx, ly = _cell(li)
        if li in (6, 13):
            tx, ty, tw, th, rx = STORE_TROUGH
            ring = (f'<rect x="{tx + 2.2}" y="{ty + 2.2}" width="{tw - 4.4}" '
                    f'height="{th - 4.4}" rx="{rx - 1.1}" fill="none" '
                    f'stroke="{MARK}" stroke-width="2.4"/>'
                    f'<circle cx="40" cy="{ty + 2.2}" r="4.2" fill="{MARK}" '
                    f'stroke="{MARK_EDGE}" stroke-width="1.2"/>')
        else:
            ring = (f'<circle cx="40" cy="37" r="{29 - 2.2}" fill="none" '
                    f'stroke="{MARK}" stroke-width="2.4"/>'
                    f'<circle cx="40" cy="{37 - 29 + 2.2}" r="4.2" '
                    f'fill="{MARK}" stroke="{MARK_EDGE}" stroke-width="1.2"/>')
        land = (f'<g transform="translate({lx} {ly})" visibility="visible">'
                f'{ring}{T.discrete_vis([(lt, T.total)])}</g>')

    # --- flying captures
    fly = []
    for t0, t1, (x0, y0), (x1, y1), n, seed in flights:
        mx, my = (x0 + x1) / 2, max(36, min(y0, y1) - 40)
        fly.append(
            f'<g>'
            + T.linear("transform", [(t0, f"{x0:.1f} {y0:.1f}"),
                                     ((t0 + t1) / 2, f"{mx:.1f} {my:.1f}"),
                                     (t1, f"{x1:.1f} {y1:.1f}")], True)
            + f'<g opacity="0">{T._discrete("opacity", [(0, "0"), (t0, "1"), (t1, "0")])}'
            + _flat_stones(n, seed)
            + f'<rect x="-15" y="-31" width="30" height="18" rx="9" '
              f'fill="{GOLD}" stroke="#2e1b05" stroke-width="1.2"/>'
              f'<text x="0" y="-17.4" font-family="{FONT}" font-size="13" '
              f'font-weight="800" fill="#2e1b05" text-anchor="middle">+{n}'
              f'</text></g></g>')

    # --- the hand: a few stones plus a "how many left" bubble
    hand = ""
    if hand_pos:
        counts_svg = []
        for k, (ts, v) in enumerate(hand_n):
            te = hand_n[k + 1][0] if k + 1 < len(hand_n) else T.total
            if v <= 0 or te <= ts:
                continue
            counts_svg.append(
                f'<g visibility="hidden">{T.discrete_vis([(ts, te)])}'
                f'<circle cx="15" cy="-14" r="10.5" fill="#2f241b" '
                f'stroke="#f3eadb" stroke-width="1.4"/>'
                f'<text x="15" y="-9.4" font-family="{FONT}" font-size="13" '
                f'font-weight="800" fill="#f3eadb" text-anchor="middle">{v}'
                f'</text></g>')
        hand = (f'<g opacity="0">{T.linear("opacity", hand_op)}<g>'
                + T.linear("transform", hand_pos, True)
                + '<ellipse cx="2" cy="20" rx="17" ry="5" fill="#1c130b" '
                  'fill-opacity=".35"/>'
                + _flat_stones(3, 7, 7.4) + "".join(counts_svg) + "</g></g>")

    height = SLAB_H + (CAPTION_H if caption else 0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{BOARD_W}" '
            f'height="{height}" viewBox="0 0 {BOARD_W} {height}">'
            + _board_defs("".join(stone_defs)) + _board_base(height)
            + "".join(statics) + "".join(layers) + land + "".join(fly)
            + hand + _caption(caption, height) + "</svg>")


def main():
    os.makedirs(OUT, exist_ok=True)
    for n in range(TOTAL + 1):
        files = {f"store-{n}.svg": store_svg(n),
                 f"store-{n}-land.svg": store_svg(n, True)}
        for mark in (None, "from", "land"):
            suffix = f"-{mark}" if mark else ""
            files[f"pit-{n}{suffix}.svg"] = pit_svg(n, False, mark)
            if n:
                files[f"pit-{n}{suffix}-on.svg"] = pit_svg(n, True, mark)
        for name, svg in files.items():
            with open(os.path.join(OUT, name), "w") as f:
                f.write(svg + "\n")


if __name__ == "__main__":
    main()
