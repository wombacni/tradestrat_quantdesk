# ruff: noqa: E501
"""What faded in `America` (plan `coin_premia`)? Rank correlations of the recorded score and its parts, April 2021 to 31 December 2024.

Description of a rule on record: no book, no return of a rule, no changed rule. Nothing after 31 December 2024 is loaded or used as a later price.
``QUANTDESK_STORE=<main checkout>/data/store python what_faded.py``. Every printed block is a row in `trials.csv`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
import regions_screen as reg  # noqa: E402
from crypto_signals import load, signals, z  # noqa: E402

A, END = "2021-04-01", "2024-12-31"
STORE = reg.STORE


def ic(s: pd.DataFrame, y: pd.DataFrame, least: int = 15) -> pd.Series:
    """Rank correlation of a day between a score and a later figure, over the coins that have both."""
    m = s.notna() & y.notna()
    a, b = s.where(m).rank(axis=1), y.where(m).rank(axis=1)
    a, b = a.sub(a.mean(axis=1), axis=0), b.sub(b.mean(axis=1), axis=0)
    r = (a * b).sum(axis=1) / np.sqrt((a**2).sum(axis=1) * (b**2).sum(axis=1))
    return r.where(m.sum(axis=1) >= least).loc[A:]


def mean_se(x: pd.Series, lags: int) -> tuple[float, float]:
    x = x.dropna().to_numpy()
    if len(x) < 40:
        return np.nan, np.nan
    u = x - x.mean()
    v = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return x.mean(), v**0.5 / len(x)


def line(x: pd.Series, k: int) -> dict:
    """Mean by year with its error, all years, and the slope a year with its t (Newey-West on the daily series)."""
    out = {}
    for y, g in x.groupby(x.index.year):
        m, s = mean_se(g, k + 5)
        out[str(y)] = f"{m:+.3f} ({s:.3f})"
    m, s = mean_se(x, k + 5)
    out["all"], out["t"] = f"{m:+.3f}", round(m / s, 1)
    d = x.dropna()
    t = (d.index - d.index[0]).days.to_numpy() / 365
    t = t - t.mean()
    b = (t @ d.to_numpy()) / (t @ t)
    e = pd.Series(t * (d.to_numpy() - d.mean() - b * t))
    _, se = mean_se(e, k + 5)
    out["slope a year"], out["t slope"] = f"{b:+.3f}", round(b / (se * len(e) / (t @ t)), 1)
    return out


def show(title: str, rows: dict) -> None:
    print("\n##", title)
    print(pd.DataFrame(rows).T.to_string())


def partial(s: pd.DataFrame, x: list[pd.DataFrame]) -> pd.DataFrame:
    """The part of a ranked score that ranked others do not explain, day by day."""
    out = np.full(s.shape, np.nan)
    S, X = s.to_numpy(), [v.reindex_like(s).to_numpy() for v in x]
    for i in range(len(S)):
        m = np.isfinite(S[i]) & np.all([np.isfinite(v[i]) for v in X], axis=0)
        if m.sum() >= 20:
            B = np.column_stack([np.ones(m.sum())] + [pd.Series(v[i, m]).rank().to_numpy() for v in X])
            r = pd.Series(S[i, m]).rank().to_numpy()
            out[i, m] = r - B @ np.linalg.lstsq(B, r, rcond=None)[0]
    return pd.DataFrame(out, s.index, s.columns)


def main() -> None:
    pd.set_option("display.width", 250, "display.max_columns", 40)
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    S8, ok, vol, beta, _ = signals(P)
    p0 = P["fill_last"].where(P["close"].notna())
    assert p0.index.max() <= pd.Timestamp(END)
    gap, share = reg.region("coinbase", P, "daily")
    raw = {k: v.where(ok) for k, v in reg.scores(P, "daily").items() if k.startswith("us")}
    Z = {k: z(v.where(v.notna().sum(axis=1) >= 20)) for k, v in raw.items()}
    prem, shr = Z["us_premium"], Z["us_share"]
    both = (prem.fillna(0) + shr.fillna(0)).where(prem.notna())
    have = both.notna()

    def later(k: int, skip: int = 0) -> pd.DataFrame:
        f = (p0.shift(-k - skip) / p0.shift(-skip) - 1).where(ok & have)
        return f.sub(beta.mul(f.mean(axis=1), axis=0)) / vol

    Y = {k: later(k) for k in (1, 3, 5, 10, 20)}
    parts = {"both": both, "price gap": prem, "volume share": shr}

    show("1. parts and horizons: mean daily rank correlation (error), after market and volatility", {f"{n}, next {k} days": line(ic(s, y), k) for n, s in parts.items() for k, y in Y.items()})
    print("coins with a score a day", have.sum(axis=1).loc[A:].groupby(have.loc[A:].index.year).mean().round(0).to_dict())

    size = P["quote"].rolling(30).median().where(ok & have).rank(axis=1, ascending=False)
    n = size.max(axis=1)
    half = size.le(n / 2, axis=0) & size.notna()
    groups = {"larger half": half, "smaller half": size.notna() & ~half}
    show("2. by size of coin, next 5 days", {f"{n1}, {g}": line(ic(s.where(m), Y[5], 8), 5) for n1, s in parts.items() for g, m in groups.items()})

    rows = {}
    for nm, s in parts.items():
        r = s.rank(axis=1, pct=True)
        y = Y[5].sub(Y[5].mean(axis=1), axis=0)
        for side, m, sign in (("long third", r > 2 / 3, 1), ("short third", r <= 1 / 3, -1)):
            rows[f"{nm}, {side}"] = line(sign * y.where(m).mean(axis=1).loc[A:], 5)
    show("3. by side: mean next-5-day move of the third against all scored coins, in units of a coin's daily deviation, sign so that + is a gain", rows)

    base = [c.split("USDT")[0] for c in P["close"].columns]
    sc = pd.read_parquet(STORE / "nl_results/coin_premia/dev/spot_close.parquet").loc[:END]
    spot = {}
    for c, b in zip(P["close"].columns, base, strict=True):
        for unit, k in (("", 1.0), ("1000", 1e3), ("10000", 1e4), ("1000000", 1e6), ("1M", 1e6)):
            q = b[len(unit):] + "USDT"
            if b.startswith(unit) and q in sc and (unit or b + "USDT" in sc):
                spot[c] = sc[q] * k
                break
    bs = pd.DataFrame(spot).reindex(index=gap.index, columns=gap.columns)
    basis = np.log(bs / P["close"])
    basis = basis.where(basis.abs().rolling(30, min_periods=5).median() < 0.05)
    basis = basis.sub(basis.where(gap.notna()).median(axis=1), axis=0).where(gap.notna())
    venue = gap - basis
    three = {"gap, coins with a Binance spot price": gap.where(basis.notna()), "Coinbase over Binance spot": venue, "Binance spot over perpetual": basis}
    three = {k: z(v.rolling(3, min_periods=3).mean().where(ok & have)) for k, v in three.items()}
    show("4. the price gap split in two, next 5 days", {k: line(ic(v, Y[5]), 5) for k, v in three.items()})
    print("mean rank correlation of the gap with its two parts, by year:", {k: ic(three["gap, coins with a Binance spot price"], v).groupby(lambda d: d.year).mean().round(2).to_dict() for k, v in list(three.items())[1:]})

    cb, bn = share.copy(), P["quote"]
    usd = np.exp(share) * 1.0                                                    # only to know where both volumes exist
    lb = np.log(bn.where(bn > 0)).where(usd.notna())
    lb = lb.sub(lb.median(axis=1), axis=0)
    lc = cb + lb                                                                 # log Coinbase volume, up to a constant of the day
    jump = {k: z((v.rolling(7, min_periods=7).mean() - v.shift(7).rolling(60, min_periods=40).mean()).where(ok & have)) for k, v in (("Coinbase volume up", lc), ("Binance volume down", -lb))}
    show("5. the volume share split in two, next 5 days", {k: line(ic(v, Y[5]), 5) for k, v in jump.items()})
    print("rank correlation of the share score with its two parts, by year:", {k: ic(shr, v).groupby(lambda d: d.year).mean().round(2).to_dict() for k, v in jump.items()})

    c = P["close"]
    lr = np.log(c).diff()
    old = {"return of 1 day": lr, "return of 3 days": lr.rolling(3).sum(), "return of 7 days": lr.rolling(7).sum(), "return of 28 days": lr.rolling(28).sum()}
    print("\nrank correlation of the parts with past returns, by year:")
    for nm, s in parts.items():
        print(" ", nm, {k: ic(s, v.where(ok & have)).groupby(lambda d: d.year).mean().round(2).to_dict() for k, v in old.items()})
    left = {"past returns 1, 3, 7, 28 days": list(old.values()), "past returns and Binance volume jump": [*old.values(), jump["Binance volume down"]],
            "past returns, funding, momentum, low volatility": [*old.values(), S8["funding"], S8["mom"], S8["lowvol"]]}
    show("6. what is left after taking out", {f"{nm} without {k}": line(ic(partial(s, [v.where(ok & have) for v in x]), Y[5]), 5) for nm, s in parts.items() for k, x in left.items()})

    three_day = gap.rolling(3, min_periods=3).mean().where(ok & have)
    wide = (three_day.quantile(0.9, axis=1) - three_day.quantile(0.1, axis=1)) * 1e4
    vw = venue.rolling(3, min_periods=3).mean().where(ok & have)
    vwide = (vw.quantile(0.9, axis=1) - vw.quantile(0.1, axis=1)) * 1e4
    bw = basis.rolling(3, min_periods=3).mean().where(ok & have)
    bwide = (bw.quantile(0.9, axis=1) - bw.quantile(0.1, axis=1)) * 1e4
    print("\n## 7. width of the gap between coins, bp from the tenth to the ninetieth percentile, median day of a half-year")
    print(pd.DataFrame({"gap": wide, "Coinbase over Binance spot": vwide, "Binance spot over perpetual": bwide}).loc[A:].resample("2QS").median().round(1).to_string())
    m = pd.DataFrame({"wide": np.log(wide), "ic": ic(prem, Y[5])}).loc[A:].resample("MS").mean().dropna()
    print("months: rank correlation between the width of the gap and the score's ranking power", round(m.corr("spearman").iloc[0, 1], 2), "in", len(m), "months; the same within a year (demeaned)",
          round(m.groupby(m.index.year).transform(lambda v: v - v.mean()).corr("spearman").iloc[0, 1], 2))

    first = gap.apply(pd.Series.first_valid_index)
    early = pd.DataFrame(np.broadcast_to((first <= pd.Timestamp("2021-04-01")).to_numpy(), ok.shape), ok.index, ok.columns)
    thin = share.rolling(30, min_periods=20).median().where(ok & have).rank(axis=1, pct=True)
    grp = {"at Coinbase before April 2021": early, "came later": ~early, "large share at Coinbase": thin > 0.5, "small share at Coinbase": thin <= 0.5}
    show("8. which coins, next 5 days", {f"{nm}, {g}": line(ic(s.where(mk), Y[5], 8), 5) for nm, s in parts.items() for g, mk in grp.items()})
    print("coins of the old set a day", (early & have).sum(axis=1).loc[A:].groupby(lambda d: d.year).mean().round(0).to_dict(), "later", (~early & have).sum(axis=1).loc[A:].groupby(lambda d: d.year).mean().round(0).to_dict())

    x = ic(both, Y[5])
    halfy = {str(k.date()): tuple(round(v, 3) for v in mean_se(g, 10)) for k, g in x.resample("2QS")}
    print("\n## 9. both, by half-year (mean, error)", halfy)
    before, after = x[: "2024-01-10"], x["2024-01-11":]
    (a1, s1), (a2, s2) = mean_se(before, 10), mean_se(after, 10)
    print("before and after the American Bitcoin funds began on 11 January 2024:", round(a1, 3), round(a2, 3), "t of the difference", round((a2 - a1) / (s1**2 + s2**2) ** 0.5, 1))
    print("smallest slope a year seen at 80% power on this sample is 2.8 times its error; see the t of the slopes above")


if __name__ == "__main__":
    main()
