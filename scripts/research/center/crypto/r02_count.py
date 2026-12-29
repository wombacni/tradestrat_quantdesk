# ruff: noqa: E501
"""Round crypto-r02: how many separate cases does an idea have, and how far do such cases scatter?

Days to 30 December 2024. Prices after a case are used for the scatter only: every outcome is centred within its year at once, the mean is
never printed. No return of a rule. Books: only the deviation of their centred daily series, turnover and overlap with known signals.
"""

from __future__ import annotations

import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/neutral")]
from crypto_signals import load, returns, signals  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
END = "2024-12-30"
YEARS = ["2021", "2022", "2023", "2024"]
Z = 1.645


def chance(effect: float, error: float) -> float:
    """Chance in 100 that a true effect is found, one-sided 5%."""
    return 100 * norm.cdf(effect / error - Z)


def forward(P: dict, days: int, ok: pd.DataFrame, beta: pd.DataFrame | None = None) -> pd.DataFrame:
    """Return from the fill one hour after the decision to the same hour ``days`` later, less the mean of the eligible coins."""
    f = P["fill_last"]
    r = f.shift(-days) / f.where(P["close"].notna()) - 1
    r.iloc[-days:] = np.nan
    return r.sub(r.where(ok).mean(axis=1), axis=0)


def thin(e: pd.DataFrame, gap: int) -> list[tuple]:
    """One case a coin within ``gap`` days."""
    out = []
    for c in e.columns:
        last = None
        for d in e.index[e[c].to_numpy()]:
            if last is None or (d - last).days >= gap:
                out.append((d, c))
                last = d
    return sorted(out)


def report(name: str, cases: list[tuple], P: dict, ok: pd.DataFrame, days: tuple = (7, 14), sizes: tuple = (0.02, 0.04, 0.08)) -> None:
    if not cases:
        print(f"{name}: no case")
        return
    d = pd.DataFrame(cases, columns=["day", "coin"])
    d = d[d.day >= "2021-01-01"]
    y = d.day.dt.year.value_counts().reindex([int(v) for v in YEARS], fill_value=0).tolist()
    weeks = d.day.dt.to_period("W").nunique()
    print(f"\n{name}\n  cases {len(d)}, by year {y}; coins {d.coin.nunique()}; different weeks {weeks}")
    for h in days:
        f = forward(P, h, ok)
        x = pd.Series([f.at[a, b] if b in f else np.nan for a, b in d.itertuples(index=False)], index=d.day).dropna()
        if len(x) < 20:
            continue
        x = x - x.groupby(x.index.year).transform("mean")
        se = x.std() / len(x) ** 0.5
        wk = x.groupby(x.index.to_period("W")).sum()
        sw = float((wk**2).sum() ** 0.5 / len(x))
        e = max(se, sw)
        q = x.quantile([0.01, 0.05, 0.95, 0.99]).round(2).tolist()
        print(f"  {h:2d} days: n {len(x)}, deviation {x.std():.0%} (centred within years; 1, 5, 95, 99 of 100: {q}), error of the mean {se:.1%}, by week {sw:.1%}; "
              f"seen in 80 of 100: {2.49 * e:.1%}; chance for " + ", ".join(f"{s:.0%}: {chance(s, e):.0f}" for s in sizes))


def book_scatter(name: str, s: pd.DataFrame, P: dict, R: pd.DataFrame, ok: pd.DataFrame, vol: pd.DataFrame, S: dict, hold: int = 7) -> None:
    """Best less worst fifth, equal parts, ``hold`` overlapping parts: deviation, turnover, overlap. The mean is taken out at once."""
    s = s.replace([np.inf, -np.inf], np.nan).where(ok)
    n = s.notna().sum(axis=1)
    r = s.rank(axis=1, pct=True).where(n >= 20, axis=0)
    w = (r > 0.8).astype(float).div((r > 0.8).sum(axis=1), axis=0) - (r <= 0.2).astype(float).div((r <= 0.2).sum(axis=1), axis=0)
    w = (w.fillna(0) / 2).rolling(hold, min_periods=1).mean()
    g = (w * R.fillna(0)).sum(axis=1).loc["2021-03-01":"2024-12-29"]
    g = g[n.reindex(g.index) >= 20]
    g = g - g.groupby(g.index.year).transform("mean")
    dev = g.std() * 365**0.5
    yrs = len(g) / 365
    turn = w.diff().abs().sum(axis=1).loc["2021-03-01":"2024-12-29"].mean()
    hs = P["hs"].where(ok).loc["2021-03-01":].median(axis=1).median()
    cost = turn * 365 * (5e-4 + hs)
    over = {k: round(float(s.corrwith(v, axis=1, method="spearman").loc["2021-03-01":].mean()), 2) for k, v in {**S, "vol": vol}.items()}
    lag = float(s.rank(axis=1).corrwith(s.shift(7).rank(axis=1), axis=1).loc["2021-03-01":].mean())
    err = dev / yrs**0.5
    print(f"\n{name}\n  coins a day {n.loc['2021-03-01':].groupby(n.loc['2021-03-01':].index.year).mean().round(0).tolist()}, years {yrs:.1f}; rank now against a week ago {lag:.2f}; "
          f"one unit of money on both sides: deviation {dev:.0%} a year, turnover {turn:.2f} a day, cost {cost:.1%} a year; seen in 80 of 100: {2.49 * err:.0%} a year "
          f"(Sharpe {2.49 / yrs**.5:.2f}); chance for 10, 20, 30% a year: {chance(.1, err):.0f}, {chance(.2, err):.0f}, {chance(.3, err):.0f}\n  rank overlap {over}")


def funding_changes() -> list[tuple]:
    """Changes of the funding interval from the raw monthly files, files dated 2025 or later never opened."""
    base = STORE / "ext/crypto_archive/raw/data/futures/um/monthly/fundingRate"
    out = []
    for folder in sorted(base.iterdir()):
        got = []
        for f in sorted(folder.glob("*.zip")):
            if int(f.stem[-7:-3]) >= 2025:
                continue
            with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
                got.append(pd.read_csv(h))
        if not got:
            continue
        d = pd.concat(got)
        t = pd.to_datetime(d.iloc[:, 0], unit="ms")
        k = d.iloc[:, 1].to_numpy()
        for i in np.flatnonzero(k[1:] != k[:-1]) + 1:
            out.append((folder.name, t.iloc[i], int(k[i - 1]), int(k[i])))
    return out


def main() -> None:
    P = load(STORE / "nl_results/coin_neutral/panel/h00", END)
    S, ok, vol, beta, mkt = signals(P)
    R = returns(P)
    c, q = P["close"], P["quote"]
    lr = np.log(c).diff()
    liquid = (q.rolling(7, min_periods=5).median() >= 1e7) & c.notna() & P["hs"].notna()
    fd = P["funding_day"]
    bn = pd.read_csv(STORE / "nl_results/crypto_base/dev/coins.csv", parse_dates=["first"])
    um = bn[bn.market == "um"].drop_duplicates("symbol").set_index("symbol")
    print("eligible coins (60 largest) a day", ok.sum(axis=1).groupby(ok.index.year).mean().round(0).to_dict(), "| liquid (10 million a day, any age)", liquid.sum(axis=1).groupby(liquid.index.year).mean().round(0).to_dict())

    # 1 end of a squeeze
    r7 = c / c.shift(7) - 1
    x7 = r7.sub(r7.where(ok).median(axis=1), axis=0)
    for up in (0.3, 0.5):
        rose = x7.rolling(3, min_periods=1).max() >= up
        paid = fd.rolling(5, min_periods=3).sum()
        turn = c < c.shift(1)
        sq = rose & (paid.rolling(3, min_periods=1).min() <= -0.0025) & turn & liquid
        report(f"1 squeeze: {up:.0%} above the median coin in 7 days, shorts paid at least 0.25% in 5 days, first lower close", thin(sq.fillna(False), 14), P, ok)
        sq2 = sq & (fd > -0.0003)
        report(f"1b the same and the payment of the last day is over (above -0.03%), {up:.0%}", thin(sq2.fillna(False), 14), P, ok)
        fo = rose & (paid.rolling(3, min_periods=1).min() > -0.0025) & turn & liquid
        report(f"1c for comparison: the same rise, buyers paid, {up:.0%}", thin(fo.fillna(False), 14), P, ok)

    # 2 birthdays
    first: dict[str, pd.Timestamp] = {}
    for a, d in bn.groupby("asset")["first"].min().items():
        first[a] = d
    for sub, tail in (("coinbase_daily_full", ".parquet"), ("kraken_daily", ".parquet"), ("upbit_daily_full", ".parquet")):
        for f in (STORE / "ext" / sub).glob("*" + tail):
            d = pd.read_parquet(f, columns=["close"]).index.min()
            if f.stem in first and pd.notna(d) and d < first[f.stem]:
                first[f.stem] = d
    for age, lead in ((365, 21), (182, 21), (365, 0)):
        cs = []
        for s in c.columns:
            if s not in um.index or um.at[s, "asset"] not in first:
                continue
            b = first[um.at[s, "asset"]]
            if b < pd.Timestamp("2019-01-01") or b.normalize() == pd.Timestamp("2021-01-02"):
                continue
            d = b.normalize() + pd.Timedelta(days=age - lead)
            if d in c.index and bool(liquid.at[d, s]):
                cs.append((d, s))
        report(f"2 birthday: day {age} of a coin, entered {lead} days before", cs, P, ok, (14, 28), (0.03, 0.06, 0.12))

    # 9 arrivals at Coinbase
    cs = []
    a2s = {v: k for k, v in um.asset.items()}
    for f in (STORE / "ext/coinbase_daily_full").glob("*.parquet"):
        d = pd.read_parquet(f, columns=["close"]).index.min()
        s = a2s.get(f.stem)
        if s in c.columns and pd.Timestamp("2021-01-10") < d <= pd.Timestamp("2024-12-20") and d in c.index and c[s].loc[:d].notna().sum() >= 30 and bool(liquid.at[d, s]):
            cs.append((d, s))
    report("9 arrival at Coinbase with a perpetual at least 30 days old", sorted(cs), P, ok, (3, 7))

    # 10 first week of a new perpetual
    cs = []
    for s in c.columns:
        d0 = c[s].first_valid_index()
        if d0 is None or d0 < pd.Timestamp("2020-03-01"):
            continue
        d = d0 + pd.Timedelta(days=7)
        if d in c.index and bool(liquid.at[d, s]):
            cs.append((d, s))
    report("10 perpetual seven days old", sorted(cs), P, ok, (14, 28))

    # 11 funding interval
    ch = [(d.normalize() + pd.Timedelta(days=1), s, a, b) for s, d, a, b in funding_changes()]
    sh = [(d, s) for d, s, a, b in ch if b < a and s in c.columns and d in c.index]
    lo = [(d, s) for d, s, a, b in ch if b > a and s in c.columns and d in c.index]
    report("11 funding interval made shorter", sorted(sh), P, ok, (3, 7))
    report("11b funding interval made longer", sorted(lo), P, ok, (3, 7))

    # 5 trend against the crowd
    sg = sum(np.sign(c / c.shift(k) - 1).fillna(0) for k in (7, 14, 28, 56, 112)) / 5
    ls = np.log(P["ls_all"]).rolling(3, min_periods=1).mean()
    dls = ls - ls.shift(14)
    t = dls.where(ok).rank(axis=1, pct=True)
    fight_up, fight_dn = (sg >= 0.6) & (t < 1 / 3) & ok, (sg <= -0.6) & (t > 2 / 3) & ok
    with_up, with_dn = (sg >= 0.6) & (t > 2 / 3) & ok, (sg <= -0.6) & (t < 1 / 3) & ok
    for nm, m in (("5 trend up, accounts leave the long side", fight_up), ("5 trend down, accounts go long", fight_dn), ("5b trend up, accounts follow", with_up), ("5b trend down, accounts follow", with_dn)):
        print(f"\n{nm}: coin-days a day by year", m.sum(axis=1).groupby(m.index.year).mean().round(1).to_dict())
        report(nm, thin(m, 28), P, ok, (14,))
    a = (fight_up.astype(float) - fight_dn).rolling(7, min_periods=1).mean()
    b = (with_up.astype(float) - with_dn).rolling(7, min_periods=1).mean()
    g = {}
    for nm, w in (("fight", a), ("with", b)):
        w = w / vol
        w = w.div(w.abs().sum(axis=1).replace(0, np.nan), axis=0)
        x = (w * R.fillna(0)).sum(axis=1).loc["2021-12-01":"2024-12-29"]
        g[nm] = x - x.groupby(x.index.year).transform("mean")
        print(f"  book '{nm}', one unit: deviation {g[nm].std() * 365**.5:.0%} a year, turnover {w.diff().abs().sum(axis=1).loc['2021-12-01':].mean():.2f} a day")
    d = g["fight"] - g["with"]
    err = d.std() * 365**0.5 / 3.08**0.5
    print(f"  difference of the two: correlation {g['fight'].corr(g['with']):.2f}, deviation {d.std() * 365**.5:.0%}, seen in 80 of 100: {2.49 * err:.0%} a year; chance for 15, 30%: {chance(.15, err):.0f}, {chance(.3, err):.0f}")

    # 4, 6, 7, 8: rankings of all coins
    u = lr.sub(lr.where(ok).mean(axis=1), axis=0).where(c.notna())
    peer1, peer7 = pd.DataFrame(np.nan, c.index, c.columns), pd.DataFrame(np.nan, c.index, c.columns)
    U1, U7 = u.fillna(0).to_numpy(), u.rolling(7, min_periods=7).sum().to_numpy()
    okn = ok.to_numpy()
    for i in range(430, len(c)):
        j = np.flatnonzero(okn[i])
        if len(j) < 20:
            continue
        k = np.corrcoef(U1[i - 59: i + 1, j].T)
        np.fill_diagonal(k, -9)
        near = np.argsort(-k, axis=1)[:, :5]
        peer1.iloc[i, j] = U1[i, j][near].mean(axis=1)
        peer7.iloc[i, j] = np.nan_to_num(U7[i, j])[near].mean(axis=1)
    own1, own7 = u.where(ok), u.rolling(7, min_periods=7).sum().where(ok)
    S2 = {**S, "own 1 day": own1, "own 7 days": own7}
    book_scatter("4 peers' last day (five closest coins of 60 days), held 1 day", peer1, P, R, ok, vol, S2, 1)
    book_scatter("4 peers' last day, held 3 days", peer1, P, R, ok, vol, S2, 3)
    book_scatter("4 peers' last 7 days, held 7 days", peer7, P, R, ok, vol, S2, 7)
    mq = q.rolling(90, min_periods=60).sum()
    cost_basis = (q.where(q > 0)).rolling(90, min_periods=60).sum() / (q / c).rolling(90, min_periods=60).sum()
    book_scatter("6 price over the mean price paid in 90 days", c / cost_basis, P, R, ok, vol, S2, 7)
    sp = bn[bn.market == "spot"]
    raw = np.load(STORE / "nl_results/crypto_base/dev/spot_60/quote.npy", mmap_mode="r")
    print("\nspot table", raw.shape, "rows of coins.csv", len(sp))
    days = pd.date_range("2017-08-02", periods=raw.shape[1] // 24, freq="D")
    dq = pd.DataFrame(np.nansum(np.asarray(raw[:, : len(days) * 24], dtype="float64").reshape(raw.shape[0], len(days), 24), axis=2).T, index=days, columns=sp.asset.to_numpy()[: raw.shape[0]])
    dq = dq.T.groupby(level=0).sum().T.reindex(c.index)
    spot_q = pd.DataFrame({s: dq[um.at[s, "asset"]] if s in um.index and um.at[s, "asset"] in dq else np.nan for s in c.columns}, index=c.index)
    ratio = np.log(q.rolling(28, min_periods=20).sum() / spot_q.rolling(28, min_periods=20).sum().replace(0, np.nan))
    book_scatter("7 trading in the perpetual over trading in the coin, 28 days", -ratio, P, R, ok, vol, S2, 7)
    lev = np.log(P["oi"] * c / spot_q.rolling(28, min_periods=20).mean().replace(0, np.nan))
    book_scatter("7b open positions over a day's trading in the coin", -lev, P, R, ok, vol, S2, 7)
    m14 = q.rolling(14, min_periods=10).median()
    fade = m14 / m14.rolling(180, min_periods=60).max()
    any_ok = liquid & (c.notna().cumsum() >= 90)
    book_scatter("8 trading now over its peak of 180 days (60 largest)", fade, P, R, ok, vol, S2, 7)
    print("  coins faded below a tenth of their peak and still 10 million a day:", ((fade < 0.1) & any_ok).sum(axis=1).groupby(c.index.year).mean().round(1).to_dict())
    book_scatter("8 the same, all liquid coins", fade, P, R, any_ok, vol, {}, 7)
    del mq


if __name__ == "__main__":
    main()
