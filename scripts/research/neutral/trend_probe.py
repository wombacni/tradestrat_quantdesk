# ruff: noqa: E501, F403, F405
"""Attempts to break the coin trend book, March 2021 to December 2026, decision at 00:00. Data already read; nothing is chosen."""
import sys

from crypto_books import *
from crypto_signals import CFG, U

P = load(sys.argv[1], "2026-12-23")
part = sys.argv[2]
A, Z = "2021-03-01", "2026-12-21"
R = returns(P)


def go(name, P=P, R=R, w=None, **kw):
    w = raw_weights(P)[0]["trend"] if w is None else w
    b = book(scaled(w, P, R), P, R, **kw)
    s = [sr(b.net.loc[x:y]) for x, y in ((A, "2024-12-30"), ("2025-01-01", Z), (A, Z))]
    e = (1 + b.net.loc[A:Z]).cumprod()
    print(f"{name:32s} 2021-24 {s[0]:5.2f}  2025-26 {s[1]:5.2f}  all {s[2]:5.2f} t {nwt(b.net.loc[A:Z]):5.2f} dd {(e / e.cummax() - 1).min():5.0%}", flush=True)
    return b


if part == "a":
    base = go("as frozen, 00:00")
    go("10 bp a side", fee=10)
    go("25 bp a side", fee=25)
    go("filled 24 hours later", dict(P, funding_held=P["funding_held"].shift(-1)), R.shift(-1))
    go("returns capped at 15% a day", R=R.clip(-.15, .15))
    w = raw_weights(P)[0]["trend"]
    go("long side only", w=w.clip(lower=0))
    go("short side only", w=w.clip(upper=0))
    x = (scaled(w, P, R) * R.fillna(0)).loc[A:Z].sum().sort_values()
    print("coins that made money", round((x > 0).mean(), 2), "share of the best five", round(x.tail(5).sum() / x.sum(), 2), x.tail(3).index.tolist())
if part == "b":
    for n in (10, 20, 30, 100):
        U["top"] = n
        go(f"largest {n} coins")
    U["top"] = 60
    keep = CFG["trend"]["days"][:]
    for d in ([7], [14], [28], [56], [112], [5, 10, 20, 40, 80], [14, 28, 56, 112, 224]):
        CFG["trend"]["days"][:] = d
        go(f"horizons {d}")
    CFG["trend"]["days"][:] = keep
