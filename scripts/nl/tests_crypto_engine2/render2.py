"""Contact sheets as PNG from the JSON files of ``sheets.to_files``. Needs Pillow alone, which the
project's environment does not hold.

    <python with Pillow> render2.py <folder> [first letters of the file names]
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDE, TALL, HEAD = 1920, 1200, 24
UP, DOWN, INK, LINE, TOUCH, MOVE = "#1b8a5a", "#c8382f", "#222222", "#2458d8", "#e07b00", "#8a8a8a"


def font(size):
    try:
        return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def draw(d, q, x0, y0, w, h):
    n = len(q["c"])
    lo, hi = min(q["l"]), max(q["h"])
    lo, hi = lo - 0.04 * (hi - lo), hi + 0.04 * (hi - lo)
    left, top, price, vol = x0 + 24, y0 + 22, h * 0.76 - 22, h * 0.15
    step, base = (w - 34) / n, y0 + h - 8

    def x(k):
        return left + (k + 0.5) * step

    def y(v):
        return top + (hi - min(max(v, lo - 0.1 * (hi - lo)), hi + 0.06 * (hi - lo))) / (
            hi - lo) * price
    body = max(1.0, step * 0.68)
    for k in range(n):
        o, hh, ll, c = (q[z][k] for z in "ohlc")
        colour = UP if c >= o else DOWN
        d.line([x(k), y(hh), x(k), y(ll)], fill=colour)
        a, b = y(max(o, c)), y(min(o, c))
        d.rectangle([x(k) - body / 2, a, x(k) + body / 2, max(b, a + 1)], fill=colour)
        d.rectangle([x(k) - body / 2, base - q["v"][k] * vol, x(k) + body / 2, base],
                    fill="#b9c0cc")
    for s in q["lines"]:
        if "curve" in s:
            d.line([v for k, p in s["curve"] for v in (x(k), y(p))], fill=LINE, width=2)
        elif s["what"] == "move":
            d.line([x(s["a"]), y(s["pa"]), x(s["b"]), y(s["pb"])], fill=MOVE)
        else:
            d.line([x(s["a"]), y(s["pa"]), x(s["b"]), y(s["pb"])], fill=LINE, width=2)
    names = [p[0] for p in q["points"]]
    if names and "touch" not in names and "floor" not in names and "foot" not in names:
        d.line([v for _, k, p in q["points"] for v in (x(k), y(p))], fill=LINE, width=1)
    for _, k, p in q["points"]:
        d.ellipse([x(k) - 4, y(p) - 4, x(k) + 4, y(p) + 4], outline=TOUCH, width=2)
    d.line([x0 + 12, y(lo) - 4, x0 + 12, y(lo) - 4 - price / (hi - lo)], fill=INK, width=3)
    d.rectangle([x0 + 2, y0 + 2, x0 + w - 3, y0 + h - 3], outline="#cfcfcf")
    d.text((x0 + 8, y0 + 3), q["label"], fill=INK, font=font(15))


if __name__ == "__main__":
    for f in sorted(Path(sys.argv[1]).glob(f"{sys.argv[2] if len(sys.argv) > 2 else ''}*.json")):
        s = json.loads(f.read_text())
        img = Image.new("RGB", (WIDE, TALL), "white")
        d = ImageDraw.Draw(img)
        d.text((8, 3), f"{f.stem}   {s['title']}   (black bar: one usual bar range)", fill=INK,
               font=font(16))
        for k, cell in enumerate(s["cells"]):
            draw(d, cell, k % 4 * WIDE / 4, HEAD + k // 4 * (TALL - HEAD) / 3, WIDE / 4,
                 (TALL - HEAD) / 3)
        img.save(f.with_suffix(".png"), optimize=True)
        print(f.with_suffix(".png"))
