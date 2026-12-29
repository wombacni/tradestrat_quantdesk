# ruff: noqa: E501, B007
"""Counts and scatter only, no mean and no sign of any rule is printed.
1. Coins arriving at Upbit, Coinbase, Kraken with a Binance perpetual at least 30 days old, to 31 Dec 2024: number, days, and the
   spread of the 7-day return against the median coin (centred within each year, lesson 42).
2. Home market closed while the US-listed country fund trades, to 31 Dec 2021: number of cases, spread of the fund's residual day."""

import glob
import os
import re

import numpy as np
import pandas as pd

STORE = os.environ["QUANTDESK_STORE"] + "/ext/"
END = pd.Timestamp("2024-12-31")


def perps():
    """Daily closes of the Binance perpetuals, to END, one column a coin. Files of 2025 on are not opened."""
    out, files = {}, {}
    for root, _, fs in os.walk(STORE + "crypto_archive/raw/data/futures/um"):
        for f in fs:
            m = re.match(r"([A-Z0-9]+)USDT-1d-(\d{4})-\d{2}.*\.zip$", f)
            if m and m[2] <= "2024":
                files.setdefault(re.sub(r"^1000+", "", m[1]), []).append(os.path.join(root, f))
    for coin, names in files.items():
        parts = []
        for f in sorted(names):
            x = pd.read_csv(f, header=None, usecols=[0, 4], low_memory=False)
            x = x[pd.to_numeric(x[0], errors="coerce").notna()].astype(float)
            parts.append(
                pd.Series(
                    x[4].values,
                    pd.to_datetime(x[0], unit="ms").dt.normalize() + pd.Timedelta(days=1),
                )
            )
        s = pd.concat(parts)
        out[coin] = s[~s.index.duplicated()].sort_index()
    return pd.DataFrame(out).sort_index().loc[:END]


def coins():
    p = perps()
    print("perpetuals", p.shape[1], p.index.min().date(), p.index.max().date())
    lr = np.log(p).diff()
    rel = lr.sub(lr.median(axis=1), axis=0)
    seven = (
        rel.rolling(7, min_periods=7).sum().shift(-8)
    )  # close of the day after the first day, held seven days
    rows = []
    for venue, folder in [
        ("Upbit", "upbit_daily_full"),
        ("Coinbase", "coinbase_daily_full"),
        ("Kraken", "kraken_daily"),
    ]:
        for f in glob.glob(STORE + folder + "/*.parquet"):
            c = re.sub(r"^1000+", "", os.path.basename(f)[:-8])
            i = pd.read_parquet(f, columns=["close"]).index
            a = (i.tz_localize(None) if i.tz is not None else i).min().normalize()
            if c not in p or not pd.Timestamp("2021-01-10") < a <= END - pd.Timedelta(days=10):
                continue
            if a - p[c].first_valid_index() >= pd.Timedelta(days=30) and a in seven.index:
                rows.append((venue, c, a, seven.at[a, c]))
    t = pd.DataFrame(rows, columns=["venue", "coin", "day", "x"]).dropna()
    t["y"] = t.day.dt.year
    print(t.groupby(["venue", "y"]).size().unstack(fill_value=0))
    for v, g in [
        *t.groupby("venue"),
        ("first arrival anywhere", t.sort_values("day").drop_duplicates("coin")),
    ]:
        e = g.x - g.groupby("y").x.transform("mean")
        sd = e.std() * np.sqrt(len(g) / max(len(g) - g.y.nunique(), 1))
        print(
            f"{v:24s} n {len(g):4d} distinct days {g.day.nunique():4d} sd of 7 days {sd:.3f} se {sd / np.sqrt(g.day.nunique()):.4f}"
        )


HOME = {
    "EWJ": "^N225",
    "EWH": "^HSI",
    "EWY": "^KS11",
    "EWT": "^TWII",
    "EWZ": "^BVSP",
    "EWG": "^GDAXI",
    "EWU": "^FTSE",
    "EWQ": "^FCHI",
    "EWA": "^AXJO",
    "EWW": "^MXX",
    "EWS": "^STI",
    "EWP": "^IBEX",
    "EWL": "^SSMI",
    "EWN": "^AEX",
    "EWC": "^GSPTSE",
    "INDA": "^BSESN",
    "EWM": "^KLSE",
    "EWO": "^ATX",
    "EIDO": "^JKSE",
    "FXI": "^HSI",
}


def closed():
    ix = pd.read_parquet(STORE + "index_daily/clean/daily.parquet").reset_index()
    fd = pd.read_parquet(STORE + "etf_daily/clean/daily.parquet").reset_index()
    print("columns", ix.columns.tolist(), fd.columns.tolist())
    k = next(x for x in ("symbol", "ticker", "index_id", "id") if x in ix)
    kf = next(x for x in ("symbol", "ticker") if x in fd)
    have = set(ix[k].unique())
    print("indices missing", [v for v in HOME.values() if v not in have], sorted(have)[:60])
    c = next(x for x in ("adj_close", "adjclose", "close_adj", "tr_close", "close") if x in fd)
    fd["date"], ix["date"] = pd.to_datetime(fd["date"]), pd.to_datetime(ix["date"])
    px = fd[fd[kf].isin([*HOME, "SPY"]) & (fd.date <= "2021-12-31")].pivot(
        index="date", columns=kf, values=c
    )
    r = np.log(px).diff()
    n, e = {}, []
    for f, h in HOME.items():
        if h not in have or f not in r:
            continue
        home = pd.DatetimeIndex(ix.loc[ix[k] == h, "date"]).normalize()
        d = r[[f, "SPY"]].dropna()
        d = d[(d.index >= home.min()) & (d.index <= home.max())]
        beta = d[f].rolling(120).cov(d.SPY) / d.SPY.rolling(120).var()
        res = (d[f] - beta.shift(1) * d.SPY).dropna()
        shut = res.index[~res.index.isin(home)]
        n[f] = (len(shut), len(res))
        e.append(
            pd.DataFrame(
                {"abs_next": res.shift(-1).reindex(shut).abs().values, "y": shut.year}, index=shut
            )
        )
    e = pd.concat(e)
    late = e[e.y >= 2016]
    print("closed days (cases, all days)", n)
    print(
        "cases",
        len(e),
        "distinct days",
        e.index.nunique(),
        "since 2016",
        len(late),
        late.index.nunique(),
    )
    print(
        "rms residual next day bp",
        round((e.abs_next**2).mean() ** 0.5 * 1e4),
        "since 2016",
        round((late.abs_next**2).mean() ** 0.5 * 1e4),
    )


if __name__ == "__main__":
    coins()
    closed()
