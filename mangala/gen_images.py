#!/usr/bin/env python3
"""Generate the pit and store SVGs used by the README board.

Run once (or after changing the look):  python3 mangala/gen_images.py
Every image carries its own wooden background, so it reads the same on
GitHub's light and dark themes.
"""
import math
import os
import random

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
TOTAL = 48
COLORS = ["#e63946", "#f4a261", "#2a9d8f", "#457b9d", "#e9c46a",
          "#8ecae6", "#c77dff", "#90be6d", "#ff8fab", "#f8f9fa"]

WOOD = """<defs>
<linearGradient id="w" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#a0612b"/><stop offset="1" stop-color="#7a4419"/>
</linearGradient>
<radialGradient id="h" cx=".5" cy=".4" r=".6">
<stop offset="0" stop-color="#3b2110"/><stop offset="1" stop-color="#5a3315"/>
</radialGradient>
<radialGradient id="g" cx=".35" cy=".3" r=".7">
<stop offset="0" stop-color="#fff" stop-opacity=".75"/>
<stop offset=".45" stop-color="#fff" stop-opacity="0"/>
</radialGradient>
</defs>"""


def stones(n, cx, cy, rx, ry, seed):
    """Sunflower-pack n stones into an ellipse; returns SVG circles."""
    if n == 0:
        return ""
    rnd = random.Random(seed)
    r = max(2.6, min(6.0, 0.9 * min(rx, ry) / math.sqrt(n)))
    out = []
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        d = math.sqrt((i + 0.5) / n) if n > 1 else 0
        a = i * golden + rnd.uniform(-0.2, 0.2)
        x = cx + (rx - r) * d * math.cos(a)
        y = cy + (ry - r) * d * math.sin(a)
        c = COLORS[rnd.randrange(len(COLORS))]
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" '
                   f'stroke="#000" stroke-opacity=".35" stroke-width=".6"/>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="url(#g)"/>')
    return "".join(out)


def badge(x, y, n):
    return (f'<rect x="{x - 11}" y="{y - 8}" width="22" height="15" rx="7" '
            f'fill="#1b1b1b" fill-opacity=".8"/>'
            f'<text x="{x}" y="{y + 3.5}" font-family="Verdana,sans-serif" '
            f'font-size="10" font-weight="bold" fill="#fff" '
            f'text-anchor="middle">{n}</text>')


def pit(n, on):
    ring = ""
    if on:
        ring = ('<ellipse cx="32" cy="30" rx="28" ry="25" fill="none" '
                'stroke="#ffd166" stroke-width="3"/>'
                '<ellipse cx="32" cy="30" rx="30.5" ry="27.5" fill="none" '
                'stroke="#ffd166" stroke-opacity=".35" stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="72" '
            f'viewBox="0 0 64 72">{WOOD}'
            f'<rect width="64" height="72" fill="url(#w)"/>'
            f'<ellipse cx="32" cy="30" rx="25" ry="22" fill="url(#h)"/>'
            f'{stones(n, 32, 30, 23, 20, n)}{ring}{badge(32, 62, n)}</svg>')


def store(n):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="152" '
            f'viewBox="0 0 64 152">{WOOD}'
            f'<rect width="64" height="152" fill="url(#w)"/>'
            f'<rect x="7" y="8" width="50" height="118" rx="24" fill="url(#h)"/>'
            f'{stones(n, 32, 67, 23, 57, 100 + n)}{badge(32, 141, n)}</svg>')


def main():
    os.makedirs(OUT, exist_ok=True)
    for n in range(TOTAL + 1):
        files = {f"pit-{n}.svg": pit(n, False), f"store-{n}.svg": store(n)}
        if n:
            files[f"pit-{n}-on.svg"] = pit(n, True)
        for name, svg in files.items():
            with open(os.path.join(OUT, name), "w") as f:
                f.write(svg + "\n")


if __name__ == "__main__":
    main()
