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


def pit(n, on, mark=None):
    cx, cy, R = 40, 37, 29
    seed = n * 7 + (3 if on else 0) + {"from": 1, "land": 2}.get(mark, 0)

    def circ(r):
        return lambda attrs: f'<circle cx="{cx}" cy="{cy}" r="{r}" {attrs}/>'

    if STYLE == "tile":
        base = slab(80, 90, 6)
    else:   # a carved wooden cup on a transparent background
        base = (f'<circle cx="{cx}" cy="{cy}" r="{R + 6}" fill="url(#oak)"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{R + 6}" fill="#000" '
                f'filter="url(#grain)"/>'
                f'<circle cx="{cx}" cy="{cy}" r="{R + 5.4}" fill="none" '
                f'stroke="#3f3023" stroke-width="1.4"/>')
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
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="72" '
        f'viewBox="0 0 80 90">{defs(seed, 80, 90, GLOW if on else "")}'
        f'{base}{lip}{ring}{hollow(circ(R))}'
        f'{mark_ring(circ(R - 2.2), cx, cy - R + 2.2, mark)}'
        f'{bowl_pebbles(n, cx, cy + 1.5, R - 1, n)}'
        f'{badge(cx, 79, n, on)}</svg>')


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


def store(n, mark=None):
    seed = 500 + n * 3 + (1 if mark else 0)
    tx, ty, tw, th, rx = 12, 44, 56, 130, 8

    def rect(d):
        return lambda attrs: (f'<rect x="{tx + d}" y="{ty + d}" '
                              f'width="{tw - 2 * d}" height="{th - 2 * d}" '
                              f'rx="{rx - d / 2}" {attrs}/>')

    base = slab(80, 200, 6) if STYLE == "tile" else (
        f'<rect x="4" y="4" width="72" height="192" rx="10" fill="url(#oak)"/>'
        f'<rect x="4" y="4" width="72" height="192" rx="10" fill="#000" '
        f'filter="url(#grain)"/>'
        f'<rect x="4.7" y="4.7" width="70.6" height="190.6" rx="10" '
        f'fill="none" stroke="#3f3023" stroke-width="1.4"/>')
    lip = (f'<path d="M{tx + 4},{ty + th + 1.5} L{tx + tw - 4},{ty + th + 1.5}" '
           f'stroke="#e6d3b5" stroke-opacity=".45" stroke-width="1.4"/>')
    mark_svg = ""
    if mark:
        mark_svg = (rect(2.2)(f'fill="none" stroke="{MARK}" stroke-width="2.4"')
                    + f'<circle cx="40" cy="{ty + 2.2}" r="4.2" fill="{MARK}" '
                      f'stroke="{MARK_EDGE}" stroke-width="1.2"/>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="160" '
        f'viewBox="0 0 80 200">{defs(seed, 80, 200)}'
        + base + leaf_panel(16, 10, 48, 28) + lip + hollow(rect(0))
        + mark_svg
        + trough_pebbles(n, 40, ty + th / 2 + 1, tw / 2 - 2, th / 2 - 3,
                         100 + n)
        + badge(40, 187, n, False) + "</svg>")


def main():
    os.makedirs(OUT, exist_ok=True)
    for n in range(TOTAL + 1):
        files = {f"store-{n}.svg": store(n),
                 f"store-{n}-land.svg": store(n, "land")}
        for mark in (None, "from", "land"):
            suffix = f"-{mark}" if mark else ""
            files[f"pit-{n}{suffix}.svg"] = pit(n, False, mark)
            if n:
                files[f"pit-{n}{suffix}-on.svg"] = pit(n, True, mark)
        for name, svg in files.items():
            with open(os.path.join(OUT, name), "w") as f:
                f.write(svg + "\n")


if __name__ == "__main__":
    main()
