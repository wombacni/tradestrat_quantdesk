# ruff: noqa: E501
"""events_flow-r12, workshop: attacks on "the circle rose and this coin has not yet". Learning quarters only.

    r12_w5.py <scratch>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402
import r12_book as b  # noqa: E402
import r12_door as door  # noqa: E402
import r12_lab as lab  # noqa: E402
import r12_maps as maps  # noqa: E402
import r12_theme as theme  # noqa: E402
from r12_w2 import rises  # noqa: E402
from r12_w4 import gap  # noqa: E402


def by_coin(x, s, hold):
    """What each coin brought before cost, per cent of the account over all learning quarters."""
    when = pd.DatetimeIndex(sorted(s))
    w = pd.DataFrame({t: b.fifths(s[t]) for t in when}).T.reindex(columns=x.columns).fillna(0.0) / 2
    full = pd.date_range(when.min(), x.index.max(), freq="6h")
    out = 0
    for q in door.LEARN:
        g = full[(full - lab.HOUR).to_period("Q") == q]
        g = g[g + lab.HOUR <= x.index[(x.index - pd.Timedelta(seconds=1)).to_period("Q") == q].max()]
        v = w.reindex(g).fillna(0.0).rolling(hold * 4, min_periods=1).sum() / (hold * 4)
        v.iloc[-1] = 0
        p = x.reindex(g + lab.HOUR).ffill()
        out = out + (v.to_numpy() * (p.shift(-1) / p - 1).fillna(0.0)).sum()
    got = (100 * out).sort_values(ascending=False)
    return got[got != 0]


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x = door.hours()
    rows = []
    for name, make, kw in (("owners", gap(turn=rises), {}), ("owners, map half a year older", gap(turn=rises), {"older": 182}), ("theme", gap("theme", rises), {}), ("like movement", gap("price", rises), {}), ("like movement, all coins", gap("price", rises), {"only_mapped": False}), ("theme, all coins", gap("theme", rises), {"only_mapped": False})):
        rows.append(b.book(x, b.scores(x, make, **kw), 3).show(f"rises of {name}, less own, held 3"))
    b.table(rows)
    s = b.scores(x, gap(turn=rises))
    c = by_coin(x, s, 3)
    print(f"\nby coin, before cost, sum {c.sum():.1f}% over the learning quarters; coins {len(c)}, above zero {(c > 0).mean():.0%}")
    print("best:", c.head(8).round(1).to_dict(), "\nworst:", c.tail(6).round(1).to_dict(), f"\nwithout the best three {c.iloc[3:].sum():.1f}, the best ten {c.iloc[10:].sum():.1f}")
    th = theme.themes(list(c.index))
    print("by theme (a coin may stand in several):", {k: round(float(c[th[k] > 0].sum()), 1) for k in th if (th[k] > 0).sum() >= 4})
