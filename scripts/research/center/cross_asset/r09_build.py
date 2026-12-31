# ruff: noqa: E501, B905
"""Round 9 of cross_asset: the same simple rules on each ground, and their merit by year.

Two sources: published long-short returns of shares by country (``ext/jkp``), and the desk's own build of the same rules on
daily returns of industries, countries, currencies, goods futures and funds. Own build: a rule looks at prices to the last
but one session of a month, buys the best third and sells the worst third at the close of the last session and holds a month.

KNOWN FAULT, not mended (found by the checker after the one look, 1 January 2027): days dropped by ``goods`` (weekends, fewer
than five markets) and like days of ``countries`` and ``currencies`` lose their returns instead of handing them to the next
session (2.3, 0.4 and under 0.1% of member-days). Repair before any further use, with a test that a member's growth is kept.
"""

from __future__ import annotations

import os
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

warnings.filterwarnings("ignore", message="Mean of empty slice|Degrees of freedom")
ROOT = Path(__file__).resolve().parents[4]
CONFIG = ROOT / "config/research/ca_merit_map.yaml"


def config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "ext"


# --- the rules ---------------------------------------------------------------------------------------------------------


def month_ends(days: pd.DatetimeIndex) -> np.ndarray:
    """Position of the last session of each month."""
    m = days.year * 12 + days.month
    return np.flatnonzero(np.append(m[1:] != m[:-1], True))


def monthly(r: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Return of each month, close to close; NaN where a member has no day at all."""
    out = np.full((len(ends), r.shape[1]), np.nan)
    a = 0
    for i, b in enumerate(ends):
        x = r[a : b + 1]
        has = np.isfinite(x).any(0)
        out[i, has] = np.prod(1 + np.where(np.isfinite(x[:, has]), x[:, has], 0.0), axis=0) - 1
        a = b + 1
    return out


def _run(x: np.ndarray, share: float = 0.9) -> np.ndarray:
    """Return over the window; NaN where fewer than ``share`` of the days are there."""
    ok = np.isfinite(x)
    out = np.prod(1 + np.where(ok, x, 0.0), axis=0) - 1
    return np.where(ok.mean(0) >= share, out, np.nan)


def _skew(e: np.ndarray) -> np.ndarray:
    z = e - np.nanmean(e, 0)
    return np.nanmean(z**3, 0) / np.nanmean(z**2, 0) ** 1.5


def _rest(x: np.ndarray, m: np.ndarray) -> np.ndarray:
    """What is left of each member after a line on the market."""
    ok = np.isfinite(x)
    mm = np.where(ok, m[:, None], np.nan)
    a, b = np.nanmean(x, 0), np.nanmean(mm, 0)
    beta = np.nanmean((x - a) * (mm - b), 0) / np.nanmean((mm - b) ** 2, 0)
    return x - a - beta * (mm - b)


def signals(
    r: np.ndarray, mk: np.ndarray, mr: np.ndarray, mm: np.ndarray, s: int, h: int, names
) -> dict[str, np.ndarray]:
    """Raw signals from days up to and with row ``s``. ``h`` is the month that will be held; of the table of months only those
    up to ``h - 2`` are used (month ``h - 1`` is not over at ``s``). ``mk`` and ``mm``: the ground's market, by day and month."""
    out: dict[str, np.ndarray] = {}
    none = np.full(r.shape[1], np.nan)

    def window(a: int, b: int) -> np.ndarray | None:  # days s-a+1 .. s-b
        return r[s - a + 1 : s - b + 1] if s - a + 1 >= 0 else None

    def back(a: int, b: int) -> np.ndarray:
        x = window(a, b)
        return none if x is None else _run(x)

    out["ret_1_0"], out["ret_3_1"], out["ret_6_1"] = back(21, 0), back(63, 21), back(126, 21)
    out["ret_12_1"], out["ret_12_7"], out["ret_60_12"] = (
        back(252, 21),
        back(252, 126),
        back(1260, 252),
    )
    y = window(252, 0)
    with np.errstate(all="ignore"):
        if y is not None:
            ok = np.isfinite(y).mean(0) >= 0.8
            p = np.cumprod(1 + np.where(np.isfinite(y), y, 0.0), axis=0)
            out["prc_highprc_252d"] = np.where(ok, p[-1] / p.max(0), np.nan)
            my = mk[s - 251 : s + 1]
            out["ivol_capm_252d"] = np.where(ok, np.nanstd(_rest(y, my), axis=0), np.nan)
            low = my < np.nanmean(my)
            a, b = y[low], np.where(np.isfinite(y[low]), my[low][:, None], np.nan)
            da, db = a - np.nanmean(a, 0), b - np.nanmean(b, 0)
            out["betadown_252d"] = np.where(
                ok, np.nanmean(da * db, 0) / np.nanmean(db**2, 0), np.nan
            )
            x, mx = y[-21:], my[-21:]
            ok = ok & (np.isfinite(x).sum(0) >= 15) & (np.nanstd(x, axis=0) > 0)
            e = _rest(x, mx)
            top = np.sort(np.where(np.isfinite(x), x, -np.inf), axis=0)[-5:]
            dm = mx - np.nanmean(mx)
            raw = {
                "rvol_21d": np.nanstd(x, axis=0),
                "ivol_capm_21d": np.nanstd(e, axis=0),
                "rmax1_21d": top[-1],
                "rmax5_21d": top.mean(0),
                "rmax5_rvol_21d": top.mean(0) / np.nanstd(y, axis=0),
                "rskew_21d": _skew(x),
                "iskew_capm_21d": _skew(e),
                "coskew_21d": np.nanmean(e * dm[:, None] ** 2, 0)
                / (np.sqrt(np.nanmean(e**2, 0)) * np.nanmean(dm**2)),
            }
            out |= {k: np.where(ok & np.isfinite(v), v, np.nan) for k, v in raw.items()}

        def months(lags: list[int]) -> np.ndarray:  # lags counted back from the month held
            if h - max(lags) < 0:
                return none
            x = mr[[h - k for k in lags]]
            return np.where(np.isfinite(x).all(0), x.mean(0), np.nan)

        out["seas_1_1an"] = months([12])
        out["seas_2_5an"], out["seas_6_10an"] = (
            months([24, 36, 48, 60]),
            months([72, 84, 96, 108, 120]),
        )
        out["seas_2_5na"] = months([k for k in range(13, 61) if k % 12])
        out["seas_6_10na"] = months([k for k in range(61, 121) if k % 12])
        a = max(0, h - 61)
        x, mx = mr[a : h - 1], mm[a : h - 1]  # months h-61 .. h-2
        if len(x) >= 36:
            n = np.isfinite(x).sum(0)
            w = np.where(np.isfinite(x), mx[:, None], np.nan)
            da, db = x - np.nanmean(x, 0), w - np.nanmean(w, 0)
            out["beta_60m"] = np.where(
                n >= 36, np.nanmean(da * db, 0) / np.nanmean(db**2, 0), np.nan
            )
    return {k: out.get(k, none) for k in names}


def thirds(
    signal: np.ndarray, sign: int, vol: np.ndarray, parts: int, least: int
) -> np.ndarray | None:
    """Best third held, worst third sold, each side 1 in all, members by the inverse of their swing."""
    k = np.flatnonzero(np.isfinite(signal) & np.isfinite(vol) & (vol > 0))
    if len(k) < least:
        return None
    n = len(k) // parts
    o = k[np.argsort(sign * signal[k], kind="stable")]
    w = np.zeros(len(signal))
    for side, g in ((-1.0, o[:n]), (1.0, o[-n:])):
        w[g] = side * (1 / vol[g]) / (1 / vol[g]).sum()
    return w


def book(
    r: pd.DataFrame,
    cfg: dict,
    allowed: pd.DataFrame | None = None,
    least_vol: float = 0.0,
    keep: bool = False,
) -> dict:
    """Monthly return and trading (sum of weights changed) of each rule, and of the ground's market, by month held."""
    b, rules = cfg["build"], cfg["rules"]
    days, x = r.index, r.to_numpy(float)
    ends = month_ends(days)
    mr = monthly(x, ends)
    # the market of a day: members by the inverse of their swing over the year before that day
    sd = r.rolling(b["vol_days"], min_periods=b["least_days"]).std().shift(1).to_numpy()
    inv = np.where(
        np.isfinite(sd) & (sd > 0) & np.isfinite(x), 1 / np.where(sd > 0, sd, np.nan), 0.0
    )
    if allowed is not None:
        ok = allowed.reindex(days).shift(1).fillna(False).to_numpy(bool)
        inv = inv * ok
    total = inv.sum(axis=1)
    mk = np.where(
        total > 0,
        (inv * np.where(np.isfinite(x), x, 0)).sum(axis=1) / np.where(total > 0, total, 1),
        np.nan,
    )
    mm = monthly(mk[:, None], ends)[:, 0]
    rows, trades, last, kept = [], [], {}, {}
    for h in range(1, len(ends)):
        s = ends[h - 1] - 1
        if s < b["vol_days"]:
            continue
        y = x[s - b["vol_days"] + 1 : s + 1]
        n = np.isfinite(y).sum(0)
        with np.errstate(all="ignore"):
            vol = np.where(
                n >= b["least_days"],
                np.nanstd(np.where(n >= b["least_days"], y, np.nan), axis=0),
                np.nan,
            )
        vol = np.where(
            (vol * np.sqrt(252) >= least_vol) & (vol > 0) & np.isfinite(x[s]), vol, np.nan
        )
        if allowed is not None:
            vol = np.where(allowed.iloc[s].to_numpy(bool), vol, np.nan)
        if np.isfinite(vol).sum() < b["least_members"]:
            last = {}
            continue
        sig = signals(x, mk, mr, mm, s, h, rules)
        row, tr = {}, {}
        for name, (_, sign) in rules.items():
            w = thirds(sig[name], sign, vol, b["parts"], b["least_members"])
            if w is None:
                last.pop(name, None)
                continue
            row[name] = float(w @ np.where(np.isfinite(mr[h]), mr[h], 0.0))
            if name in last:
                tr[name] = float(np.abs(w - last[name]).sum())
            last[name] = w
            if keep:
                kept[(h, name)] = w
        when = days[ends[h]] + pd.offsets.MonthEnd(0)
        rows.append(pd.Series(row, name=when, dtype=float))
        trades.append(pd.Series(tr, name=when, dtype=float))
    idx = days[ends] + pd.offsets.MonthEnd(0)
    out = {
        "ret": pd.DataFrame(rows).reindex(columns=list(rules)),
        "trades": pd.DataFrame(trades).reindex(columns=list(rules)),
        "market": pd.Series(mm, idx),
    }
    return out | ({"weights": kept} if keep else {})


# --- merit -------------------------------------------------------------------------------------------------------------


def merit_months(
    ret: pd.DataFrame, market: pd.Series, cfg: dict, cost: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Each month's return less the market's part, in units of the rule's own monthly swing. Slope and swing come from the 36
    months before. ``cost`` (same shape, share of the stake a month) is taken off before the scaling."""
    c = cfg["merit"]
    x, m = ret.to_numpy(float), market.reindex(ret.index).to_numpy(float)
    k = None if cost is None else cost.reindex_like(ret).to_numpy(float)
    out = np.full(x.shape, np.nan)
    for t in range(c["least"], len(x)):
        a = max(0, t - c["window"])
        p, q = x[a:t], np.where(np.isfinite(x[a:t]), m[a:t, None], np.nan)
        ok = np.isfinite(p) & np.isfinite(q)
        enough = ok.sum(0) >= c["least"]
        if not enough.any() or not np.isfinite(m[t]):
            continue
        p, q = np.where(ok, p, np.nan)[:, enough], np.where(ok, q, np.nan)[:, enough]
        dp, dq = p - np.nanmean(p, 0), q - np.nanmean(q, 0)
        slope = np.nanmean(dp * dq, 0) / np.nanmean(dq**2, 0)
        sd = np.nanstd(dp - slope * dq, axis=0, ddof=2)
        z = np.clip((x[t, enough] - slope * m[t]) / sd, -c["clip"], c["clip"])
        out[t, enough] = z - (0 if k is None else k[t, enough] / sd)
    return pd.DataFrame(out, ret.index, ret.columns)


def merit_years(z: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Merit of a year: mean of its months times the root of twelve, a yearly Sharpe ratio. Uses that year's months only."""
    g = z.groupby(z.index.year)
    return (g.mean() * np.sqrt(12)).where(g.count() >= cfg["merit"]["least_months"])


def cost_months(trades: pd.DataFrame, ground: dict) -> pd.DataFrame:
    """Bill of a month; a missing figure is charged with the rule's mean."""
    return trades.fillna(trades.mean()) * ground["cost"] / 1e4 + ground["bill"] / 100 / 12


# --- the grounds -------------------------------------------------------------------------------------------------------


def jkp(table: str, places: list[str], end: str) -> pd.DataFrame:
    d = pd.read_parquet(
        store() / f"jkp/clean/{table}.parquet",
        filters=[("location", "in", places), ("date", "<=", pd.Timestamp(end))],
    )
    d["date"] = pd.to_datetime(d["date"]).astype("datetime64[ns]")
    if "monthly" in table:
        d["date"] += pd.offsets.MonthEnd(0)
    return d


def share_rules(
    cfg: dict, place: str, table: str = "all_countries_all_factors_monthly_vw_cap", names=None
):
    """Published monthly returns of the rules in one country (known and filled at the same close: no lag of a day) and its market."""
    d = jkp(table, [place], cfg["end"])
    d = d[d.name.isin(names or cfg["rules"])]
    m = jkp("all_countries_mkt_monthly_vw_cap", [place], cfg["end"]).set_index("date").ret
    return d.pivot(index="date", columns="name", values="ret").reindex(
        columns=list(names or cfg["rules"])
    ).astype(float), m


def industries(cfg: dict, _: dict) -> pd.DataFrame:
    d = pd.read_parquet(
        store() / "french/clean/49_industry_portfolios_daily__vw_returns_daily.parquet"
    ).reset_index()
    d = d[pd.to_datetime(d.date) <= cfg["end"]]
    return d.pivot(index="date", columns="series", values="value").astype(float)


def countries(cfg: dict, g: dict) -> pd.DataFrame:
    d = jkp("all_countries_mkt_daily_vw_cap", g["list"], cfg["end"])
    d.loc[d.n_stocks < g["least_stocks"], "ret"] = np.nan
    x = (
        d.pivot(index="date", columns="location", values="ret")
        .astype(float)
        .clip(-g["cut"], g["cut"])
    )
    return x[(x.notna().sum(axis=1) >= x.notna().any().sum() * 0.25) & (x.index.dayofweek < 5)]


def currencies(cfg: dict, g: dict) -> pd.DataFrame:
    """Return in dollars of holding each currency: change of the rate and the gap between the two policy rates, known a month
    before. The Danish crown stands for the mark to 1998, the euro after."""
    f = pd.read_parquet(store() / "fx_rates/clean/fred.parquet")
    f = f[f.series.str.startswith("DEX") & (f.index <= cfg["end"])]
    p = f.reset_index().pivot(index="date", columns="series", values="value")
    b = pd.read_parquet(store() / "bis_policy_rates/clean/differential_usd_monthly.parquet")
    b = b.pivot(index="date", columns="area", values="diff_vs_usd")
    gap = b.reindex(p.index.union(b.index)).ffill(limit=70).shift(1).reindex(p.index) / 100 / 252
    out = {}
    for name, (series, way, area) in g["list"].items():
        x = p[series].dropna() ** way
        out[name] = x.pct_change(fill_method=None) + gap[area].reindex(x.index)
    dk = (p["DEXDNUS"].dropna() ** -1).pct_change(fill_method=None) + gap["DK"].reindex(
        p["DEXDNUS"].dropna().index
    )
    eu = p["DEXUSEU"].dropna().pct_change(fill_method=None) + gap["XM"].reindex(
        p["DEXUSEU"].dropna().index
    )
    out["EUR"] = pd.concat([dk[dk.index < eu.index[1]], eu.iloc[1:]])
    x = pd.DataFrame(out)
    return x[x.notna().sum(axis=1) >= 5]


def goods(cfg: dict, g: dict) -> pd.DataFrame:
    import sys

    sys.path.insert(0, str(ROOT / "scripts/nl/data"))
    from loaders_xasset import load_futures_returns

    out = {}
    for m in g["list"]:
        x = load_futures_returns(m)
        x.index = pd.DatetimeIndex(x.index).normalize()
        x = x[(x.index <= cfg["end"]) & (x.index.dayofweek < 5)]
        out[m] = x[~x.index.duplicated(keep="last")]
    x = pd.DataFrame(out).sort_index().clip(-g["cut"], g["cut"])
    return x[x.notna().sum(axis=1) >= 5]


def funds(cfg: dict, g: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """US funds, the closed ones too, and the days on which each was traded enough (mean of 63 days)."""
    import re

    t = pd.read_parquet(
        store() / "sharadar/clean/tickers.parquet", columns=["table", "ticker", "name", "category"]
    )
    t = t[(t.table == "funds") & (t.category == "ETF")]
    bad = re.compile(
        r"(?<![A-Z0-9])(?:" + "|".join(re.escape(w) for w in g["not_named"]) + r")(?![A-Z0-9])"
    )
    t = t[~t.name.fillna("").str.upper().str.contains(bad)]
    d = pd.read_parquet(
        store() / "sharadar/clean/funds.parquet",
        columns=["ticker", "date", "close", "closeadj", "volume"],
        filters=[("date", "<=", pd.Timestamp(cfg["end"]).date())],
    )
    d = d[d.ticker.isin(set(t.ticker))]
    d["date"] = pd.to_datetime(d["date"])
    d["dollars"] = d.close * d.volume
    price = d.pivot(index="date", columns="ticker", values="closeadj")
    traded = (
        d.pivot(index="date", columns="ticker", values="dollars")
        .reindex_like(price)
        .fillna(0)
        .rolling(63)
        .mean()
    )
    ok = traded >= g["dollars"]
    keep = ok.any()
    return price.loc[:, keep].pct_change(fill_method=None).clip(-g["cut"], g["cut"]), ok.loc[
        :, keep
    ]


def own(name: str, cfg: dict) -> dict:
    g = cfg["grounds"][name]
    if g["kind"] == "funds":
        r, ok = funds(cfg, g)
        return book(r, cfg, ok, g["least_vol"])
    r = {
        "industries": industries,
        "countries": countries,
        "currencies": currencies,
        "futures": goods,
    }[g["kind"]](cfg, g)
    return book(r, cfg, None, g.get("least_vol", 0.0))


def share_trades() -> pd.Series:
    """Measured share of the stake renewed a month, by rule (``r09_turnover.py``)."""
    return (
        pd.read_csv(
            ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r09_turnover.csv"
        )
        .set_index("rule")
        .trades
    )


def tables(name: str, cfg: dict) -> dict[str, dict[str, pd.DataFrame]]:
    """Merit by year of one ground, before and after cost: a table for each of its places."""
    g = cfg["grounds"][name]
    out: dict[str, dict[str, pd.DataFrame]] = {}
    if g["kind"] == "jkp":
        t = share_trades()
        for p in g["places"]:
            r, m = share_rules(cfg, p)
            trades = pd.DataFrame(
                np.tile(t.reindex(r.columns).to_numpy(), (len(r), 1)), r.index, r.columns
            )
            out[p] = {
                "gross": merit_years(merit_months(r, m, cfg), cfg),
                "net": merit_years(merit_months(r, m, cfg, cost_months(trades, g)), cfg),
            }
    else:
        b = own(name, cfg)
        out[name] = {
            "gross": merit_years(merit_months(b["ret"], b["market"], cfg), cfg),
            "net": merit_years(
                merit_months(b["ret"], b["market"], cfg, cost_months(b["trades"], g)), cfg
            ),
        }
    return out
