"""The detector's busiest function with plain numbers in the place of array elements.

``detect2.py`` stays as the owner's charts were drawn with it. This copy does the same arithmetic
in the same order, so the results are the same to the last digit (tested in
``tests/test_crypto_engine2_stage2.py`` on made-up series, shape by shape); a market is read
faster by about half. ``switch_on`` puts it into the module, for this process alone.
"""

from __future__ import annotations

from . import detect2 as d2

SLOW = {"band": d2.band}


class Plain:
    """High, low and close of a series as lists; ``top`` and ``low``: highest and lowest close of a
    bar and its two neighbours."""

    def __init__(self, s: d2.Series):
        self.h, self.lo, self.c = s.high.tolist(), s.low.tolist(), s.close.tolist()
        c = self.c
        self.top = [max(c[max(k - 1, 0): k + 2]) for k in range(len(c))]
        self.low = [min(c[max(k - 1, 0): k + 2]) for k in range(len(c))]


class View(d2.View):
    """``detect2.View`` with the lists of its series. Only bars up to t - 1 are read from them."""

    def __init__(self, s: d2.Series, t: int, plain: Plain):
        super().__init__(s, t)
        self.plain = plain


def _touch(q: Plain, t: int, z: list, u0, us, l0, sl, touch, least, far) -> tuple[list, list]:
    """The swings that reach a line; ``detect2._reach`` without what only the checklist needs."""
    up, low, gap, slope = [], [], u0 - l0, us - sl
    for k, s in z:
        if s > 0:
            if k > t - 3:
                continue
            x = q.h[k]
            m = max(touch * (gap + slope * k), least)
            if abs(x - u0 - us * k) <= m and x - q.top[k] <= far * m:
                up.append(k)
        else:
            x = q.lo[k]
            m = max(touch * (gap + slope * k), least)
            if abs(x - l0 - sl * k) <= m:
                # beside the last bar before t lies t itself, which may say nothing here
                near = q.low[k] if k + 1 < t else min(q.c[max(k - 1, 0): t])
                if near - x <= far * m:
                    low.append(k)
    return up, low


def _line(x: list, v: list) -> tuple[float, float]:
    y, n = [v[k] for k in x], len(x)
    mx, my = sum(x) / n, sum(y) / n
    s = sum([(a - mx) * (b - my) for a, b in zip(x, y, strict=True)]) / sum(
        [(a - mx) ** 2 for a in x])
    return round(my - s * mx, 9), round(s, 12)


def _turns(h: list, lo: list, a: int, b: int, size: float) -> list[tuple[int, int]]:
    """``detect2.turns_in`` on lists."""
    if b < a or not size > 0:
        return []
    top = bottom = a
    ht, lb, side, out = h[a], lo[a], 0, []
    for k in range(a, b + 1):
        x, y = h[k], lo[k]
        if side >= 0 and x >= ht:
            top, ht = k, x
        if side <= 0 and y <= lb:
            bottom, lb = k, y
        if side >= 0 and k > top and ht - y >= size:
            out.append((top, 1))
            side, bottom, lb = -1, k, y
        elif side <= 0 and k > bottom and x - lb >= size:
            out.append((bottom, -1))
            side, top, ht = 1, k, x
    if side:
        out.append((top, 1) if side > 0 else (bottom, -1))
    return out


def band(c, hs, ls):
    q = getattr(c, "plain", None)
    if q is None or not c.early:
        return SLOW["band"](c, hs, ls)
    r, t = d2.K["bands"], c.t
    a = min(hs[0], ls[0])
    n = t - a
    if not d2.K["shortest"] <= n <= d2.K["longest"]:
        return None
    if abs(hs[0] - ls[0]) > r["first"][0] / d2.K["near"] * n:
        return None
    u0, us = _line(hs, q.h)
    l0, sl = _line(ls, q.lo)
    w = (u0 - l0) + (us - sl) * (a + (n - 1) / 2)
    if not w > d2.K["near"] * r["size"]["channel_down"][0] * c.u * 0.8:
        return None
    z = _turns(q.h, q.lo, a, t - 1, r["zigzag"] * w)
    touch, least, far = r["touch"], r["touch_least"] * c.u, r["shadow"] / r["touch"]
    old = None
    for _ in range(2):
        up, low = _touch(q, t, z, u0, us, l0, sl, touch, least, far)
        if len(up) < 2 or len(low) < 2 or up[-1] - up[0] < 5 or low[-1] - low[0] < 5:
            return None
        if (up, low) == old:                                   # the same touches, the same lines
            break
        old = up, low
        u0, us = _line(up, q.h)
        l0, sl = _line(low, q.lo)
    # what the checklist would refuse at once, asked before it is read
    begin = (u0 + us * a) - (l0 + sl * a)
    if begin <= 0 or begin + (us - sl) * (n - 1) <= 0 or d2.band_name(
            us * (n - 1) / begin, sl * (n - 1) / begin) is None:
        return None
    return d2.between_lines(c, a, u0, us, l0, sl, z)


def switch_on() -> None:
    d2.band = band


def switch_off() -> None:
    d2.band = SLOW["band"]
