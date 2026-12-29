# ruff: noqa: E501
"""Round crypto-r02, second count: new perpetuals from their second day, spot listings after the perpetual, the squeeze as it would be traded,
the share of perpetual trading, implied supply. Same rules as r02_count.py: outcomes centred within their year at once, no mean printed."""

from __future__ import annotations

import numpy as np
import pandas as pd
from r02_count import END, STORE, YEARS, chance, load, report, returns, signals, thin


def capped(cases: list, P: dict, ok: pd.DataFrame, days: int, stop: float) -> pd.Series:
    """Result of a short in part of its stake, funding included, other coins held against it, closed at a daily look beyond ``stop``."""
    f, fund = P["fill_last"], P["funding_held"].fillna(0)
    m = returns(P).where(ok).mean(axis=1).fillna(0)
    out = {}
    for d, c in cases:
        i = f.index.get_loc(d)
        p = f[c].iloc[i: i + days + 1]
        if len(p) < days + 1 or not np.isfinite(p.iloc[0]):
            continue
        p = p.ffill()
        rel = p / p.iloc[0] - 1
        hit = np.flatnonzero(rel.to_numpy() > stop)
        k = int(hit[0]) if len(hit) else days
        out[(d, c)] = -rel.iloc[k] + ((1 + m.iloc[i: i + k]).prod() - 1) + fund[c].iloc[i: i + k].sum()
    x = pd.Series(out)
    return x - x.groupby(x.index.get_level_values(0).year).transform("mean")


def money(name: str, cases: list, P: dict, ok: pd.DataFrame, days: int, stop: float, sizes: tuple) -> pd.Series:
    cases = [k for k in cases if k[0] >= pd.Timestamp("2021-01-01")]
    x = capped(cases, P, ok, days, stop)
    wk = x.groupby(x.index.get_level_values(0).to_period("W")).sum()
    e = max(x.std() / len(x) ** 0.5, float((wk**2).sum() ** 0.5 / len(x)))
    open_now = pd.Series(0, index=P["close"].index)
    for d, _ in x.index:
        open_now.loc[d: d + pd.Timedelta(days=days - 1)] += 1
    print(f"  as traded, {days} days, hedged, funding, stop {stop:.0%}: n {len(x)}, deviation {x.std():.0%}, error {e:.1%}, seen {2.49 * e:.1%}, chance for "
          + ", ".join(f"{s:.1%}: {chance(s, e):.0f}" for s in sizes) + f"; open at once: median {open_now.loc['2021':].median():.0f}, 95 of 100 {open_now.loc['2021':].quantile(.95):.0f}, most {open_now.max()}")
    return x


def main() -> None:
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    S, ok, vol, beta, mkt = signals(P)
    c, q, fd = P["close"], P["quote"], P["funding_day"]
    liquid = (q.rolling(7, min_periods=5).median() >= 1e7) & c.notna() & P["hs"].notna()
    bn = pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv", parse_dates=["first"])
    um = bn[bn.market == "um"].drop_duplicates("symbol").set_index("symbol")
    spot = bn[bn.market == "spot"].groupby("asset")["first"].min()

    # the squeeze as traded
    r7 = c / c.shift(7) - 1
    x7 = r7.sub(r7.where(ok).median(axis=1), axis=0)
    paid = fd.rolling(5, min_periods=3).sum().rolling(3, min_periods=1).min()
    turn = c < c.shift(1)
    got = {}
    for nm, m in (("squeeze, payment over", (paid <= -0.0025) & (fd > -0.0003)), ("same rise, buyers paid", paid > -0.0025)):
        cs = thin(((x7.rolling(3, min_periods=1).max() >= 0.3) & m & turn & liquid).fillna(False), 14)
        print("\n" + nm, "cases by year", pd.Series([d.year for d, _ in cs]).value_counts().reindex([int(y) for y in YEARS]).tolist())
        for days in (7, 14):
            got[nm, days] = money(nm, cs, P, ok, days, 0.3, (0.015, 0.03, 0.04))
    a, b = got["squeeze, payment over", 7], got["same rise, buyers paid", 7]
    e = (a.var() / len(a) + b.var() / len(b)) ** 0.5
    print(f"  difference of the two, 7 days: error {e:.1%}, seen {2.49 * e:.1%}, chance for 2, 4%: {chance(.02, e):.0f}, {chance(.04, e):.0f}")

    # new perpetuals from the second day
    for kind in ("all", "coin new (spot at most 30 days old or none)", "coin old"):
        cs = []
        for s in c.columns:
            d0 = c[s].first_valid_index()
            if d0 is None or d0 < pd.Timestamp("2020-03-01") or s not in um.index:
                continue
            f = spot.get(um.at[s, "asset"], pd.NaT)
            new = pd.isna(f) or (d0 - f).days <= 30
            if (kind.startswith("coin new") and not new) or (kind == "coin old" and new):
                continue
            d = d0 + pd.Timedelta(days=1)
            if d in c.index and np.isfinite(c.at[d, s]) and q.at[d, s] >= 1e7:
                cs.append((d, s))
        cs = sorted(cs)
        report(f"12 new perpetual, decided after its first full day: {kind}", cs, P, ok, (7, 14), (0.02, 0.045, 0.09))
        money(kind, cs, P, ok, 7, 0.3, (0.02, 0.045, 0.09))

    # spot listing at Binance after the perpetual
    cs = []
    for s in c.columns:
        if s in um.index and um.at[s, "asset"] in spot.index:
            f, d0 = spot[um.at[s, "asset"]], c[s].first_valid_index()
            d = f.normalize() + pd.Timedelta(days=1)
            if d0 is not None and (f - d0).days >= 14 and d in c.index and np.isfinite(c.at[d, s]):
                cs.append((d, s))
    report("13 spot listing at Binance at least 14 days after the perpetual", sorted(cs), P, ok, (7,))

    # share of trading in the perpetual: what it is related to
    n = np.load(STORE / "nl_results/crypto_base/dev/spot_60/quote.npy", mmap_mode="r")
    sp = bn[bn.market == "spot"]
    days = pd.date_range("2017-08-02", periods=n.shape[1] // 24, freq="D")
    dq = pd.DataFrame(np.nansum(np.asarray(n[:, : len(days) * 24], dtype="float64").reshape(n.shape[0], len(days), 24), axis=2).T, index=days, columns=sp.asset.to_numpy())
    dq = dq.T.groupby(level=0).sum().T.reindex(c.index)
    sq = pd.DataFrame({s: dq[um.at[s, "asset"]] if s in um.index and um.at[s, "asset"] in dq else np.nan for s in c.columns}, index=c.index)
    ratio = (q.rolling(28, min_periods=20).sum() / sq.rolling(28, min_periods=20).sum().replace(0, np.nan)).where(ok)
    print("\n7 perpetual over coin trading, 28 days, quantiles by year\n", ratio.loc["2021":].stack().groupby(lambda i: i[0].year).quantile([.1, .5, .9]).unstack().round(1).to_string())
    age = c.notna().cumsum().where(ok)
    size = q.rolling(30, min_periods=30).median().where(ok)
    rk = np.log(ratio)
    chg = rk - rk.shift(28)
    for nm, v in (("age", age), ("size", size), ("deviation", vol), ("beta", beta), ("return of 112 days", c / c.shift(112)), ("its own change of 28 days", chg)):
        print(f"  rank correlation with {nm}: {rk.corrwith(v.where(ok), axis=1, method='spearman').loc['2021-03-01':].mean():.2f}")
    top = ratio.rank(axis=1, pct=True)
    share = (top.loc["2021-03-01":] > 0.8).mean().sort_values(ascending=False)
    print("  coins longest in the highest fifth (share of days):", share.head(12).round(2).to_dict())
    print("  coins ever in the highest fifth:", int((share > 0).sum()), "| ever in the lowest:", int(((top.loc["2021-03-01":] <= 0.2).mean() > 0).sum()))


if __name__ == "__main__":
    main()
