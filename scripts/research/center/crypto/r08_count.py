"""crypto-r08: cases of "fuel" and "burnt" and what a look could show. The mean of the returns is
taken off and never printed. Definitions: rounds/crypto-r08.md, "Count without a return"."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).parent))
import r08_map as M  # noqa: E402
import r08_see as S  # noqa: E402

FEE = 13.2                                      # bp, in and out, hurried (round 6)


def top_tenth(x: np.ndarray) -> np.ndarray:
    """Limit for each hour: 90th percentile of all values of the 30 days before its day."""
    days, out = len(x) // 24, np.full(len(x), np.nan)
    for d in range(7, days):
        v = x[max(0, d - 30) * 24:d * 24]
        out[d * 24:d * 24 + 24] = np.nanpercentile(v, 90)
    return out[:, None]


def first_in_day(on: np.ndarray) -> np.ndarray:
    out, last = np.zeros_like(on), np.full(on.shape[1], -99)
    for h in range(len(on)):
        go = on[h] & (h - last >= 24)
        out[h, go], last[go] = True, h
    return out


def main() -> None:
    m = S.measures()
    s, u = m["s"], m["usual"]
    ahead = np.where(np.isfinite(u), 2 * u, np.nan)
    x = M.run("main", "2022-12-31", ahead=ahead)
    ok = m["eligible"] & m["clean"] & (x["unknown"] < S.SEE["most_unknown"])
    near = np.where(ok, x["ahead_down"], np.nan)
    fuel = ok & ((S.lag(s, 4) - s) >= 2 * u) & (near >= top_tenth(near))
    fell = ok & ((s - m["low"]) >= u)
    crossed = np.where(fell, x["down"], np.nan)
    burnt = fell & (crossed >= top_tenth(crossed)) & (m["gone"] >= 50 * crossed) & (crossed > 0)
    print("mean load crossed a coin and day, all eligible hours: "
          f"{2400 * np.nanmean(np.where(ok, x['down'], np.nan)):.0f}% of open interest")
    # fuel is known at the start of hour h, burnt at its end; both trade one hour after that
    for name, on, start in (("fuel", fuel, 1), ("burnt", burnt, 2)):
        on = first_in_day(on)
        h, c = np.nonzero(on)
        t = m["times"][h]
        days = t.normalize()
        per = pd.Series(1, index=days).groupby(level=0).sum()
        print(f"\n{name}: {len(h):,} cases, {len(set(c))} coins, {len(per)} days with one; in 2022 "
              f"{(t.year == 2022).sum():,}; a day with cases: middle {per.median():.0f}, largest "
              f"{per.max()}; tenth of the days with most hold "
              f"{per.nlargest(len(per) // 10).sum() / len(h):.0%}")
        for hold in (4, 24):
            r = np.full(s.shape, np.nan)
            r[:len(s) - start - hold] = s[start + hold:] - s[start:len(s) - hold]
            r = np.expm1(r)
            market = np.nanmean(np.where(m["eligible"], r, np.nan), axis=1)
            y = 1e4 * (r[h, c] - market[h])
            good = np.isfinite(y)
            y, d = y[good] - y[good].mean(), days[good]
            by = pd.Series(y).groupby(d).sum()
            err = np.sqrt((by ** 2).sum()) / len(y) * np.sqrt(4 / 3)
            alone = y.std() / np.sqrt(len(y)) * np.sqrt(4 / 3)
            print(f"  held {hold} h: scatter of a case {y.std():.0f} bp; error {err:.1f} bp by day "
                  f"({alone:.1f} if cases were separate: worth "
                  f"{len(y) * (alone / err) ** 2:,.0f} of them)")
            for years, f in ((1, 1.), (3, 3.)):
                e = err / np.sqrt(f)
                print(f"    {years} year(s): seen of 100 at 30, 20, 15 bp gross:",
                      [round(100 * norm.sf(1.645 - g / e)) for g in (30, 20, 15)],
                      "; net of the fees above zero:",
                      [round(100 * norm.sf(1.645 - (g - FEE) / e)) for g in (30, 20, 15)])


if __name__ == "__main__":
    main()
