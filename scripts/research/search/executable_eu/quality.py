# ruff: noqa: E501, B007, B023, UP031
"""Data checks of the fetched European listings (large one-day moves, unchanged closes, gaps)."""
import exlib as lib

for t, _, _ in lib.PAIRS + [("XEON.DE", None, "EUR")]:
    p = lib.eu(t)
    r = p.pct_change().dropna()
    big = r[r.abs() > 0.08]
    gap = p.index.to_series().diff().dt.days.max()
    print(f"{t:8s} n={len(p)} flat={float((r == 0).mean()):.3f} maxgap={gap:.0f}d last={p.iloc[-1]:.2f} big={[(str(d.date()), round(float(v), 3)) for d, v in big.items()][:12]}")
