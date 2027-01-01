# ruff: noqa: E402, E501
"""crypto-r12, the breaking question: are there groups, and is the split an old signal?

    python r12_split.py > notes/crypto-r12_split.txt

No link between the signal and the whole gain of a later week is formed anywhere: the later week
enters only by its own signal, which is freed of its own whole gain.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_signal as s


def rank(x: np.ndarray) -> np.ndarray:
    return pd.DataFrame(x).rank(axis=1).to_numpy(copy=True)


def link(x: np.ndarray, y: np.ndarray, least: int = 25) -> np.ndarray:
    """Rank link across the day's coins, one figure a day."""
    both = np.isfinite(x) & np.isfinite(y)
    a, b = rank(np.where(both, x, np.nan)), rank(np.where(both, y, np.nan))
    a -= np.nanmean(a, axis=1, keepdims=True)
    b -= np.nanmean(b, axis=1, keepdims=True)
    r = np.nansum(a * b, axis=1) / np.sqrt(np.nansum(a * a, axis=1) * np.nansum(b * b, axis=1))
    return np.where(both.sum(axis=1) >= least, r, np.nan)


def later(x: np.ndarray, days: int) -> np.ndarray:
    out = np.full(x.shape, np.nan)
    out[:-days] = x[days:]
    return out


def mean_t(x: np.ndarray, lags: int = 14) -> tuple[float, float]:
    x = x[np.isfinite(x)]
    u = x - x.mean()
    v = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return x.mean(), x.mean() / (v**0.5 / len(x))


def say(name: str, r: np.ndarray, year: np.ndarray, lags: int = 14) -> tuple[float, float]:
    first, second = np.isin(year, (2021, 2022)), np.isin(year, (2023, 2024))
    a, b = mean_t(r[first], lags), mean_t(r[second], lags)
    by = " ".join(f"{np.nanmean(r[year == y]):+.3f}" for y in (2021, 2022, 2023, 2024))
    print(f"{name:58s} {a[0]:+.3f} (t {a[1]:+.1f})   {b[0]:+.3f} (t {b[1]:+.1f})   {by}")
    return a


def explained(y: np.ndarray, xs: list[np.ndarray]) -> np.ndarray:
    """Adjusted share of the day's ranks of y explained by the ranks of the others; a missing
    reading counts as the middle."""
    out = np.full(len(y), np.nan)
    ry = pd.DataFrame(y).rank(axis=1, pct=True).to_numpy() - 0.5
    rx = [np.nan_to_num(pd.DataFrame(x).rank(axis=1, pct=True).to_numpy() - 0.5) for x in xs]
    for d in range(len(y)):
        g = np.isfinite(ry[d])
        n = g.sum()
        if n < 40:
            continue
        m = np.column_stack([np.ones(n), *(x[d, g] for x in rx)])
        m = m[:, (m != 0).any(axis=0)]
        e = ry[d, g] - m @ np.linalg.lstsq(m, ry[d, g], rcond=None)[0]
        out[d] = 1 - (e @ e / (n - m.shape[1])) / ry[d, g].var(ddof=1)
    return out


def coinbase(w: s.World) -> dict:
    sys.path.insert(0, str(s.ROOT / "scripts/research/coin_premia"))
    import regions_screen

    return {k: v for k, v in regions_screen.scores(w.P).items() if k.startswith("us_")}


def main() -> None:
    w = s.load()
    year = w.days.year.to_numpy()
    sig = w.signal()
    n = np.isfinite(sig).sum(axis=1)
    print("COINS WITH A READING A DAY (least, middle, most) AND WITHOUT, BY REASON (middle of the days)")
    close = w.P["close"].notna().to_numpy()
    med = w.P["quote"].rolling(30, min_periods=30).median().to_numpy()
    old = w.P["close"].notna().cumsum().to_numpy() >= s.LEAST_DAYS
    for y in (2021, 2022, 2023, 2024):
        g = year == y
        big = close & old & (med >= s.LEAST_USD)
        why = {
            "trading": close,
            "under 60 days": close & ~old,
            "under 5 million": close & old & ~(med >= s.LEAST_USD),
            "silent hours or no spread": big & ~w.ok,
            "no swing or beta": w.ok & ~np.isfinite(sig),
        }
        text = ", ".join(f"{k} {np.median(v[g].sum(axis=1)):.0f}" for k, v in why.items())
        print(f"  {y}: {n[g].min()} {np.median(n[g]):.0f} {n[g].max()}; days without any {int((n[g] == 0).sum())} | {text}")
    print("\nSHARE OF A WEEK'S DOLLARS IN AMERICA'S EIGHT HOURS, middle coin, by year, and spread between coins")
    share = np.where(w.ok, w.share(), np.nan)
    for y in (2021, 2022, 2023, 2024):
        v = np.exp(share[year == y])
        q = np.nanmedian(np.nanpercentile(v, [10, 50, 90], axis=1), axis=1)
        print(f"  {y}: lowest tenth {q[0]:.3f}, middle {q[1]:.3f}, highest tenth {q[2]:.3f}")
    head = "2021-22             2023-24             by year"
    print(f"\n{'RANK LINKS BETWEEN COINS':58s} {head}")
    print("line 1: does the split last?")
    one = say("signal, next week", link(sig, later(sig, 7)), year)
    for weeks in (2, 4, 13, 26):
        say(f"signal, {weeks} weeks later", link(sig, later(sig, 7 * weeks)), year)
    big = med >= np.nanmedian(np.where(w.ok, med, np.nan), axis=1, keepdims=True)
    say("signal, next week, larger half of coins", link(np.where(big, sig, np.nan), later(sig, 7)), year)
    say("signal, next week, smaller half", link(np.where(~big, sig, np.nan), later(sig, 7)), year)
    print("line 2: windows of eight hours begun at each hour of New York's clock, next week")
    got = {}
    for k in range(24):
        x = w.signal(k)
        got[k] = say(f"  from {k:02d}:00" + ("  AMERICA" if k == s.OPEN else ""), link(x, later(x, 7)), year)[0]
    place = 1 + sum(v > got[s.OPEN] for v in got.values())
    print("line 3: does it go with who trades? same week")
    own = pd.DataFrame(share)
    usual = sum(own.shift(7 * k).fillna(0) for k in range(1, 9)) / sum(own.shift(7 * k).notna() for k in range(1, 9)).where(lambda c: c >= 5)
    more = (own - usual).to_numpy()
    three = [say("signal and more dollars than usual in America's hours", link(sig, more), year)]
    us = {k: v.to_numpy() for k, v in coinbase(w).items()}
    for k, v in us.items():
        v = np.where(w.ok, v, np.nan)
        us[k] = v
        three.append(say(f"signal and Coinbase: {k}", link(sig, v, 15), year))
    say("share of dollars in America's hours, next week", link(share, later(share, 7)), year)
    say("share of dollars, 26 weeks later", link(share, later(share, 182)), year)
    print("line 4: an old signal in another coat? same day")
    singles = {}
    for k, v in w.known.items():
        singles[k] = say(f"signal and {k}", link(sig, v.to_numpy()), year)[0]
    singles |= {k: float(np.nanmean(link(sig, v, 15)[np.isin(year, (2021, 2022))])) for k, v in us.items()}
    say("signal and last week's whole gain", link(sig, np.where(w.ok, w.whole, np.nan)), year)
    say("signal and the swing of 30 days", link(sig, np.where(w.ok, w.sd, np.nan)), year)
    r2 = say("adjusted share explained by the ten together", explained(sig, [v.to_numpy() for v in w.known.values()] + list(us.values())), year)[0]
    print("\nTHE LINES (2021 and 2022)")
    print(f"1 lasts: {one[0]:+.3f}, t {one[1]:.1f}; needs 0.020 and 2.0 -> {one[0] >= 0.02 and one[1] >= 2}")
    print(f"2 America among 24 windows: place {place}; needs 6 or better -> {place <= 6}")
    print(f"3 goes with who trades: t {', '.join(f'{t:.1f}' for _, t in three)}; one of them 2.0 -> {any(t >= 2 for _, t in three)}")
    top = max(singles, key=lambda k: abs(singles[k]))
    print(f"4 own coat: explained {r2:.2f}, largest single {top} {singles[top]:+.2f}; both at most 0.5 -> {r2 <= 0.5 and abs(singles[top]) <= 0.5}")


if __name__ == "__main__":
    main()
