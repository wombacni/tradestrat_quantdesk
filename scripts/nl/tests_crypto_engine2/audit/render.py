"""Contact sheets as PNG from the JSON files of ``sample.sheets``. Needs Pillow alone, which the
project's environment does not hold; any other Python with it will do.

    <python> render.py <folder with the JSON files> [first letters of the file names]
"""

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDE, TALL = 1920, 1200
UP, DOWN, INK, GREY, LINE, ZONE = ("#1b8a5a", "#c8382f", "#222222", "#9a9a9a", "#2458d8",
                                   "#e08a00")


def font(size):
    for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def chart(d, cell, x0, y0, w, h):
    n = len(cell["c"])
    good = [k for k in range(n) if all(math.isfinite(cell[q][k]) for q in "ohlc")]
    lo, hi = min(cell["l"][k] for k in good), max(cell["h"][k] for k in good)
    pad = 0.04 * (hi - lo)
    lo, hi = lo - pad, hi + pad
    left, top, price, vol = x0 + 26, y0 + 20, h * 0.74 - 20, h * 0.16
    side = 60 if "profile" in cell else 0
    step = (w - 38 - side) / n
    base = y0 + h - 8

    def x(k):
        return left + (k + 0.5) * step

    def y(v):
        return top + (hi - v) / (hi - lo) * price
    if "zone" in cell:
        d.rectangle([left, y(cell["zone"][1]), x(n), y(cell["zone"][0])], fill="#fbe6bf")
    most = max(max(cell["v"]), 1e-9)
    body = max(1.0, step * 0.68)
    for k in good:
        o, hh, ll, c = (cell[q][k] for q in "ohlc")
        colour = UP if c >= o else DOWN
        d.line([x(k), y(hh), x(k), y(ll)], fill=colour)
        a, b = y(max(o, c)), y(min(o, c))
        d.rectangle([x(k) - body / 2, a, x(k) + body / 2, max(b, a + 1)], fill=colour)
        t = cell["v"][k] / most * vol
        d.rectangle([x(k) - body / 2, base - t, x(k) + body / 2, base], fill="#b9c0cc")
    for s in cell["lines"]:
        d.line([v for k, p in s for v in (x(k), y(p))], fill=LINE, width=2, joint="curve")
        if len(s) > 2:
            for k, p in s[:-1]:
                d.ellipse([x(k) - 3, y(p) - 3, x(k) + 3, y(p) + 3], fill=LINE)
    if "profile" in cell:                                    # buckets of half a usual range
        m, big = len(cell["profile"]), max(max(cell["profile"]), 1e-9)
        for k, v in enumerate(cell["profile"]):
            a, b = (cell["profile_at"] + (k + j - m // 2) * 0.5 for j in (0, 1))
            if b > lo and a < hi:
                up = y(min(b, hi))
                d.rectangle([x(n), up, x(n) + v / big * side, max(y(max(a, lo)) - 1, up)],
                            fill=ZONE)
    # one usual bar range, as a measure of noise
    d.line([x0 + 14, y(lo) - 4, x0 + 14, y(lo) - 4 - price / (hi - lo)], fill=INK, width=3)
    d.rectangle([x0 + 2, y0 + 2, x0 + w - 3, y0 + h - 3], outline="#cfcfcf")


def sheet(path: Path) -> None:
    s = json.loads(path.read_text())
    img = Image.new("RGB", (WIDE, TALL), "white")
    d = ImageDraw.Draw(img)
    d.text((10, 4), f"{path.stem}   ({s['title']}; black bar at the left of each chart: one usual "
           "bar range; last bar: the engine's signal)", fill=INK, font=font(17))
    w, h = WIDE / s["columns"], (TALL - 26) / s["rows"]
    for k, cell in enumerate(s["cells"]):
        x0, y0 = k % s["columns"] * w, 26 + k // s["columns"] * h
        chart(d, cell, x0, y0, w, h)
        d.text((x0 + 8, y0 + 4), cell["label"], fill=INK, font=font(16))
    img.save(path.with_suffix(".png"), optimize=True)


if __name__ == "__main__":
    start = sys.argv[2] if len(sys.argv) > 2 else ""
    for f in sorted(Path(sys.argv[1]).glob(f"{start}*.json")):
        sheet(f)
        print(f.with_suffix(".png"))
